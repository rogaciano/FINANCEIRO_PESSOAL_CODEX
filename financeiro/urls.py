from django.urls import path

from financeiro import views

app_name = 'financeiro'

urlpatterns = [
    path('pessoas/', views.person_list, name='person_list'),
    path('pessoas/nova/', views.person_create, name='person_create'),
    path('pessoas/<int:pk>/editar/', views.person_update, name='person_update'),
    path('pessoas/<int:pk>/excluir/', views.person_delete, name='person_delete'),

    path('titulos/', views.entry_list, name='entry_list'),
    path('titulos/novo/', views.entry_create, name='entry_create'),
    path('titulos/<int:pk>/editar/', views.entry_update, name='entry_update'),
    path('titulos/<int:pk>/excluir/', views.entry_delete, name='entry_delete'),
    path('titulos/<int:pk>/liquidar/', views.entry_liquidate, name='entry_liquidate'),
]
