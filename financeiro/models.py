from __future__ import annotations

from datetime import date

from decimal import Decimal
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.utils import timezone

from contabilidade.models import JournalTemplate, JournalEntry


class PersonType(models.TextChoices):
    FISICA = "FISICA", "Física"
    JURIDICA = "JURIDICA", "Jurídica"


class Person(models.Model):
    name = models.CharField("Nome", max_length=150)
    person_type = models.CharField("Tipo", max_length=10, choices=PersonType.choices)
    document = models.CharField(
        "Documento",
        max_length=18,
        blank=True,
        help_text="CPF ou CNPJ",
        validators=[RegexValidator(r"^[0-9.\-/]*$", "Use apenas números e os caracteres .- /")],
    )
    contact_name = models.CharField("Contato", max_length=120, blank=True)
    phone = models.CharField("Telefone", max_length=30, blank=True)
    email = models.EmailField("E-mail", blank=True)
    is_active = models.BooleanField("Ativo", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Pessoa"
        verbose_name_plural = "Pessoas"

    def __str__(self) -> str:  # pragma: no cover
        return self.name


class FinanceEntryType(models.TextChoices):
    PAGAR = "PAGAR", "Pagar"
    RECEBER = "RECEBER", "Receber"


class FinanceEntryStatus(models.TextChoices):
    ABERTO = "ABERTO", "Aberto"
    PARCIAL = "PARCIAL", "Parcial"
    PAGO = "PAGO", "Pago/Recebido"
    VENCIDO = "VENCIDO", "Vencido"
    CANCELADO = "CANCELADO", "Cancelado"


class FinanceEntryPayment(models.Model):
    entry = models.ForeignKey('FinanceEntry', related_name='payments', on_delete=models.CASCADE)
    date = models.DateField("Data")
    amount = models.DecimalField("Valor", max_digits=12, decimal_places=2)
    note = models.CharField("Observacao", max_length=255, blank=True)
    journal_entry = models.ForeignKey(JournalEntry, null=True, blank=True, related_name='financeiro_payments', on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-id']
        verbose_name = "Pagamento"
        verbose_name_plural = "Pagamentos"

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.date} - {self.amount}"


class FinanceEntry(models.Model):
    entry_type = models.CharField("Tipo", max_length=10, choices=FinanceEntryType.choices)
    person = models.ForeignKey(Person, verbose_name="Pessoa", on_delete=models.PROTECT, related_name="finance_entries")
    description = models.CharField("Descricao", max_length=255)
    document = models.CharField("Documento", max_length=60, blank=True)
    data_emissao = models.DateField("Data de emissao")
    data_vencimento = models.DateField("Data de vencimento")
    valor_previsto = models.DecimalField("Valor previsto", max_digits=12, decimal_places=2)
    modelo_lancamento = models.ForeignKey(
        JournalTemplate,
        verbose_name="Modelo de lancamento",
        on_delete=models.PROTECT,
        related_name="finance_entries",
    )
    status = models.CharField(
        "Status",
        max_length=10,
        choices=FinanceEntryStatus.choices,
        default=FinanceEntryStatus.ABERTO,
    )
    data_liquidacao = models.DateField("Data da ultima liquidacao", null=True, blank=True)
    valor_liquidado = models.DecimalField("Valor da ultima liquidacao", max_digits=12, decimal_places=2, null=True, blank=True)
    observacao_liquidacao = models.CharField("Observacao", max_length=255, blank=True)
    journal_entry = models.ForeignKey(
        JournalEntry,
        verbose_name="Ultimo lancamento contabil",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="financeiro_entries",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-data_vencimento", "-id"]
        verbose_name = "Titulo Financeiro"
        verbose_name_plural = "Titulos Financeiros"

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.get_entry_type_display()} - {self.description}"

    @property
    def total_liquidado(self) -> Decimal:
        return self.payments.aggregate(total=Coalesce(Sum('amount'), Decimal('0')))['total'] or Decimal('0')

    @property
    def saldo(self) -> Decimal:
        return self.valor_previsto - self.total_liquidado

    @property
    def is_overdue(self) -> bool:
        if self.status == FinanceEntryStatus.CANCELADO:
            return False
        if self.saldo <= Decimal('0'):
            return False
        return self.data_vencimento < timezone.localdate()

    @property
    def display_status(self) -> str:
        if self.status == FinanceEntryStatus.CANCELADO:
            return self.get_status_display()
        status = self._compute_status()
        if status == FinanceEntryStatus.VENCIDO:
            return 'Vencido'
        return status.label

    def _compute_status(self) -> FinanceEntryStatus:
        if self.status == FinanceEntryStatus.CANCELADO:
            return FinanceEntryStatus.CANCELADO
        saldo = self.saldo
        today = timezone.localdate()
        if saldo <= Decimal('0'):
            return FinanceEntryStatus.PAGO
        if self.data_vencimento < today:
            return FinanceEntryStatus.VENCIDO
        if self.total_liquidado > Decimal('0'):
            return FinanceEntryStatus.PARCIAL
        return FinanceEntryStatus.ABERTO

    def refresh_status(self, *, commit: bool = True) -> FinanceEntryStatus:
        if self.status == FinanceEntryStatus.CANCELADO:
            return FinanceEntryStatus.CANCELADO
        new_status = self._compute_status()
        if commit and new_status != self.status:
            self.status = new_status
            self.save(update_fields=['status', 'updated_at'])
        else:
            self.status = new_status
        return self.status

    def register_payment(
        self,
        *,
        data_liquidacao: date,
        valor_liquidado: Decimal,
        observacao: str = '',
        journal_entry: JournalEntry | None = None,
    ) -> 'FinanceEntryPayment':
        payment = FinanceEntryPayment.objects.create(
            entry=self,
            date=data_liquidacao,
            amount=valor_liquidado,
            note=observacao,
            journal_entry=journal_entry,
        )
        self.data_liquidacao = data_liquidacao
        self.valor_liquidado = valor_liquidado
        self.observacao_liquidacao = observacao
        if journal_entry:
            self.journal_entry = journal_entry
        self.refresh_status(commit=False)
        self.save(update_fields=[
            'data_liquidacao',
            'valor_liquidado',
            'observacao_liquidacao',
            'journal_entry',
            'status',
            'updated_at',
        ])
        return payment

    def mark_as_paid(
        self,
        *,
        data_liquidacao: date,
        valor_liquidado: Decimal,
        observacao: str = '',
        journal_entry: JournalEntry | None = None,
    ) -> None:
        self.register_payment(
            data_liquidacao=data_liquidacao,
            valor_liquidado=valor_liquidado,
            observacao=observacao,
            journal_entry=journal_entry,
        )
