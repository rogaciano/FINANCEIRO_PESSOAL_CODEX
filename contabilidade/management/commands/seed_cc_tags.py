from django.core.management.base import BaseCommand

from contabilidade.models import CostCenter, Tag


DEFAULT_COST_CENTERS = [
    ("ADM", "Administrativo"),
    ("MOR", "Moradia"),
    ("ALI", "Alimentação"),
    ("TRA", "Transporte"),
    ("SAU", "Saúde"),
    ("EDU", "Educação"),
    ("LZR", "Lazer"),
    ("IMP", "Impostos"),
    ("FAT", "Faturas"),
    ("OUT", "Outros"),
]

DEFAULT_TAGS = [
    "Aluguel",
    "Condomínio",
    "Energia",
    "Água",
    "Internet",
    "Mercado",
    "Restaurante",
    "Transporte",
    "Saúde",
    "Educação",
    "Salário",
    "Investimentos",
]


class Command(BaseCommand):
    help = "Popula Centros de Custo e Tags padrão (idempotente)."

    def handle(self, *args, **options):
        for code, name in DEFAULT_COST_CENTERS:
            obj, created = CostCenter.objects.update_or_create(
                code=code, defaults={"name": name, "is_active": True}
            )
            self.stdout.write(self.style.SUCCESS(f"{'Criado' if created else 'Atualizado'} CC: {code} - {name}"))

        for name in DEFAULT_TAGS:
            obj, created = Tag.objects.get_or_create(name=name)
            self.stdout.write(self.style.SUCCESS(f"{'Criada' if created else 'Ok'} Tag: {name}"))

