from django.urls import path
from .views import (
    ProjetoListView, ProjetoDetailView,
    TarefaListView, TarefaDetailView,
)

urlpatterns = [
    path("projetos/", ProjetoListView.as_view(), name="projetos-lista"),
    path("projetos/<int:pk>/", ProjetoDetailView.as_view(), name="projeto-detalhe"),
    path("tarefas/", TarefaListView.as_view(), name="tarefas-lista"),
    path("tarefas/<int:pk>/", TarefaDetailView.as_view(), name="tarefa-detalhe"),
]