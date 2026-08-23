# Continuidade — AI Commerce Autonomous OS SPRINT 220

Continue o projeto a partir da **ETAPA 6.10 — Performance Ingestion + Creative Attribution**.

## Estado validado

- Backend: Python 3.12, FastAPI e Uvicorn.
- Banco: PostgreSQL 16 com SQLAlchemy e Alembic.
- ETAPA 6.9: Creative Memory + Performance Feedback Loop.
- ETAPA 6.9.1: Database Baseline & Safe Migrations.
- ETAPA 6.9.2: Product Persistence + Idempotent Workflow.
- Revisão Alembic atual: `0003_product_persistence`.

## Banco gerenciado

- `ai_decision_history`
- `creative_performance_history`
- `products`
- `publication_execution_history`
- `publication_queue`
- `workflow_execution_history`
- `alembic_version`

## Comportamento atual

- Produtos são persistidos por SKU.
- Alterações incrementam `products.version`.
- O mesmo SKU pode ser reprocessado sem reiniciar o backend.
- `X-Idempotency-Key` evita duplicação em retries HTTP.
- Cada execução possui `workflow_run_id`.
- Fila, decisões e histórico de publicação carregam a versão e o run.
- Creative Memory continua influenciando hook, tipo criativo e marketplace.

## Regras obrigatórias

- Não remover tabelas, colunas, índices, módulos ou dados.
- Não executar downgrade destrutivo.
- Criar backup antes de migrations em PostgreSQL.
- Encadear novas migrations após `0003_product_persistence`.
- Preservar compatibilidade dos endpoints existentes.
- Toda ingestão de performance deve ser deduplicável e rastreável até
  `workflow_run_id` e `publication_queue_id`.

## Próxima arquitetura

```text
Marketplace / Mock Collector
        ↓
Performance Ingestion
        ↓
Normalizer
        ↓
Deduplication
        ↓
Creative Attribution
        ↓
Creative Memory
        ↓
Creative Learning
        ↓
Adaptive Strategy Engine
```

A ETAPA 6.10 deve começar com collector simulado, snapshots versionados,
origem da métrica, janela de coleta, status de sincronização, retry seguro e
atribuição a publicação/run antes das integrações externas reais.
