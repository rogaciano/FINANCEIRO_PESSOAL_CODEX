from datetime import datetime, date

from django.contrib import messages
from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import (
    AccountForm,
    JournalEntryForm,
    JournalLineFormSet,
    CostCenterForm,
    TagForm,
    JournalTemplateForm,
    QuickJournalForm,
)
from .models import Account, JournalEntry, JournalLine, CostCenter, Tag, JournalTemplate
from .services import trial_balance, income_statement


def dashboard(request: HttpRequest) -> HttpResponse:
    period_start = request.GET.get('inicio')
    period_end = request.GET.get('fim')
    start = datetime.fromisoformat(period_start).date() if period_start else None
    end = datetime.fromisoformat(period_end).date() if period_end else None
    dre_data = income_statement(start, end)
    ctx = {
        'dre': dre_data,
        'start': start,
        'end': end,
    }
    return render(request, 'contabilidade/dashboard.html', ctx)


def account_list(request: HttpRequest) -> HttpResponse:
    q = request.GET.get('q', '').strip()
    qs = Account.objects.all()
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(code__icontains=q)
    qs = qs.select_related('parent').order_by('code')
    form = AccountForm()
    return render(request, 'contabilidade/contas_list.html', {'contas': qs, 'form': form, 'q': q})


def account_create(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        form = AccountForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Conta criada com sucesso!')
            return redirect('contabilidade:account_list')
    else:
        form = AccountForm()
    return render(request, 'contabilidade/account_form.html', {'form': form})


def account_update(request: HttpRequest, pk: int) -> HttpResponse:
    conta = get_object_or_404(Account, pk=pk)
    if request.method == 'POST':
        form = AccountForm(request.POST, instance=conta)
        if form.is_valid():
            form.save()
            messages.success(request, 'Conta atualizada!')
            return redirect('contabilidade:account_list')
    else:
        form = AccountForm(instance=conta)
    return render(request, 'contabilidade/account_form.html', {'form': form, 'conta': conta})


def journal_list(request: HttpRequest) -> HttpResponse:
    qs = JournalEntry.objects.all().order_by('-date', '-id')
    return render(request, 'contabilidade/lancamentos_list.html', {'lancamentos': qs})


@transaction.atomic
def journal_create(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        form = JournalEntryForm(request.POST)
        formset = JournalLineFormSet(request.POST, prefix='form')
        if form.is_valid() and formset.is_valid():
            entry = form.save(commit=False)
            entry.save()
            form.save_m2m()
            lines_objs = formset.save(commit=False)
            for line in lines_objs:
                line.entry = entry
                line.save()
            messages.success(request, 'Lançamento criado com sucesso!')
            return redirect('contabilidade:journal_list')
    else:
        form = JournalEntryForm(initial={'date': datetime.today().date(), 'competencia': datetime.today().strftime('%m/%Y')})
        formset = JournalLineFormSet(prefix='form')
    return render(request, 'contabilidade/lancamento_form.html', {'form': form, 'formset': formset})


@transaction.atomic
def journal_update(request: HttpRequest, pk: int) -> HttpResponse:
    entry = get_object_or_404(JournalEntry, pk=pk)
    if request.method == 'POST':
        form = JournalEntryForm(request.POST, instance=entry)
        formset = JournalLineFormSet(request.POST, instance=entry, prefix='form')
        if form.is_valid() and formset.is_valid():
            entry = form.save(commit=False)
            entry.save()
            form.save_m2m()
            instances = formset.save(commit=False)
            # Delete marcados
            for obj in formset.deleted_objects:
                obj.delete()
            for line in instances:
                line.entry = entry
                line.save()
            messages.success(request, 'Lançamento atualizado com sucesso!')
            return redirect('contabilidade:journal_list')
    else:
        form = JournalEntryForm(instance=entry)
        formset = JournalLineFormSet(instance=entry, prefix='form')
    return render(request, 'contabilidade/lancamento_form.html', {'form': form, 'formset': formset, 'entry': entry})


@transaction.atomic
def journal_delete(request: HttpRequest, pk: int) -> HttpResponse:
    entry = get_object_or_404(JournalEntry, pk=pk)
    if request.method == 'POST':
        entry.delete()
        messages.success(request, 'Lançamento removido!')
        return redirect('contabilidade:journal_list')
    return render(request, 'contabilidade/lancamento_delete_confirm.html', {'entry': entry})


def balancete(request: HttpRequest) -> HttpResponse:
    start = request.GET.get('inicio')
    end = request.GET.get('fim')
    conta = request.GET.get('conta')
    start_dt = datetime.fromisoformat(start).date() if start else None
    end_dt = datetime.fromisoformat(end).date() if end else None
    account_id = int(conta) if conta else None
    linhas = trial_balance(start_dt, end_dt, account_id=account_id, include_descendants=True)
    total_debitos = sum(float(i['sum_debit'] or 0) for i in linhas)
    total_creditos = sum(float(i['sum_credit'] or 0) for i in linhas)
    ctx = {
        'linhas': linhas,
        'start': start_dt,
        'end': end_dt,
        'conta': account_id,
        'contas': Account.objects.order_by('code'),
        'total_debitos': total_debitos,
        'total_creditos': total_creditos,
    }
    return render(request, 'contabilidade/balancete.html', ctx)


def dre(request: HttpRequest) -> HttpResponse:
    start = request.GET.get('inicio')
    end = request.GET.get('fim')
    start_dt = datetime.fromisoformat(start).date() if start else None
    end_dt = datetime.fromisoformat(end).date() if end else None
    data = income_statement(start_dt, end_dt)
    return render(request, 'contabilidade/dre.html', {'data': data, 'start': start_dt, 'end': end_dt})


# Modelos de lançamento
def template_list(request: HttpRequest) -> HttpResponse:
    q = request.GET.get('q', '').strip()
    qs = JournalTemplate.objects.select_related('debit_account', 'credit_account', 'cost_center').prefetch_related('tags')
    if q:
        qs = qs.filter(name__icontains=q)
    qs = qs.order_by('name')
    return render(request, 'contabilidade/templates_list.html', {'items': qs, 'q': q})


def template_create(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        form = JournalTemplateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Modelo criado com sucesso!')
            return redirect('contabilidade:template_list')
    else:
        form = JournalTemplateForm()
    return render(request, 'contabilidade/template_form.html', {'form': form})


def template_update(request: HttpRequest, pk: int) -> HttpResponse:
    obj = get_object_or_404(JournalTemplate, pk=pk)
    if request.method == 'POST':
        form = JournalTemplateForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Modelo atualizado!')
            return redirect('contabilidade:template_list')
    else:
        form = JournalTemplateForm(instance=obj)
    return render(request, 'contabilidade/template_form.html', {'form': form, 'obj': obj})


def template_delete(request: HttpRequest, pk: int) -> HttpResponse:
    obj = get_object_or_404(JournalTemplate, pk=pk)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, 'Modelo removido!')
        return redirect('contabilidade:template_list')
    return render(request, 'contabilidade/template_delete_confirm.html', {'obj': obj})


# Centros de Custo
def costcenter_list(request: HttpRequest) -> HttpResponse:
    q = request.GET.get('q', '').strip()
    qs = CostCenter.objects.all()
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(code__icontains=q)
    qs = qs.order_by('code')
    form = CostCenterForm()
    return render(request, 'contabilidade/centros_custo_list.html', {'items': qs, 'form': form, 'q': q})


def costcenter_create(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        form = CostCenterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Centro de Custo criado com sucesso!')
            return redirect('contabilidade:costcenter_list')
    else:
        form = CostCenterForm()
    return render(request, 'contabilidade/costcenter_form.html', {'form': form})


def costcenter_update(request: HttpRequest, pk: int) -> HttpResponse:
    obj = get_object_or_404(CostCenter, pk=pk)
    if request.method == 'POST':
        form = CostCenterForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Centro de Custo atualizado!')
            return redirect('contabilidade:costcenter_list')
    else:
        form = CostCenterForm(instance=obj)
    return render(request, 'contabilidade/costcenter_form.html', {'form': form, 'obj': obj})


def costcenter_delete(request: HttpRequest, pk: int) -> HttpResponse:
    obj = get_object_or_404(CostCenter, pk=pk)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, 'Centro de Custo removido!')
        return redirect('contabilidade:costcenter_list')
    return render(request, 'contabilidade/costcenter_delete_confirm.html', {'obj': obj})


# Tags
def tag_list(request: HttpRequest) -> HttpResponse:
    q = request.GET.get('q', '').strip()
    qs = Tag.objects.all()
    if q:
        qs = qs.filter(name__icontains=q)
    qs = qs.order_by('name')
    form = TagForm()
    return render(request, 'contabilidade/tags_list.html', {'items': qs, 'form': form, 'q': q})


def tag_create(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        form = TagForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Tag criada com sucesso!')
            return redirect('contabilidade:tag_list')
    else:
        form = TagForm()
    return render(request, 'contabilidade/tag_form.html', {'form': form})


def tag_update(request: HttpRequest, pk: int) -> HttpResponse:
    obj = get_object_or_404(Tag, pk=pk)
    if request.method == 'POST':
        form = TagForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Tag atualizada!')
            return redirect('contabilidade:tag_list')
    else:
        form = TagForm(instance=obj)
    return render(request, 'contabilidade/tag_form.html', {'form': form, 'obj': obj})


def tag_delete(request: HttpRequest, pk: int) -> HttpResponse:
    obj = get_object_or_404(Tag, pk=pk)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, 'Tag removida!')
        return redirect('contabilidade:tag_list')
    return render(request, 'contabilidade/tag_delete_confirm.html', {'obj': obj})


@transaction.atomic
def quick_journal(request: HttpRequest) -> HttpResponse:
    has_templates = JournalTemplate.objects.exists()
    today = date.today()
    initial = {'date': today, 'competencia': today.strftime('%m/%Y')}
    template_id = request.GET.get('modelo')
    selected_template = None
    if template_id:
        selected_template = JournalTemplate.objects.select_related('debit_account', 'credit_account', 'cost_center').prefetch_related('tags').filter(pk=template_id).first()
        if selected_template:
            initial['template'] = selected_template
            if selected_template.memo_default:
                initial['memo'] = selected_template.memo_default
            if selected_template.cost_center:
                initial['cost_center'] = selected_template.cost_center_id
            if selected_template.tags.exists():
                initial['tags'] = list(selected_template.tags.values_list('pk', flat=True))

    if request.method == 'POST':
        form = QuickJournalForm(request.POST, request=request)
        if form.is_valid():
            template = form.cleaned_data['template']
            lanc_date = form.cleaned_data['date']
            amount = form.cleaned_data['amount']
            competencia = form.cleaned_data['competencia']
            memo = form.cleaned_data['memo'] or template.memo_default
            cost_center = form.cleaned_data['cost_center'] or template.cost_center
            tags = form.cleaned_data['tags'] or None

            create_journal_entry_from_template(
                template,
                date=lanc_date,
                amount=amount,
                memo=memo,
                competencia=competencia,
                cost_center=cost_center,
                tags=tags,
            )
            messages.success(request, 'Lançamento criado a partir do modelo!')
            return redirect('contabilidade:journal_list')
        else:
            template_value = form.data.get('template')
            if template_value:
                selected_template = JournalTemplate.objects.select_related('debit_account', 'credit_account', 'cost_center').prefetch_related('tags').filter(pk=template_value).first()
    else:
        form = QuickJournalForm(initial=initial, request=request)
        if not selected_template:
            sel_value = form.initial.get('template')
            if sel_value:
                if isinstance(sel_value, JournalTemplate):
                    selected_template = sel_value
                else:
                    selected_template = JournalTemplate.objects.select_related('debit_account', 'credit_account', 'cost_center').prefetch_related('tags').filter(pk=sel_value).first()

    context = {
        'form': form,
        'selected_template': selected_template,
        'has_templates': has_templates,
    }
    return render(request, 'contabilidade/quick_journal.html', context)

