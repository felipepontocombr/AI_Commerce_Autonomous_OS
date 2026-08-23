# Continuidade — AI Commerce Autonomous OS SPRINT 220

Continue o projeto a partir da **ETAPA 6.10 — Performance Ingestion + Creative Attribution**.

## Estado validado

- Backend: Python 3.12, FastAPI e Uvicorn.
- Banco: PostgreSQL 16 com SQLAlchemy.
- Infraestrutura: Docker Compose.
- ETAPA 6.9 concluída: Creative Memory + Performance Feedback Loop.
- ETAPA 6.9.1 concluída: Database Baseline & Safe Migrations.
- Revisão Alembic atual: `0002_creative_memory`.

## Banco preservado

Tabelas originais adotadas como baseline:

- `ai_decision_history`
- `publication_execution_history`
- `publication_queue`

Tabela aditiva da ETAPA 6.9:

- `creative_performance_history`

A aplicação preserva a função `create_tables()` por compatibilidade, mas ela
agora delega para `run_database_migrations()`.

## Regras obrigatórias

- Não remover tabelas, colunas, índices, módulos ou funcionalidades.
- Não executar migrations destrutivas.
- Criar backup antes de qualquer mudança estrutural.
- Manter as migrations futuras encadeadas após `0002_creative_memory`.
- Tratar schema parcial ou incompatível como erro de segurança.
- Atualizar arquivos inteiros quando solicitado.
- Analisar impactos nos demais módulos antes de alterar.

## Próxima arquitetura

```text
Marketplaces / Simuladores
        ↓
Performance Collectors
        ↓
Performance Normalizer
        ↓
Creative Attribution Engine
        ↓
Creative Memory
        ↓
Creative Learning
        ↓
Adaptive Strategy Engine
```

A ETAPA 6.10 deve acrescentar identificador de publicação, origem da métrica,
janela de coleta, deduplicação, status de sincronização, reprocessamento seguro
e collector simulado antes das integrações externas reais.
