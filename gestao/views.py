from datetime import date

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
        params = self.request.query_params

        ativo = params.get("ativo")
        if ativo is not None:
            if ativo.lower() not in ("true", "false"):
                raise ValidationError({"ativo": "Use true ou false."})
            projetos = projetos.filter(ativo=ativo.lower() == "true")

        tipo = params.get("tipo_projeto")
        if tipo is not None:
            if tipo not in TipoProjeto.values:
                raise ValidationError({"tipo_projeto": "Tipo de projeto inválido."})
            projetos = projetos.filter(tipo_projeto=tipo)

        inicio = params.get("inicio")
        fim = params.get("fim")
        linguagem = params.get("linguagem")

        if any(valor is not None for valor in (inicio, fim, linguagem)):
            if not all(valor is not None for valor in (inicio, fim, linguagem)):
                raise ValidationError({
                    "consulta": "Informe inicio, fim e linguagem juntos."
                })

            try:
                data_inicio = date.fromisoformat(inicio)
                data_fim = date.fromisoformat(fim)
            except ValueError as erro:
                raise ValidationError({
                    "datas": "Use datas no formato AAAA-MM-DD."
                }) from erro

            try:
                encontrados = Projeto.objects.listar_projetos_linguagem(
                    data_inicio, data_fim, linguagem
                )
            except ValueError as erro:
                raise ValidationError({"consulta": str(erro)}) from erro

            projetos = projetos.filter(pk__in=encontrados)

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
        params = self.request.query_params

        projeto = params.get("projeto")
        if projeto is not None:
            try:
                projeto_id = int(projeto)
            except ValueError as erro:
                raise ValidationError({
                    "projeto": "Informe um ID numérico de projeto."
                }) from erro

            if projeto_id <= 0:
                raise ValidationError({"projeto": "O ID deve ser positivo."})

            projeto_obj = Projeto.objects.filter(pk=projeto_id).first()
            if projeto_obj is None:
                tarefas = tarefas.none()
            else:
                tarefas = tarefas.filter(
                    pk__in=Tarefa.objects.listar_tarefas_projeto(projeto_obj)
                )

        responsavel = params.get("responsavel")
        if responsavel is not None:
            try:
                encontradas = Tarefa.objects.listar_tarefas_colaborador(
                    responsavel
                )
            except ValueError as erro:
                raise ValidationError({"responsavel": str(erro)}) from erro

            tarefas = tarefas.filter(pk__in=encontradas)

        status = params.get("status")
        if status is not None:
            if status not in Status.values:
                raise ValidationError({"status": "Status inválido."})
            tarefas = tarefas.filter(status=status)

        linguagem = params.get("linguagem")
        if linguagem is not None:
            if linguagem not in LinguagemProgramacao.values:
                raise ValidationError({"linguagem": "Linguagem inválida."})
            tarefas = tarefas.filter(linguagem=linguagem)

        return tarefas


class TarefaDetailView(generics.RetrieveUpdateAPIView):
    queryset = Tarefa.objects.all()
    serializer_class = TarefaSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]