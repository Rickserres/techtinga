from django.db import transaction
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError
from gestao.models import Projeto, Tarefa
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
from gestao.enumerations import TipoProjeto, LinguagemProgramacao, Status
import csv
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Importa projetos e tarefas de um arquivo CSV."

    def add_arguments(self, parser):
        parser.add_argument("arquivo", help="Caminho do arquivo CSV.")

    def handle(self, *args, **options):
        try:
            #Lê e organiza os campos do CSV
            with open(options["arquivo"], encoding="utf-8-sig", newline="") as arquivo_csv:
                leitor = csv.DictReader(arquivo_csv)
                campos_projeto = (
                    "projeto_codigo", "projeto_nome", "projeto_tipo_projeto",
                    "projeto_cliente", "projeto_gerente", "projeto_inicio",
                    "projeto_previsao_termino", "projeto_orcamento",
                )

                campos_tarefa = (
                    "tarefa_titulo", "tarefa_linguagem", "tarefa_estimativa_horas",
                    "tarefa_horas_registradas", "tarefa_prioridade", "tarefa_status",
                    "tarefa_responsavel", "tarefa_criacao",
                )

                campos_obrigatorios = campos_projeto + campos_tarefa

                    #Conta as colunas faltantes
                colunas_faltantes = set(campos_obrigatorios) - set(leitor.fieldnames or [])
                if colunas_faltantes:
                    raise CommandError(f"Colunas ausentes: {sorted(colunas_faltantes)}")

                total = 0
                incompletas = 0
                invalidas_enum = 0

                valores_invalidos = {
                    "tipo de projeto": set(),
                    "linguagem": set(),
                    "status": set(),
                }

                datas_invalidas = 0
                numeros_invalidos = 0
                datas_fora_de_ordem = 0
                linhas_candidatas = []
                projetos_sem_tarefa = {}

                for linha in leitor:
                    total += 1
                    if (
                        all((linha.get(campo) or "").strip() for campo in campos_projeto)
                        and all(not (linha.get(campo) or "").strip() for campo in campos_tarefa)
                    ):
                        projetos_sem_tarefa[linha["projeto_codigo"]] = linha
                        continue 

                    if any(
                        not (linha.get(campo) or "").strip()
                        for campo in campos_obrigatorios
                    ):
                        incompletas += 1
                        continue
                    tem_enum_invalida = False
                    
                    if linha["projeto_tipo_projeto"] not in TipoProjeto.values:
                        valores_invalidos["tipo de projeto"].add(linha["projeto_tipo_projeto"])
                        tem_enum_invalida = True

                    if linha["tarefa_linguagem"] not in LinguagemProgramacao.values:
                        valores_invalidos["linguagem"].add(linha["tarefa_linguagem"])
                        tem_enum_invalida = True

                    if linha["tarefa_status"] not in Status.values:
                        valores_invalidos["status"].add(linha["tarefa_status"])
                        tem_enum_invalida = True

                    if tem_enum_invalida:
                        invalidas_enum += 1
                        continue

                    try:
                        inicio_projeto = date.fromisoformat(linha["projeto_inicio"])
                        previsao_termino = date.fromisoformat(linha["projeto_previsao_termino"])

                        fim_projeto = (
                            date.fromisoformat(linha["projeto_fim"])
                            if linha["projeto_fim"] else None
                        )

                        criacao_tarefa = datetime.fromisoformat(linha["tarefa_criacao"])
                        conclusao_tarefa = (
                            datetime.fromisoformat(linha["tarefa_conclusao"])
                            if linha["tarefa_conclusao"] else None
                        )
                    except ValueError:
                        datas_invalidas += 1
                        continue

                    try:
                        orcamento = Decimal(linha["projeto_orcamento"])
                        estimativa_horas = int(linha["tarefa_estimativa_horas"])
                        horas_registradas = int(linha["tarefa_horas_registradas"])
                        prioridade = int(linha["tarefa_prioridade"])
                    except (InvalidOperation, ValueError):
                        numeros_invalidos += 1
                        continue

                    if (
                        not orcamento.is_finite()
                        or estimativa_horas < 0
                        or horas_registradas < 0
                        or not 1 <= prioridade <= 5
                    ):
                        numeros_invalidos += 1
                        continue

                    ordem_invalida = (
                        previsao_termino < inicio_projeto
                        or (fim_projeto is not None and fim_projeto < inicio_projeto)
                        or criacao_tarefa.date() < inicio_projeto
                        or (
                            conclusao_tarefa is not None
                            and conclusao_tarefa < criacao_tarefa
                        )
                    )

                    if ordem_invalida:
                        datas_fora_de_ordem += 1
                        continue

                    linhas_candidatas.append({
                        "linha": linha,
                        "inicio_projeto": inicio_projeto,
                        "previsao_termino": previsao_termino,
                        "fim_projeto": fim_projeto,
                        "criacao_tarefa": criacao_tarefa,
                        "conclusao_tarefa": conclusao_tarefa,
                        "orcamento": orcamento,
                        "estimativa_horas": estimativa_horas,
                        "horas_registradas": horas_registradas,
                        "prioridade": prioridade,
                    })
                                        
        except FileNotFoundError as erro:
            raise CommandError(f"Arquivo não encontrado: {options['arquivo']}") from erro

        projetos_por_codigo = {}

        for dados in linhas_candidatas:
            codigo = dados["linha"]["projeto_codigo"]

            if codigo not in projetos_por_codigo:
                projetos_por_codigo[codigo] = dados

        for codigo, linha in projetos_sem_tarefa.items():
            projetos_por_codigo[codigo] = {"linha": linha}

        projetos_preparados = {}
        projetos_invalidos = {}

        for codigo, dados in projetos_por_codigo.items():
            linha = dados["linha"]

            try:
                ativo_texto = linha["projeto_ativo"].strip().lower()
                if ativo_texto not in ("true", "false"):
                    raise ValueError("Valor inválido para projeto_ativo")

                projeto = Projeto(
                    codigo=codigo,
                    nome=linha["projeto_nome"].strip(),
                    tipo_projeto=linha["projeto_tipo_projeto"].strip(),
                    cliente=linha["projeto_cliente"].strip(),
                    gerente=linha["projeto_gerente"].strip(),
                    ativo=ativo_texto == "true",
                    inicio=date.fromisoformat(linha["projeto_inicio"]),
                    previsao_termino=date.fromisoformat(
                        linha["projeto_previsao_termino"]
                    ),
                    fim=(
                        date.fromisoformat(linha["projeto_fim"])
                        if linha["projeto_fim"] else None
                    ),
                    orcamento=Decimal(linha["projeto_orcamento"]),
                )
                projeto.full_clean(validate_unique=False)

            except (ValueError, InvalidOperation, ValidationError) as erro:
                projetos_invalidos[codigo] = str(erro)
                continue

            projetos_preparados[codigo] = projeto

        tarefas_preparadas = []
        tarefas_invalidas = 0

        for dados in linhas_candidatas:
            linha = dados["linha"]
            codigo = linha["projeto_codigo"]

            if codigo not in projetos_preparados:
                continue

            criacao = dados["criacao_tarefa"]
            conclusao = dados["conclusao_tarefa"]

            if settings.USE_TZ:
                if timezone.is_naive(criacao):
                    criacao = timezone.make_aware(criacao)
                if conclusao is not None and timezone.is_naive(conclusao):
                    conclusao = timezone.make_aware(conclusao)

            tarefa = Tarefa(
                titulo=linha["tarefa_titulo"].strip(),
                descricao=linha["tarefa_descricao"],
                linguagem=linha["tarefa_linguagem"],
                estimativa_horas=dados["estimativa_horas"],
                horas_registradas=dados["horas_registradas"],
                prioridade=dados["prioridade"],
                status=linha["tarefa_status"],
                responsavel=linha["tarefa_responsavel"].strip(),
                criacao=criacao,
                conclusao=conclusao,
            )

            try:
                tarefa.full_clean(exclude=["projeto"])
            except ValidationError:
                tarefas_invalidas += 1
                continue

            tarefas_preparadas.append((codigo, tarefa))

        self.stdout.write(f"Linhas lidas: {total}")
        self.stdout.write(f"Linhas com campos vazios: {incompletas}")
        self.stdout.write(f"Linhas com enumeração inválida: {invalidas_enum}")
        self.stdout.write(f"Linhas com data inválida: {datas_invalidas}")
        self.stdout.write(f"Linhas com números inválidos: {numeros_invalidos}")
        self.stdout.write(f"Linhas com datas fora de ordem: {datas_fora_de_ordem}")
        self.stdout.write(f"Linhas candidatas: {len(linhas_candidatas)}")
        self.stdout.write(f"Projetos distintos: {len(projetos_por_codigo)}")
        self.stdout.write(f"Projetos sem tarefa: {len(projetos_sem_tarefa)}")
        self.stdout.write(f"Projetos preparados: {len(projetos_preparados)}")
        self.stdout.write(f"Tarefas preparadas: {len(tarefas_preparadas)}")
        self.stdout.write(f"Tarefas rejeitadas pelo modelo: {tarefas_invalidas}")
        
        for codigo, erro in projetos_invalidos.items():
            self.stdout.write(f"Projeto inválido {codigo}: {erro}")

        for campo, valores in valores_invalidos.items():
            self.stdout.write(f"{campo}: {sorted(valores)}")

        if projetos_invalidos or tarefas_invalidas:
            raise CommandError("Há registros rejeitados pelo modelo; nada foi gravado.")

        estados_originais = {
            codigo: (projeto.ativo, projeto.fim)
            for codigo, projeto in projetos_preparados.items()
        }

        projetos_criados = 0
        tarefas_criadas = 0
        tarefas_existentes = 0

        with transaction.atomic():
            projetos_no_banco = {}

            for codigo, preparado in projetos_preparados.items():
                projeto = Projeto.objects.filter(codigo=codigo).first()

                if projeto is None:
                    projeto = preparado
                    projeto.ativo = True
                    projeto.fim = None
                    projeto.full_clean()
                    projeto.save()
                    projetos_criados += 1
                else:
                    atributos = (
                        "nome", "tipo_projeto", "cliente", "gerente",
                        "inicio", "previsao_termino", "orcamento",
                        "ativo", "fim",
                    )
                    if any(
                        getattr(projeto, atributo) != getattr(preparado, atributo)
                        for atributo in atributos
                    ):
                        raise CommandError(
                            f"O projeto {codigo} já existe com dados diferentes."
                        )

                    if not projeto.ativo or projeto.fim is not None:
                        projeto.ativo = True
                        projeto.fim = None
                        projeto.save(update_fields=["ativo", "fim"])

                projetos_no_banco[codigo] = projeto

            for codigo, tarefa in tarefas_preparadas:
                projeto = projetos_no_banco[codigo]

                existente = Tarefa.objects.filter(
                    projeto=projeto,
                    titulo=tarefa.titulo,
                    criacao=tarefa.criacao,
                ).first()

                if existente is not None:
                    atributos = (
                        "descricao", "linguagem", "estimativa_horas",
                        "horas_registradas", "prioridade", "status",
                        "responsavel", "conclusao",
                    )
                    if any(
                        getattr(existente, atributo) != getattr(tarefa, atributo)
                        for atributo in atributos
                    ):
                        raise CommandError(
                            f"A tarefa {tarefa.titulo!r} já existe com dados diferentes."
                        )

                    tarefas_existentes += 1
                    continue

                tarefa.projeto = projeto
                try:
                    tarefa.full_clean()
                except ValidationError as erro:
                    raise CommandError(
                        f"Tarefa inválida no projeto {codigo}: {erro}"
                    ) from erro

                tarefa.save()
                tarefas_criadas += 1

            for codigo, (ativo_original, fim_original) in estados_originais.items():
                projeto = projetos_no_banco[codigo]
                projeto.ativo = ativo_original
                projeto.fim = fim_original
                projeto.save(update_fields=["ativo", "fim"])

        self.stdout.write(self.style.SUCCESS(
            f"Gravados: {projetos_criados} projetos e "
            f"{tarefas_criadas} tarefas. "
            f"Tarefas já existentes: {tarefas_existentes}."
        ))