from django.contrib import admin
from .models import Account, JournalEntry, JournalLine, CostCenter, Tag, JournalTemplate


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'type', 'parent', 'is_active')
    list_filter = ('type', 'is_active')
    search_fields = ('code', 'name')
    ordering = ('code',)


class JournalLineInline(admin.TabularInline):
    model = JournalLine
    extra = 2
    fields = ('account', 'description', 'debit', 'credit')


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ('id', 'date', 'competencia', 'memo', 'cost_center', 'tag_list', 'total_debit', 'total_credit')
    date_hierarchy = 'date'
    inlines = [JournalLineInline]
    filter_horizontal = ('tags',)

    def tag_list(self, obj):  # pragma: no cover
        return ', '.join(obj.tags.values_list('name', flat=True)) or '-'

    tag_list.short_description = 'Tags'


@admin.register(CostCenter)
class CostCenterAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('code', 'name')
    ordering = ('code',)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(JournalTemplate)
class JournalTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'debit_account', 'credit_account', 'cost_center', 'tag_list')
    search_fields = ('name', 'memo_default', 'debit_account__name', 'credit_account__name', 'cost_center__name')
    list_select_related = ('debit_account', 'credit_account', 'cost_center')
    filter_horizontal = ('tags',)

    def tag_list(self, obj):  # pragma: no cover
        return ', '.join(obj.tags.values_list('name', flat=True)) or '-'

    tag_list.short_description = 'Tags'
