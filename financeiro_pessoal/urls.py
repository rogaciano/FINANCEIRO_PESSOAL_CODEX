from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('contabilidade.urls', namespace='contabilidade')),
    path('financeiro/', include('financeiro.urls', namespace='financeiro')),
]

