from __future__ import annotations

from datetime import date

from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from contabilidade.services import create_journal_entry_from_template
from financeiro.forms import (
    FinanceEntryForm,
    FinanceFilterForm,
    FinanceLiquidationForm,
    PersonForm,
)
from financeiro.models import FinanceEntry, FinanceEntryStatus, FinanceEntryType, Person


def person_list(request):
    q = request.GET.get('q', '').strip()
    pessoas = Person.objects.all()
    if q:
        pessoas = pessoas.filter(name__icontains=q)
    pessoas = pessoas.order_by('name')
    form = PersonForm()
    context = {
        'pessoas': pessoas,
        'q': q,
    }
    return render(request, 'financeiro/pessoas_list.html', context)


def person_create(request):
    if request.method == 'POST':
        form = PersonForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Pessoa cadastrada com sucesso!')
            return redirect('financeiro:person_list')
    else:
        form = PersonForm()
    return render(request, 'financeiro/pessoa_form.html', {'form': form})


def person_update(request, pk: int):
    pessoa = get_object_or_404(Person, pk=pk)
    if request.method == 'POST':
        form = PersonForm(request.POST, instance=pessoa)
        if form.is_valid():
            form.save()
            messages.success(request, 'Pessoa atualizada com sucesso!')
            return redirect('financeiro:person_list')
    else:
        form = PersonForm(instance=pessoa)
    return render(request, 'financeiro/pessoa_form.html', {'form': form, 'pessoa': pessoa})


def person_delete(request, pk: int):
    pessoa = get_object_or_404(Person, pk=pk)
    if request.method == 'POST':
        pessoa.delete()
        messages.success(request, 'Pessoa removida!')
        return redirect('financeiro:person_list')
    return render(request, 'financeiro/pessoa_delete_confirm.html', {'pessoa': pessoa})


def entry_list(request):
    form = FinanceFilterForm(request.GET or None)
    qs = FinanceEntry.objects.select_related('person', 'modelo_lancamento').prefetch_related('payments')
    if form.is_valid():
        q = form.cleaned_data.get('q')
        if q:
            qs = qs.filter(Q(description__icontains=q) | Q(person__name__icontains=q) | Q(document__icontains=q))
        entry_type = form.cleaned_data.get('entry_type')
        if entry_type:
            qs = qs.filter(entry_type=entry_type)
        status = form.cleaned_data.get('status')
        if status:
            if status == FinanceEntryStatus.VENCIDO:
                qs = qs.filter(Q(status=FinanceEntryStatus.ABERTO, data_vencimento__lt=timezone.localdate()) | Q(status=FinanceEntryStatus.VENCIDO))
            else:
                qs = qs.filter(status=status)
    qs = qs.order_by('-data_vencimento', '-id')
    context = {
        'entries': qs,
        'filter_form': form,
        'today': timezone.localdate(),
    }
    return render(request, 'financeiro/financeiro_list.html', context)


def entry_create(request):
    if request.method == 'POST':
        form = FinanceEntryForm(request.POST)
        if form.is_valid():
            instance = form.save(commit=False)
            if instance.status == FinanceEntryStatus.PAGO:
                form.add_error('status', 'Use a liquidacao para marcar um titulo como pago.')
            else:
                instance.save()
                instance.refresh_status()
                messages.success(request, 'Titulo cadastrado com sucesso!')
                return redirect('financeiro:entry_list')
    else:
        form = FinanceEntryForm(initial={'status': FinanceEntryStatus.ABERTO})
    return render(request, 'financeiro/financeiro_form.html', {'form': form})


def entry_update(request, pk: int):
    entry = get_object_or_404(FinanceEntry, pk=pk)
    if request.method == 'POST':
        form = FinanceEntryForm(request.POST, instance=entry)
        if form.is_valid():
            instance = form.save(commit=False)
            if instance.status == FinanceEntryStatus.PAGO and not entry.data_liquidacao:
                form.add_error('status', 'Use a liquidacao para marcar um titulo como pago.')
            else:
                instance.save()
                instance.refresh_status()
                messages.success(request, 'Titulo atualizado com sucesso!')
                return redirect('financeiro:entry_list')
    else:
        form = FinanceEntryForm(instance=entry)
    return render(request, 'financeiro/financeiro_form.html', {'form': form, 'entry': entry})


def entry_delete(request, pk: int):
    entry = get_object_or_404(FinanceEntry, pk=pk)
    if request.method == 'POST':
        entry.delete()
        messages.success(request, 'Titulo removido.')
        return redirect('financeiro:entry_list')
    return render(request, 'financeiro/financeiro_delete_confirm.html', {'entry': entry})


def entry_liquidate(request, pk: int):
    entry = get_object_or_404(FinanceEntry.objects.select_related('modelo_lancamento'), pk=pk)
    if entry.status in {FinanceEntryStatus.PAGO, FinanceEntryStatus.CANCELADO}:
        return HttpResponseBadRequest('Título não pode ser liquidado.')

    if request.method == 'POST':
        form = FinanceLiquidationForm(request.POST, entry=entry)
        if form.is_valid():
            data_liquidacao = form.cleaned_data['data_liquidacao']
            valor_liquidado = form.cleaned_data['valor_liquidado']
            observacao = form.cleaned_data['observacao']
            memo = entry.description
            competencia = data_liquidacao.strftime('%m/%Y')
            if observacao:
                memo = f"{memo} - {observacao}"
            journal_entry = create_journal_entry_from_template(
                entry.modelo_lancamento,
                date=data_liquidacao,
                amount=valor_liquidado,
                memo=memo,
                competencia=competencia,
            )
            entry.register_payment(
                data_liquidacao=data_liquidacao,
                valor_liquidado=valor_liquidado,
                observacao=observacao,
                journal_entry=journal_entry,
            )
            if entry.status == FinanceEntryStatus.PAGO:
                success_message = 'Titulo liquidado e lancamento contabil gerado!'
            else:
                success_message = 'Pagamento parcial registrado e lancamento contabil gerado.'
            messages.success(request, success_message)
            if request.headers.get('HX-Request'):
                response = HttpResponse(status=204)
                response['HX-Redirect'] = reverse('financeiro:entry_list')
                return response
            return redirect('financeiro:entry_list')
    else:
        form = FinanceLiquidationForm(entry=entry, initial={
            'data_liquidacao': timezone.localdate(),
            'valor_liquidado': entry.saldo,
        })

    template = 'financeiro/financeiro_liquidar_form.html'
    context = {'form': form, 'entry': entry}
    if request.headers.get('HX-Request'):
        return render(request, template, context)
    return render(request, 'financeiro/financeiro_liquidar_page.html', context)
