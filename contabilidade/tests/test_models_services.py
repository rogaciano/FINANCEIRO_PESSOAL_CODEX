from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase

from contabilidade.models import Account, AccountType, JournalEntry, JournalLine, JournalTemplate
from contabilidade.services import trial_balance, income_statement


class AccountingTests(TestCase):
    def setUp(self):
        # Plano mínimo
        self.caixa = Account.objects.create(code='1.1.1', name='Caixa', type=AccountType.ATIVO)
        self.receita = Account.objects.create(code='4.1.1', name='Salários', type=AccountType.RECEITA)
        self.despesa = Account.objects.create(code='5.1.1', name='Alimentação', type=AccountType.DESPESA)

    def test_journal_line_validation(self):
        entry = JournalEntry.objects.create(date=date.today(), memo='Teste', competencia=date.today().strftime('%m/%Y'))
        # Linha inválida com débito e crédito
        line = JournalLine(entry=entry, account=self.caixa, debit=10, credit=10)
        with self.assertRaises(ValidationError):
            line.full_clean()

    def test_double_entry_balance_enforced_in_formset_like(self):
        entry = JournalEntry.objects.create(date=date.today(), memo='Venda', competencia=date.today().strftime('%m/%Y'))
        JournalLine.objects.create(entry=entry, account=self.caixa, debit=100)
        JournalLine.objects.create(entry=entry, account=self.receita, credit=100)
        # Totais balanceados
        self.assertEqual(float(entry.total_debit), 100.0)
        self.assertEqual(float(entry.total_credit), 100.0)

    def test_trial_balance_and_dre(self):
        d = date(2024, 1, 10)
        e1 = JournalEntry.objects.create(date=d, memo='Receita', competencia='01/2024')
        JournalLine.objects.create(entry=e1, account=self.caixa, debit=200)
        JournalLine.objects.create(entry=e1, account=self.receita, credit=200)

        e2 = JournalEntry.objects.create(date=d, memo='Despesa', competencia='01/2024')
        JournalLine.objects.create(entry=e2, account=self.despesa, debit=50)
        JournalLine.objects.create(entry=e2, account=self.caixa, credit=50)

        tb = trial_balance()
        # Deve ter somatórios por conta
        codes = {row['account__code'] for row in tb}
        self.assertIn('1.1.1', codes)
        self.assertIn('4.1.1', codes)
        self.assertIn('5.1.1', codes)

        dre = income_statement()
        self.assertAlmostEqual(dre['receitas'], 200.0)
        self.assertAlmostEqual(dre['despesas'], 50.0)
        self.assertAlmostEqual(dre['resultado'], 150.0)

    def test_journal_template_str(self):
        tmpl = JournalTemplate.objects.create(
            name='Modelo Teste',
            memo_default='Desc padrão',
            debit_account=self.despesa,
            credit_account=self.caixa,
        )
        self.assertEqual(str(tmpl), 'Modelo Teste')
