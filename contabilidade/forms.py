from django import forms
from django.forms import inlineformset_factory, BaseInlineFormSet

from .models import Account, JournalEntry, JournalLine, CostCenter, Tag, JournalTemplate


class AccountForm(forms.ModelForm):
    class Meta:
        model = Account
        fields = ['code', 'name', 'type', 'parent', 'is_active']


class JournalEntryForm(forms.ModelForm):
    class Meta:
        model = JournalEntry
        fields = ['date', 'competencia', 'memo', 'cost_center', 'tags']
        widgets = {
            'tags': forms.SelectMultiple(attrs={'size': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cost_center'].queryset = CostCenter.objects.filter(is_active=True).order_by('code')
        self.fields['tags'].queryset = Tag.objects.order_by('name')


class JournalLineForm(forms.ModelForm):
    class Meta:
        model = JournalLine
        fields = ['account', 'description', 'debit', 'credit']


class BalancedLinesFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        total_debit = 0
        total_credit = 0
        has_form = False
        for form in self.forms:
            if not hasattr(form, 'cleaned_data'):
                continue
            if form.cleaned_data.get('DELETE'):
                continue
            if not form.cleaned_data:
                continue
            has_form = True
            total_debit += float(form.cleaned_data.get('debit') or 0)
            total_credit += float(form.cleaned_data.get('credit') or 0)
        if has_form and round(total_debit, 2) != round(total_credit, 2):
            raise forms.ValidationError('Soma de débitos deve ser igual à soma de créditos.')


JournalLineFormSet = inlineformset_factory(
    parent_model=JournalEntry,
    model=JournalLine,
    form=JournalLineForm,
    formset=BalancedLinesFormSet,
    fields=['account', 'description', 'debit', 'credit'],
    extra=2,
    can_delete=True,
)


class CostCenterForm(forms.ModelForm):
    class Meta:
        model = CostCenter
        fields = [
            'code',
            'name',
            'is_active',
        ]


class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = [
            'name',
        ]


class JournalTemplateForm(forms.ModelForm):
    class Meta:
        model = JournalTemplate
        fields = [
            'name',
            'memo_default',
            'debit_account',
            'credit_account',
            'cost_center',
            'tags',
        ]
        widgets = {
            'tags': forms.SelectMultiple(attrs={'size': 4}),
        }


class QuickJournalForm(forms.Form):
    template = forms.ModelChoiceField(
        queryset=JournalTemplate.objects.all(),
        label='Modelo',
        help_text='Selecione um modelo pré-configurado',
    )
    date = forms.DateField(label='Data')
    amount = forms.DecimalField(label='Valor', max_digits=12, decimal_places=2, min_value=0.01)
    competencia = forms.RegexField(label='Competência', regex=r'^\d{2}/\d{4}$', help_text='mm/aaaa')
    cost_center = forms.ModelChoiceField(queryset=CostCenter.objects.all(), label='Centro de Custo', required=False)
    tags = forms.ModelMultipleChoiceField(queryset=Tag.objects.all(), label='Tags', required=False)
    memo = forms.CharField(label='Descrição', max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        self.fields['template'].queryset = JournalTemplate.objects.select_related('debit_account', 'credit_account', 'cost_center').prefetch_related('tags').order_by('name')
        self.fields['template'].empty_label = 'Selecione um modelo'
        self.fields['template'].widget.attrs.setdefault('onchange', "if(this.value){window.location='?modelo='+this.value;}else{window.location='?';}")
        self.fields['cost_center'].queryset = CostCenter.objects.filter(is_active=True).order_by('code')
        self.fields['tags'].queryset = Tag.objects.order_by('name')

    def clean(self):
        cleaned = super().clean()
        template = cleaned.get('template')
        memo = cleaned.get('memo')
        if template and not memo:
            cleaned['memo'] = template.memo_default
        return cleaned

