from datetime import date
from decimal import Decimal
from typing import Optional, Set

from django.db.models import Sum, Value, ExpressionWrapper
from django.db import models
from django.db.models.functions import Coalesce

from .models import Account, AccountType, JournalEntry, JournalLine


def account_with_descendants_ids(account_id: int) -> Set[int]:
    """Return a set of the account id and all descendant account ids."""
    ids = set()
    queue = [account_id]
    while queue:
        current = queue.pop(0)
        ids.add(current)
        children = Account.objects.filter(parent_id=current).values_list('id', flat=True)
        queue.extend(list(children))
    return ids


def trial_balance(start: Optional[date] = None, end: Optional[date] = None, account_id: Optional[int] = None, include_descendants: bool = True):
    qs = JournalLine.objects.select_related('account', 'entry')
    if start:
        qs = qs.filter(entry__date__gte=start)
    if end:
        qs = qs.filter(entry__date__lte=end)
    if account_id:
        if include_descendants:
            ids = account_with_descendants_ids(account_id)
            qs = qs.filter(account_id__in=list(ids))
        else:
            qs = qs.filter(account_id=account_id)

    zero = Value(0, output_field=models.DecimalField(max_digits=12, decimal_places=2))
    debit_sum = Coalesce(Sum('debit'), zero)
    credit_sum = Coalesce(Sum('credit'), zero)
    balance_expr = ExpressionWrapper(debit_sum - credit_sum, output_field=models.DecimalField(max_digits=12, decimal_places=2))
    agg = qs.values('account_id', 'account__code', 'account__name', 'account__type').annotate(
        sum_debit=debit_sum,
        sum_credit=credit_sum,
        balance=balance_expr,
    ).order_by('account__code')
    return list(agg)


def income_statement(start: Optional[date] = None, end: Optional[date] = None):
    qs = JournalLine.objects.select_related('account', 'entry')
    if start:
        qs = qs.filter(entry__date__gte=start)
    if end:
        qs = qs.filter(entry__date__lte=end)

    zero = Value(0, output_field=models.DecimalField(max_digits=12, decimal_places=2))
    rec_agg = qs.filter(account__type=AccountType.RECEITA).aggregate(
        cred=Coalesce(Sum('credit'), zero),
        deb=Coalesce(Sum('debit'), zero),
    )
    receitas = (rec_agg['cred'] or 0) - (rec_agg['deb'] or 0)

    des_agg = qs.filter(account__type=AccountType.DESPESA).aggregate(
        deb=Coalesce(Sum('debit'), zero),
        cred=Coalesce(Sum('credit'), zero),
    )
    despesas = (des_agg['deb'] or 0) - (des_agg['cred'] or 0)

    resultado = float(receitas) - float(despesas)
    return {
        'receitas': float(receitas),
        'despesas': float(despesas),
        'resultado': resultado,
    }


def create_journal_entry_from_template(template, *, date, amount, memo, competencia=None, cost_center=None, tags=None):
    """Create a journal entry using a JournalTemplate and return it."""
    amount = Decimal(amount)
    competencia = competencia or date.strftime('%m/%Y')
    entry = JournalEntry.objects.create(
        date=date,
        memo=memo,
        competencia=competencia,
        cost_center=cost_center or template.cost_center,
    )

    if tags is not None:
        entry.tags.set(tags)
    elif template.tags.exists():
        entry.tags.set(template.tags.all())

    JournalLine.objects.create(entry=entry, account=template.debit_account, debit=amount)
    JournalLine.objects.create(entry=entry, account=template.credit_account, credit=amount)
    return entry
