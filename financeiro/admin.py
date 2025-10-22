from django.contrib import admin

from financeiro.models import Person, FinanceEntry


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ("name", "person_type", "document", "email", "is_active")
    list_filter = ("person_type", "is_active")
    search_fields = ("name", "document", "email")
    ordering = ("name",)


@admin.register(FinanceEntry)
class FinanceEntryAdmin(admin.ModelAdmin):
    list_display = (
        'description',
        'entry_type',
        'person',
        'data_vencimento',
        'valor_previsto',
        'total_liquidado_display',
        'saldo_display',
        'status',
        'data_liquidacao',
    )
    list_filter = ("entry_type", "status", "data_vencimento")
    search_fields = ("description", "document", "person__name")
    autocomplete_fields = ('person', 'modelo_lancamento')
    date_hierarchy = "data_vencimento"

    @admin.display(description='Pago')
    def total_liquidado_display(self, obj):
        return f"R$ {obj.total_liquidado:.2f}"

    @admin.display(description='Saldo')
    def saldo_display(self, obj):
        return f"R$ {obj.saldo:.2f}"
