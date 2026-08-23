# Manifesto de mudanças — ETAPA 6.11

## Novos arquivos

- `backend/alembic/versions/0005_marketplace_connectors.py`
- `backend/app/api/marketplace_connectors.py`
- `backend/app/connectors/__init__.py`
- `backend/app/connectors/credentials.py`
- `backend/app/connectors/marketplaces/__init__.py`
- `backend/app/connectors/marketplaces/base.py`
- `backend/app/connectors/marketplaces/registry.py`
- `backend/app/connectors/marketplaces/mock_connector.py`
- `backend/app/connectors/marketplaces/api_stub_connector.py`
- `backend/app/models/marketplace_connector.py`
- `backend/app/repositories/marketplace_connector_repository.py`
- `backend/app/schemas/marketplace_connector_schema.py`
- `backend/app/services/marketplace_connector_service.py`
- `backend/app/workers/marketplace_sync_worker.py`
- `backend/app/workers/marketplace_sync_daemon.py`
- `backend/tests/test_marketplace_connectors.py`
- `docs/ETAPA_6_11_MARKETPLACE_CONNECTORS.md`
- `docs/ETAPA_6_11_CHANGE_MANIFEST.md`
- `docs/ETAPA_6_11_TEST_REPORT.md`
- `docs/APLICACAO_SEGURA_ETAPA_6_11.md`
- `docs/CONTINUITY_PROMPT_ETAPA_6_11.md`

## Arquivos alterados

- `backend/app/database/migration_runner.py`
- `backend/app/main.py`
- `backend/app/models/__init__.py`
- `backend/app/publication/scheduler_service.py`
- `backend/tests/test_database_migrations.py`
- `docker-compose.yml`
- `README.md`
- `architecture/MODULE_MAP.md`
- `docs/ROADMAP.md`
- `docs/CONTINUITY_PROMPT.md.txt`

## Remoções

Nenhum arquivo, endpoint, tabela, coluna ou dado foi removido.
