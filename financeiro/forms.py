from __future__ import annotations

from decimal import Decimal

from django import forms

from contabilidade.models import JournalTemplate
from financeiro.models import Person, FinanceEntry, FinanceEntryStatus, FinanceEntryType

DATE_INPUT_FORMAT = "%Y-%m-%d"


class PersonForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = [
            "name",
            "person_type",
            "document",
            "contact_name",
            "phone",
            "email",
            "is_active",
        ]


class FinanceEntryForm(forms.ModelForm):
    data_emissao = forms.DateField(
        label="Data de emissao",
        widget=forms.DateInput(attrs={'type': 'date'}, format=DATE_INPUT_FORMAT),
        input_formats=[DATE_INPUT_FORMAT],
    )
    data_vencimento = forms.DateField(
        label="Data de vencimento",
        widget=forms.DateInput(attrs={'type': 'date'}, format=DATE_INPUT_FORMAT),
        input_formats=[DATE_INPUT_FORMAT],
    )
    valor_previsto = forms.DecimalField(
        label="Valor previsto",
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'step': '0.01', 'inputmode': 'decimal', 'min': '0.01'}),
    )

    class Meta:
        model = FinanceEntry
        fields = [
            "entry_type",
            "person",
            "description",
            "document",
            "data_emissao",
            "data_vencimento",
            "valor_previsto",
            "modelo_lancamento",
            "status",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['person'].queryset = Person.objects.filter(is_active=True).order_by('name')
        self.fields['modelo_lancamento'].queryset = JournalTemplate.objects.order_by('name')


class FinanceFilterForm(forms.Form):
    q = forms.CharField(label="Buscar", required=False)
    entry_type = forms.ChoiceField(
        label="Tipo",
        required=False,
        choices=[("", "Todos")] + list(FinanceEntryType.choices),
    )
    status = forms.ChoiceField(
        label="Status",
        required=False,
        choices=[
            ("", "Todos"),
            (FinanceEntryStatus.ABERTO, "Abertos"),
            (FinanceEntryStatus.PARCIAL, "Parciais"),
            (FinanceEntryStatus.PAGO, "Pagos/Recebidos"),
            (FinanceEntryStatus.VENCIDO, "Vencidos"),
            (FinanceEntryStatus.CANCELADO, "Cancelados"),
        ],
    )


class FinanceLiquidationForm(forms.Form):
    data_liquidacao = forms.DateField(
        label="Data da liquidacao",
        widget=forms.DateInput(attrs={'type': 'date'}, format=DATE_INPUT_FORMAT),
        input_formats=[DATE_INPUT_FORMAT],
    )
    valor_liquidado = forms.DecimalField(
        label="Valor",
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.01'),
        help_text="Informe o valor recebido ou pago; parcial eh permitido.",
        widget=forms.NumberInput(attrs={'step': '0.01', 'inputmode': 'decimal', 'min': '0.01'}),
    )
    observacao = forms.CharField(label="Observacao", max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        self.entry = kwargs.pop("entry")
        super().__init__(*args, **kwargs)
        if not self.initial.get("data_liquidacao"):
            self.initial["data_liquidacao"] = self.entry.data_vencimento or None
        if not self.initial.get("valor_liquidado"):
            self.initial["valor_liquidado"] = getattr(self.entry, "saldo", self.entry.valor_previsto)

    def clean_valor_liquidado(self):
        valor = self.cleaned_data["valor_liquidado"]
        saldo = self.entry.saldo
        if saldo <= Decimal("0"):
            raise forms.ValidationError("O titulo ja esta totalmente liquidado.")
        if valor > saldo:
            raise forms.ValidationError(f"Valor informado excede o saldo em aberto (R$ {saldo:.2f}).")
        return valor
