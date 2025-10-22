from datetime import date

from django.test import TestCase
from django.urls import reverse

from contabilidade.models import (
    Account,
    AccountType,
    CostCenter,
    Tag,
    JournalEntry,
    JournalLine,
    JournalTemplate,
)


class ViewTests(TestCase):
    def setUp(self):
        self.caixa = Account.objects.create(code='1.1.1', name='Caixa', type=AccountType.ATIVO)
        self.receita = Account.objects.create(code='4.1.1', name='Salários', type=AccountType.RECEITA)
        self.despesa = Account.objects.create(code='5.1.1', name='Aluguel', type=AccountType.DESPESA)
        self.cost_center = CostCenter.objects.create(code='ADM', name='Administrativo')
        self.tag = Tag.objects.create(name='Recorrente')

    def test_create_edit_delete_journal_entry(self):
        # Create
        resp = self.client.post(reverse('contabilidade:journal_create'), data={
            'date': '2024-01-01', 'competencia': '01/2024', 'memo': 'Venda',
            'cost_center': self.cost_center.id,
            'tags': [str(self.tag.id)],
            'form-TOTAL_FORMS': 2, 'form-INITIAL_FORMS': 0, 'form-MIN_NUM_FORMS': 0, 'form-MAX_NUM_FORMS': 1000,
            'form-0-account': self.caixa.id, 'form-0-description': '', 'form-0-debit': '100', 'form-0-credit': '0',
            'form-1-account': self.receita.id, 'form-1-description': '', 'form-1-debit': '0', 'form-1-credit': '100',
        })
        self.assertEqual(resp.status_code, 302)
        entry = JournalEntry.objects.get()
        self.assertEqual(entry.competencia, '01/2024')
        self.assertEqual(entry.cost_center, self.cost_center)
        self.assertTrue(entry.tags.filter(id=self.tag.id).exists())

        # Edit: change amount
        url_edit = reverse('contabilidade:journal_update', args=[entry.id])
        post = {
            'date': entry.date.isoformat(),
            'competencia': '02/2024',
            'memo': 'Venda editada',
            'cost_center': self.cost_center.id,
            'tags': [str(self.tag.id)],
            'form-TOTAL_FORMS': 2, 'form-INITIAL_FORMS': 2, 'form-MIN_NUM_FORMS': 0, 'form-MAX_NUM_FORMS': 1000,
        }
        for i, ln in enumerate(entry.lines.order_by('id')):
            if i == 0:
                post[f'form-{i}-id'] = ln.id
                post[f'form-{i}-account'] = ln.account_id
                post[f'form-{i}-description'] = ''
                post[f'form-{i}-debit'] = '110'
                post[f'form-{i}-credit'] = '0'
            else:
                post[f'form-{i}-id'] = ln.id
                post[f'form-{i}-account'] = ln.account_id
                post[f'form-{i}-description'] = ''
                post[f'form-{i}-debit'] = '0'
                post[f'form-{i}-credit'] = '110'
        resp = self.client.post(url_edit, data=post)
        self.assertEqual(resp.status_code, 302)
        entry.refresh_from_db()
        self.assertEqual(float(entry.total_debit), 110.0)

        # Delete
        url_del = reverse('contabilidade:journal_delete', args=[entry.id])
        resp = self.client.post(url_del)
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(JournalEntry.objects.count(), 0)

    def test_balancete_filter_by_account(self):
        # one simple entry
        e = JournalEntry.objects.create(date=date(2024, 1, 1), competencia='01/2024')
        JournalLine.objects.create(entry=e, account=self.caixa, debit=50)
        JournalLine.objects.create(entry=e, account=self.receita, credit=50)
        resp = self.client.get(reverse('contabilidade:balancete'), {'conta': self.caixa.id})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Caixa')
        # Tabela deve conter apenas a conta Caixa no contexto
        linhas = resp.context['linhas']
        codes = [row['account__code'] for row in linhas]
        self.assertEqual(codes, ['1.1.1'])

    def test_template_crud_flow(self):
        create_url = reverse('contabilidade:template_create')
        data = {
            'name': 'Pagamento Aluguel',
            'memo_default': 'Pagamento referente ao aluguel',
            'debit_account': self.despesa.id,
            'credit_account': self.caixa.id,
            'cost_center': self.cost_center.id,
            'tags': [str(self.tag.id)],
        }
        resp = self.client.post(create_url, data)
        self.assertEqual(resp.status_code, 302)
        template = JournalTemplate.objects.get(name='Pagamento Aluguel')

        list_resp = self.client.get(reverse('contabilidade:template_list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Pagamento Aluguel')

        update_data = data | {'name': 'Pagamento Aluguel Residencial'}
        resp = self.client.post(reverse('contabilidade:template_update', args=[template.id]), update_data)
        self.assertEqual(resp.status_code, 302)
        template.refresh_from_db()
        self.assertEqual(template.name, 'Pagamento Aluguel Residencial')
        self.assertEqual(template.cost_center, self.cost_center)
        self.assertTrue(template.tags.filter(id=self.tag.id).exists())

        resp = self.client.post(reverse('contabilidade:template_delete', args=[template.id]))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(JournalTemplate.objects.count(), 0)

    def test_quick_journal_creates_entry(self):
        template = JournalTemplate.objects.create(
            name='Pagamento Aluguel',
            memo_default='Pagamento aluguel',
            debit_account=self.despesa,
            credit_account=self.caixa,
            cost_center=self.cost_center,
        )
        template.tags.add(self.tag)
        resp = self.client.get(reverse('contabilidade:quick_journal'), {'modelo': template.id})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Pagamento aluguel')

        post_data = {
            'template': template.id,
            'date': '2024-02-01',
            'competencia': '02/2024',
            'amount': '250.00',
            'memo': 'Pagamento aluguel fevereiro',
            'cost_center': self.cost_center.id,
            'tags': [str(self.tag.id)],
        }
        resp = self.client.post(reverse('contabilidade:quick_journal'), post_data)
        self.assertEqual(resp.status_code, 302)
        entry = JournalEntry.objects.get()
        self.assertEqual(str(entry.date), '2024-02-01')
        self.assertEqual(entry.memo, 'Pagamento aluguel fevereiro')
        self.assertEqual(entry.competencia, '02/2024')
        self.assertEqual(entry.cost_center, self.cost_center)
        self.assertTrue(entry.tags.filter(id=self.tag.id).exists())
        lines = list(entry.lines.order_by('id'))
        self.assertEqual(len(lines), 2)
        debit_line, credit_line = lines
        self.assertEqual(debit_line.account, self.despesa)
        self.assertEqual(float(debit_line.debit), 250.0)
        self.assertEqual(credit_line.account, self.caixa)
        self.assertEqual(float(credit_line.credit), 250.0)
