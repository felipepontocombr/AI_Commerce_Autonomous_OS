# Manifesto de alterações — ETAPA 6.9.2

## Novos arquivos funcionais

- `backend/alembic/versions/0003_product_persistence.py`
- `backend/app/models/product.py`
- `backend/app/models/workflow_execution.py`
- `backend/app/repositories/product_repository.py`
- `backend/app/repositories/workflow_execution_repository.py`
- `backend/app/services/workflow_execution_service.py`
- `backend/tests/test_product_persistence.py`
- `backend/tests/test_workflow_idempotency.py`

## Arquivos funcionais atualizados

- `backend/app/database/migration_runner.py`
- `backend/app/main.py`
- `backend/app/models/__init__.py`
- `backend/app/models/ai_decision_history.py`
- `backend/app/models/publication_queue.py`
- `backend/app/models/publication_execution.py`
- `backend/app/products/product_engine.py`
- `backend/app/repositories/product_repository.py`
- `backend/app/repositories/publication_repository.py`
- `backend/app/repositories/ai_decision_repository.py`
- `backend/app/repositories/execution_repository.py`
- `backend/app/services/product_service.py`
- `backend/app/services/workflow_intelligence_service.py`
- `backend/app/services/ai_decision_service.py`
- `backend/app/services/execution_history_service.py`
- `backend/app/publication/queue_engine.py`
- `backend/app/publication/scheduler_worker.py`
- `backend/app/publication/execution_manager.py`
- `backend/app/api/products.py`
- `backend/app/api/workflow_intelligence.py`
- `backend/app/api/agents_brain.py`
- `backend/app/schemas/product_schema.py`
- `backend/tests/test_database_migrations.py`

## Compatibilidade

- Nenhum arquivo funcional foi removido.
- Nenhuma tabela ou coluna existente é removida.
- Registros antigos recebem `NULL` apenas nos novos campos de rastreabilidade.
- `/products` e `/workflow/intelligent-run` foram preservados.
- O antigo conflito de duas rotas `GET /agents` foi eliminado; a visão do
  Agent Brain agora está explicitamente disponível em `GET /agents/brain`.
