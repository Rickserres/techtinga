from django.shortcuts import render

from rest_framework import generics
from rest_framework.pagination import PageNumberPagination

from .models import Projeto, Tarefa
from .serializers import ProjetoSerializer, TarefaSerializer



class ProjetoListView(generics.ListAPIView):
    queryset = Projeto.objects.all().order_by("id")
    serializer_class = ProjetoSerializer

class ProjetoListView(generics.ListAPIView):
    queryset = Projeto.objects.all().order_by("id")
    serializer_class = ProjetoSerializer


class TarefaPagination(PageNumberPagination):
    page_size = 20


class TarefaListView(generics.ListAPIView):
    queryset = Tarefa.objects.all().order_by("id")
    serializer_class = TarefaSerializer
    pagination_class = TarefaPagination

class ProjetoDetailView(generics.RetrieveAPIView):
    queryset = Projeto.objects.all()
    serializer_class = ProjetoSerializer


class TarefaDetailView(generics.RetrieveAPIView):
    queryset = Tarefa.objects.all()
    serializer_class = TarefaSerializer