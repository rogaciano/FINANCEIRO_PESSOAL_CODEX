from django.core.management.base import BaseCommand

from contabilidade.models import Account, AccountType


PLANO_BASICO = [
    ('1', 'Ativo', AccountType.ATIVO, None),
    ('1.1', 'Circulante', AccountType.ATIVO, '1'),
    ('1.1.1', 'Caixa', AccountType.ATIVO, '1.1'),
    ('1.1.2', 'Bancos', AccountType.ATIVO, '1.1'),
    ('2', 'Passivo', AccountType.PASSIVO, None),
    ('2.1', 'Circulante', AccountType.PASSIVO, '2'),
    ('2.1.1', 'Cartão de Crédito', AccountType.PASSIVO, '2.1'),
    ('3', 'Patrimônio Líquido', AccountType.PATRIMONIO_LIQUIDO, None),
    ('3.1', 'Capital', AccountType.PATRIMONIO_LIQUIDO, '3'),
    ('4', 'Receitas', AccountType.RECEITA, None),
    ('4.1', 'Receitas Operacionais', AccountType.RECEITA, '4'),
    ('4.1.1', 'Salários', AccountType.RECEITA, '4.1'),
    ('4.1.2', 'Rendimentos de Investimentos', AccountType.RECEITA, '4.1'),
    ('5', 'Despesas', AccountType.DESPESA, None),
    ('5.1', 'Despesas Operacionais', AccountType.DESPESA, '5'),
    ('5.1.1', 'Alimentação', AccountType.DESPESA, '5.1'),
    ('5.1.2', 'Aluguel', AccountType.DESPESA, '5.1'),
    ('5.1.3', 'Transporte', AccountType.DESPESA, '5.1'),
]


class Command(BaseCommand):
    help = 'Popula o plano de contas básico (idempotente).'

    def handle(self, *args, **options):
        # Primeiro cria sem pais
        by_code = {}
        for code, name, acc_type, parent_code in PLANO_BASICO:
            # cria ou atualiza sem pai
            obj, created = Account.objects.update_or_create(
                code=code,
                defaults={'name': name, 'type': acc_type, 'parent': None, 'is_active': True},
            )
            by_code[code] = obj
            self.stdout.write(self.style.SUCCESS(f"{'Criado' if created else 'Atualizado'}: {code} {name}"))

        # Depois ajusta os pais
        for code, name, acc_type, parent_code in PLANO_BASICO:
            if parent_code:
                acc = by_code[code]
                parent = by_code[parent_code]
                if acc.parent_id != parent.id:
                    acc.parent = parent
                    acc.save(update_fields=['parent'])
                    self.stdout.write(self.style.SUCCESS(f"Vinculado pai: {code} -> {parent_code}"))

