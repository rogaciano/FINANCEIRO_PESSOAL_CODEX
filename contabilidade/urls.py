from django.urls import path
from . import views

app_name = 'contabilidade'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    # Plano de contas
    path('contas/', views.account_list, name='account_list'),
    path('contas/nova/', views.account_create, name='account_create'),
    path('contas/<int:pk>/editar/', views.account_update, name='account_update'),
    # Lançamentos
    path('lancamentos/', views.journal_list, name='journal_list'),
    path('lancamentos/novo/', views.journal_create, name='journal_create'),
    path('lancamentos/<int:pk>/editar/', views.journal_update, name='journal_update'),
    path('lancamentos/<int:pk>/excluir/', views.journal_delete, name='journal_delete'),
    # Relatórios
    path('balancete/', views.balancete, name='balancete'),
    path('dre/', views.dre, name='dre'),
    # Modelos de lançamento
    path('modelos/', views.template_list, name='template_list'),
    path('modelos/novo/', views.template_create, name='template_create'),
    path('modelos/<int:pk>/editar/', views.template_update, name='template_update'),
    path('modelos/<int:pk>/excluir/', views.template_delete, name='template_delete'),
    path('lancamento-rapido/', views.quick_journal, name='quick_journal'),
    # Centros de custo
    path('centros-custo/', views.costcenter_list, name='costcenter_list'),
    path('centros-custo/novo/', views.costcenter_create, name='costcenter_create'),
    path('centros-custo/<int:pk>/editar/', views.costcenter_update, name='costcenter_update'),
    path('centros-custo/<int:pk>/excluir/', views.costcenter_delete, name='costcenter_delete'),
    # Tags
    path('tags/', views.tag_list, name='tag_list'),
    path('tags/nova/', views.tag_create, name='tag_create'),
    path('tags/<int:pk>/editar/', views.tag_update, name='tag_update'),
    path('tags/<int:pk>/excluir/', views.tag_delete, name='tag_delete'),
]
