from django.urls import path

from .views import (
    EstudanteCreateView,
    EstudanteInativarView,
    EstudanteListView,
    EstudanteUpdateView,
)

app_name = 'aee'

urlpatterns = [
    path('estudantes/', EstudanteListView.as_view(), name='estudante_list'),
    path('estudantes/novo/', EstudanteCreateView.as_view(), name='estudante_create'),
    path('estudantes/<int:pk>/editar/', EstudanteUpdateView.as_view(), name='estudante_update'),
    path('estudantes/<int:pk>/inativar/', EstudanteInativarView.as_view(), name='estudante_inativar'),
]
