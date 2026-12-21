# API do TechTinga

O TechTinga gerencia projetos de tecnologia e suas tarefas. Foi desenvolvido
com Django, Django REST Framework e SQLite.

## Executar localmente

Na pasta do projeto, instale as dependências e prepare o banco:

```powershell
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

A API estará em `http://127.0.0.1:8000/api/`. Para criar um usuário
administrador, execute `python manage.py createsuperuser`.

## Rotas

| Método | Rota | Operação |
| --- | --- | --- |
| GET, POST | `/api/projetos/` | Listar ou criar projetos |
| GET, PUT, PATCH | `/api/projetos/<id>/` | Consultar ou editar um projeto |
| GET, POST | `/api/tarefas/` | Listar ou criar tarefas |
| GET, PUT, PATCH | `/api/tarefas/<id>/` | Consultar ou editar uma tarefa |

As consultas são públicas. Para criar ou editar, faça login em
`/api-auth/login/`. A API não oferece exclusão de registros nesta versão.

## Filtros

Na listagem de projetos:

- `?ativo=true` ou `?ativo=false`
- `?tipo_projeto=WEB`

Na listagem de tarefas:

- `?projeto=1`
- `?status=DOING`
- `?linguagem=PYTHON`

Os filtros podem ser combinados, por exemplo:
`/api/tarefas/?projeto=1&status=DOING`.

A listagem de tarefas mostra 20 registros por página. Use `?page=2` para
acessar a página seguinte.

## Regras de validação

A previsão e o fim de um projeto não podem ser anteriores ao seu início.
A criação de uma tarefa não pode anteceder o início do projeto, e sua
conclusão não pode anteceder sua criação. Não é possível criar tarefas
em projetos encerrados.

## Importação CSV

O comando `python manage.py importar_csv caminho/do/arquivo.csv` valida
os registros e grava os projetos e tarefas aceitos. Ele informa as linhas
rejeitadas e pode ser executado novamente sem duplicar os registros já
importados. No conjunto usado durante o desenvolvimento, foram gravados
27 projetos e 1.053 tarefas.

## Testes

Execute `python manage.py test gestao`. Os testes usam um banco temporário
e não alteram os registros do banco local.