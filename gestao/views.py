from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from .enumerations import LinguagemProgramacao, Status, TipoProjeto
from .models import Projeto, Tarefa
from .serializers import ProjetoSerializer, TarefaSerializer


class TarefaPagination(PageNumberPagination):
    page_size = 20


class ProjetoListView(generics.ListCreateAPIView):
    queryset = Projeto.objects.all().order_by("id")
    serializer_class = ProjetoSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        projetos = super().get_queryset()

        ativo = self.request.query_params.get("ativo")
        if ativo is not None:
            if ativo.lower() not in ("true", "false"):
                raise ValidationError({"ativo": "Use true ou false."})
            projetos = projetos.filter(ativo=ativo.lower() == "true")

        tipo = self.request.query_params.get("tipo_projeto")
        if tipo is not None:
            if tipo not in TipoProjeto.values:
                raise ValidationError({"tipo_projeto": "Tipo de projeto inválido."})
            projetos = projetos.filter(tipo_projeto=tipo)

        return projetos


class ProjetoDetailView(generics.RetrieveUpdateAPIView):
    queryset = Projeto.objects.all()
    serializer_class = ProjetoSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class TarefaListView(generics.ListCreateAPIView):
    queryset = Tarefa.objects.all().order_by("id")
    serializer_class = TarefaSerializer
    pagination_class = TarefaPagination
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        tarefas = super().get_queryset()

        projeto = self.request.query_params.get("projeto")
        if projeto is not None:
            try:
                projeto_id = int(projeto)
            except ValueError as erro:
                raise ValidationError(
                    {"projeto": "Informe um ID numérico de projeto."}
                ) from erro

            if projeto_id <= 0:
                raise ValidationError({"projeto": "O ID deve ser positivo."})
            tarefas = tarefas.filter(projeto_id=projeto_id)

        status = self.request.query_params.get("status")
        if status is not None:
            if status not in Status.values:
                raise ValidationError({"status": "Status inválido."})
            tarefas = tarefas.filter(status=status)

        linguagem = self.request.query_params.get("linguagem")
        if linguagem is not None:
            if linguagem not in LinguagemProgramacao.values:
                raise ValidationError({"linguagem": "Linguagem inválida."})
            tarefas = tarefas.filter(linguagem=linguagem)

        return tarefas


class TarefaDetailView(generics.RetrieveUpdateAPIView):
    queryset = Tarefa.objects.all()
    serializer_class = TarefaSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]