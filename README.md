# SUAP — Módulo AEE

Módulo para registro e acompanhamento de estudantes do Atendimento Educacional Especializado (AEE).

## Requisitos

- Python 3.11+
- Django 5.2

## Como executar o projeto

### 1. Instalar dependências

(Opcional) Crie e ative um ambiente virtual:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instale o Django 5.2:

```powershell
pip install "Django>=5.2,<5.3"
```

### 2. Aplicar as migrações do banco de dados

```powershell
python manage.py makemigrations
python manage.py migrate
```

### 3. Popular os dados iniciais

```powershell
python manage.py popular_dados
```

Esse comando cria os grupos (`equipe_aee`, `coordenacao_aee`, `docente`), os estudantes iniciais e os seguintes usuários (todos com senha `prova123`):

| Usuário | Grupo |
| --- | --- |
| `aee1` | `equipe_aee` |
| `coord1` | `coordenacao_aee` |
| `prof1` | `docente` |
| `prof2` | `docente` |

### 4. Iniciar o servidor de desenvolvimento

```powershell
python manage.py runserver
```

Acesse no navegador: `http://127.0.0.1:8000/`

