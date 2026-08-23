# CONTEXTO_SPRINT_220

## Projeto

Nome:
AI Commerce Autonomous OS

Sprint:
220

Objetivo:
Construção de uma plataforma SaaS de comércio autônomo utilizando arquitetura modular, com backend FastAPI, autenticação, identidade SaaS, integrações de marketplace e automações.

---

# Estado atual do projeto

## Arquitetura

Backend:
- FastAPI
- Python 3.12
- Uvicorn

Banco:
- PostgreSQL 16

Container principal:
- backend

Container banco:
- database

Gerenciamento:
- Docker Compose

Porta backend:
- 8000

---

# Estrutura atual

Atualmente o projeto possui somente backend.

Não existe frontend separado neste momento.

Estrutura:

backend/
 ├── app/
 │   ├── api/
 │   ├── services/
 │   ├── repositories/
 │   ├── schemas/
 │   ├── tenancy/
 │   └── workers/
 │
 ├── Dockerfile
 └── dependências Python


---

# Serviços Docker atuais

## backend

Responsável por:

- API FastAPI
- autenticação
- identidade SaaS
- serviços internos
- integrações


## database

PostgreSQL 16.

Banco:

aicommerce


---

# Última configuração Docker

Serviços ativos:

backend
database


Redis existe no compose, porém está associado aos módulos opcionais:

- vídeo worker
- filas UGC


---

# Último problema resolvido

## Problema

Durante implementação do bloqueio de tentativa de login:

Erro:

NameError:

get_auth_service is not defined


---

# Causa

Alterações automáticas no arquivo:

backend/app/api/auth.py

removeram ou quebraram a definição:

```python
def get_auth_service():