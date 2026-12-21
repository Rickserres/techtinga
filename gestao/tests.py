from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Projeto, Tarefa


class GestaoAPITests(APITestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username="teste_api",
            password="senha-de-teste-123",
        )
        self.inicio = timezone.localdate()
        self.projeto = Projeto.objects.create(
            nome="Projeto de teste",
            codigo="PRJ-BASE-TESTE",
            tipo_projeto="WEB",
            cliente="Cliente teste",
            gerente="Ricardo",
            ativo=True,
            inicio=self.inicio,
            previsao_termino=self.inicio + timedelta(days=30),
            orcamento=Decimal("1000.00"),
        )

    def test_edicao_autenticada_de_projeto_e_tarefa(self):
        url_projeto = reverse("projeto-detalhe", args=[self.projeto.pk])

        resposta = self.client.patch(
            url_projeto, {"gerente": "Nova gerente"}, format="json"
        )
        self.assertIn(resposta.status_code, (401, 403))

        self.client.force_authenticate(user=self.usuario)

        resposta = self.client.patch(
            url_projeto, {"gerente": "Nova gerente"}, format="json"
        )
        self.assertEqual(resposta.status_code, 200, resposta.data)

        self.projeto.refresh_from_db()
        self.assertEqual(self.projeto.gerente, "Nova gerente")

        tarefa = Tarefa.objects.create(
            projeto=self.projeto,
            titulo="Tarefa para testar edição",
            descricao="",
            linguagem="PYTHON",
            estimativa_horas=4,
            horas_registradas=0,
            prioridade=2,
            status="PENDING",
            responsavel="Ricardo",
            criacao=timezone.now(),
        )

        resposta = self.client.patch(
            reverse("tarefa-detalhe", args=[tarefa.pk]),
            {"status": "DOING"},
            format="json",
        )
        self.assertEqual(resposta.status_code, 200, resposta.data)

        tarefa.refresh_from_db()
        self.assertEqual(tarefa.status, "DOING")

    def test_criacao_edicao_filtros_e_permissoes(self):
        dados_projeto = {
            "nome": "Outro projeto",
            "codigo": "PRJ-NOVO-TESTE",
            "tipo_projeto": "WEB",
            "cliente": "Cliente teste",
            "gerente": "Ricardo",
            "inicio": self.inicio.isoformat(),
            "previsao_termino": (
                self.inicio + timedelta(days=20)
            ).isoformat(),
            "orcamento": "500.00",
        }

        resposta = self.client.get(reverse("projetos-lista"))
        self.assertEqual(resposta.status_code, 200)

        resposta = self.client.post(
            reverse("projetos-lista"), dados_projeto, format="json"
        )
        self.assertIn(resposta.status_code, (401, 403))

        self.client.force_authenticate(user=self.usuario)

        resposta = self.client.post(
            reverse("projetos-lista"), dados_projeto, format="json"
        )
        self.assertEqual(resposta.status_code, 201, resposta.data)
        novo_projeto_id = resposta.data["id"]

        resposta = self.client.patch(
            reverse("projeto-detalhe", args=[novo_projeto_id]),
            {"previsao_termino": (self.inicio - timedelta(days=1)).isoformat()},
            format="json",
        )
        self.assertEqual(resposta.status_code, 400)

        dados_tarefa = {
            "projeto": self.projeto.id,
            "titulo": "Criar tela de teste",
            "descricao": "",
            "linguagem": "PYTHON",
            "estimativa_horas": 5,
            "horas_registradas": 0,
            "prioridade": 3,
            "status": "PENDING",
            "responsavel": "Ricardo",
            "criacao": timezone.now().isoformat(),
        }

        resposta = self.client.post(
            reverse("tarefas-lista"), dados_tarefa, format="json"
        )
        self.assertEqual(resposta.status_code, 201, resposta.data)

        resposta = self.client.get(
            reverse("tarefas-lista"),
            {"projeto": self.projeto.id, "status": "PENDING"},
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["count"], 1)

        resposta = self.client.get(
            reverse("tarefas-lista"), {"status": "INVALIDO"}
        )
        self.assertEqual(resposta.status_code, 400)

        self.projeto.ativo = False
        self.projeto.save(update_fields=["ativo"])
        dados_tarefa["titulo"] = "Outra tarefa de teste"

        resposta = self.client.post(
            reverse("tarefas-lista"), dados_tarefa, format="json"
        )
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("projeto", resposta.data)