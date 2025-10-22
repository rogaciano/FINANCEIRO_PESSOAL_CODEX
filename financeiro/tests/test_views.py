from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from contabilidade.models import Account, AccountType, JournalTemplate
from financeiro.models import FinanceEntry, FinanceEntryStatus, FinanceEntryType, Person


class FinanceiroTests(TestCase):
    def setUp(self):
        self.debit = Account.objects.create(code='1.1.1', name='Caixa', type=AccountType.ATIVO)
        self.credit = Account.objects.create(code='2.1.1', name='Fornecedores', type=AccountType.PASSIVO)
        self.template = JournalTemplate.objects.create(
            name='Pagamento Padrão',
            memo_default='Pagamento',
            debit_account=self.debit,
            credit_account=self.credit,
        )
        self.person = Person.objects.create(name='Fornecedor A', person_type='JURIDICA')

    def test_person_create(self):
        resp = self.client.post(reverse('financeiro:person_create'), {
            'name': 'Cliente B',
            'person_type': 'FISICA',
            'document': '12345678900',
            'is_active': True,
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Person.objects.filter(name='Cliente B').exists())

    def test_entry_create_and_liquidate(self):
        today = timezone.localdate()
        data_emissao = (today - timedelta(days=5)).isoformat()
        data_vencimento = (today + timedelta(days=5)).isoformat()
        data = {
            'entry_type': FinanceEntryType.PAGAR,
            'person': self.person.id,
            'description': 'Conta de luz',
            'document': 'NF-123',
            'data_emissao': data_emissao,
            'data_vencimento': data_vencimento,
            'valor_previsto': '150.00',
            'modelo_lancamento': self.template.id,
            'status': FinanceEntryStatus.ABERTO,
        }
        resp = self.client.post(reverse('financeiro:entry_create'), data)
        self.assertEqual(resp.status_code, 302)
        entry = FinanceEntry.objects.get(description='Conta de luz')
        self.assertEqual(entry.status, FinanceEntryStatus.ABERTO)

        liquidate_url = reverse('financeiro:entry_liquidate', args=[entry.id])
        first_payment_date = (timezone.localdate() + timedelta(days=1)).isoformat()
        resp = self.client.post(
            liquidate_url,
            {
                'data_liquidacao': first_payment_date,
                'valor_liquidado': '150.00',
                'observacao': 'Pago antes do vencimento',
            },
            HTTP_HX_REQUEST='true'
        )
        self.assertEqual(resp.status_code, 204)
        entry.refresh_from_db()
        self.assertEqual(entry.status, FinanceEntryStatus.PAGO)
        self.assertEqual(entry.total_liquidado, Decimal('150.00'))
        self.assertEqual(entry.saldo, Decimal('0'))
        self.assertEqual(entry.payments.count(), 1)
        self.assertAlmostEqual(entry.payments.first().amount, Decimal('150.00'))
        self.assertIsNotNone(entry.journal_entry)
        self.assertEqual(entry.journal_entry.lines.count(), 2)

    def test_entry_partial_payments(self):
        today = timezone.localdate()
        data_emissao = today - timedelta(days=10)
        data_vencimento = today + timedelta(days=5)
        entry = FinanceEntry.objects.create(
            entry_type=FinanceEntryType.RECEBER,
            person=self.person,
            description='Venda',
            data_emissao=data_emissao,
            data_vencimento=data_vencimento,
            valor_previsto=Decimal('200.00'),
            modelo_lancamento=self.template,
        )

        url = reverse('financeiro:entry_liquidate', args=[entry.id])
        first_payment = (today - timedelta(days=2)).isoformat()
        resp = self.client.post(url, {
            'data_liquidacao': first_payment,
            'valor_liquidado': '80.00',
            'observacao': '',
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(resp.status_code, 204)
        entry.refresh_from_db()
        self.assertEqual(entry.status, FinanceEntryStatus.PARCIAL)
        self.assertEqual(entry.total_liquidado, Decimal('80.00'))
        self.assertEqual(entry.saldo, Decimal('120.00'))

        second_payment = (today + timedelta(days=1)).isoformat()
        resp = self.client.post(url, {
            'data_liquidacao': second_payment,
            'valor_liquidado': '120.00',
            'observacao': '',
        }, HTTP_HX_REQUEST='true')
        self.assertEqual(resp.status_code, 204)
        entry.refresh_from_db()
        self.assertEqual(entry.status, FinanceEntryStatus.PAGO)
        self.assertEqual(entry.total_liquidado, Decimal('200.00'))
        self.assertEqual(entry.payments.count(), 2)
