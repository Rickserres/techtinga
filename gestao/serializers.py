from rest_framework import serializers
from .models import Projeto, Tarefa


class ProjetoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Projeto
        fields = [
            "id", "nome", "codigo", "tipo_projeto",
            "cliente", "gerente", "ativo", "inicio",
            "fim", "previsao_termino", "orcamento",
        ]

    def validate(self, attrs):
        projeto_atual = self.instance

        inicio = attrs.get(
            "inicio",
            projeto_atual.inicio if projeto_atual is not None else None
        )
        previsao = attrs.get(
            "previsao_termino",
            projeto_atual.previsao_termino if projeto_atual is not None else None
        )
        fim = attrs.get(
            "fim",
            projeto_atual.fim if projeto_atual is not None else None
        )

        if inicio and previsao and previsao < inicio:
            raise serializers.ValidationError({
                "previsao_termino": "A previsão não pode ser anterior ao início."
            })

        if inicio and fim and fim < inicio:
            raise serializers.ValidationError({
                "fim": "O fim não pode ser anterior ao início."
            })

        return attrs


class TarefaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tarefa
        fields = [
            "id", "projeto", "titulo", "descricao",
            "linguagem", "estimativa_horas", "horas_registradas",
            "prioridade", "status", "responsavel",
            "criacao", "conclusao",
        ]
    def validate(self, attrs):
        tarefa_atual = self.instance

        projeto = attrs.get(
            "projeto",
            tarefa_atual.projeto if tarefa_atual is not None else None
        )
        criacao = attrs.get(
            "criacao",
            tarefa_atual.criacao if tarefa_atual is not None else None
        )
        conclusao = attrs.get(
            "conclusao",
            tarefa_atual.conclusao if tarefa_atual is not None else None
        )

        if criacao and conclusao and conclusao < criacao:
            raise serializers.ValidationError({
                "conclusao": "A conclusão não pode ser anterior à criação."
            })

        if projeto and criacao and criacao.date() < projeto.inicio:
            raise serializers.ValidationError({
                "criacao": "A tarefa não pode ser anterior ao início do projeto."
            })

        if tarefa_atual is None and projeto:
            if not projeto.ativo or projeto.fim is not None:
                raise serializers.ValidationError({
                    "projeto": "Não é possível criar tarefas em um projeto fechado."
                })

        return attrs