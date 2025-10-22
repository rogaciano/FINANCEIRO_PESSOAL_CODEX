from __future__ import annotations

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models


class AccountType(models.TextChoices):
    ATIVO = 'AT', 'Ativo'
    PASSIVO = 'PA', 'Passivo'
    PATRIMONIO_LIQUIDO = 'PL', 'Patrimônio Líquido'
    RECEITA = 'RE', 'Receita'
    DESPESA = 'DE', 'Despesa'


class Account(models.Model):
    code = models.CharField('Código', max_length=20, unique=True)
    name = models.CharField('Nome', max_length=120)
    type = models.CharField('Tipo', max_length=2, choices=AccountType.choices)
    parent = models.ForeignKey('self', verbose_name='Conta Pai', null=True, blank=True, related_name='children', on_delete=models.PROTECT)
    is_active = models.BooleanField('Ativa', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Conta'
        verbose_name_plural = 'Plano de Contas'
        ordering = ['code']

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.code} - {self.name}"


class JournalEntry(models.Model):
    date = models.DateField('Data')
    memo = models.CharField('Histórico', max_length=255, blank=True)
    competencia = models.CharField(
        'Competência',
        max_length=7,
        validators=[RegexValidator(r'^\d{2}/\d{4}$', 'Informe no formato mm/aaaa')],
        help_text='Formato mm/aaaa',
    )
    cost_center = models.ForeignKey(
        'CostCenter',
        verbose_name='Centro de Custo',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    tags = models.ManyToManyField('Tag', verbose_name='Tags', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Lançamento'
        verbose_name_plural = 'Lançamentos'
        ordering = ['-date', '-id']

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.date} #{self.pk or ''}"

    @property
    def total_debit(self):
        return self.lines.aggregate(total=models.Sum('debit'))['total'] or 0

    @property
    def total_credit(self):
        return self.lines.aggregate(total=models.Sum('credit'))['total'] or 0

    def clean(self):
        super().clean()
        # Only validate sums when instance has lines in memory (forms) or already persisted
        if self.pk:
            debit = self.total_debit
            credit = self.total_credit
            if round(float(debit), 2) != round(float(credit), 2):
                raise ValidationError('Lançamento não está balanceado (débitos != créditos).')


class JournalLine(models.Model):
    entry = models.ForeignKey(JournalEntry, verbose_name='Lançamento', related_name='lines', on_delete=models.CASCADE)
    account = models.ForeignKey(Account, verbose_name='Conta', on_delete=models.PROTECT)
    description = models.CharField('Descrição', max_length=255, blank=True)
    debit = models.DecimalField('Débito', max_digits=12, decimal_places=2, default=0)
    credit = models.DecimalField('Crédito', max_digits=12, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'Linha do Lançamento'
        verbose_name_plural = 'Linhas do Lançamento'

    def clean(self):
        super().clean()
        if self.debit and self.credit:
            raise ValidationError('Uma linha não pode ter débito e crédito ao mesmo tempo.')
        if (self.debit or 0) < 0 or (self.credit or 0) < 0:
            raise ValidationError('Valores negativos não são permitidos.')
        if (self.debit or 0) == 0 and (self.credit or 0) == 0:
            raise ValidationError('Informe um valor de débito ou crédito.')


class CostCenter(models.Model):
    code = models.CharField('Código', max_length=20, unique=True)
    name = models.CharField('Nome', max_length=120)
    is_active = models.BooleanField('Ativo', default=True)

    class Meta:
        verbose_name = 'Centro de Custo'
        verbose_name_plural = 'Centros de Custo'
        ordering = ['code']

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.code} - {self.name}"


class Tag(models.Model):
    name = models.CharField('Nome', max_length=50, unique=True)

    class Meta:
        verbose_name = 'Tag'
        verbose_name_plural = 'Tags'
        ordering = ['name']

    def __str__(self) -> str:  # pragma: no cover
        return self.name


class JournalTemplate(models.Model):
    name = models.CharField('Nome do Modelo', max_length=120, unique=True)
    memo_default = models.CharField('Descrição Padrão', max_length=255, blank=True)
    debit_account = models.ForeignKey(
        Account,
        verbose_name='Conta Débito Padrão',
        related_name='templates_debit',
        on_delete=models.PROTECT,
    )
    credit_account = models.ForeignKey(
        Account,
        verbose_name='Conta Crédito Padrão',
        related_name='templates_credit',
        on_delete=models.PROTECT,
    )
    cost_center = models.ForeignKey(
        CostCenter,
        verbose_name='Centro de Custo Padrão',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    tags = models.ManyToManyField('Tag', verbose_name='Tags Padrão', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Modelo de Lançamento'
        verbose_name_plural = 'Modelos de Lançamento'
        ordering = ['name']

    def __str__(self) -> str:  # pragma: no cover
        return self.name
