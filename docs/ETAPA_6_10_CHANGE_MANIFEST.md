# Manifesto de mudanças — ETAPA 6.10

## Novos arquivos

- `backend/alembic/versions/0004_performance_attribution.py`
- `backend/app/api/performance_ingestion.py`
- `backend/app/collectors/__init__.py`
- `backend/app/collectors/mock_performance_collector.py`
- `backend/app/models/performance_ingestion.py`
- `backend/app/repositories/performance_attribution_repository.py`
- `backend/app/repositories/performance_ingestion_repository.py`
- `backend/app/schemas/performance_ingestion_schema.py`
- `backend/app/services/performance_attribution_service.py`
- `backend/app/services/performance_ingestion_service.py`
- `backend/tests/test_performance_ingestion.py`
- `docs/ETAPA_6_10_PERFORMANCE_INGESTION.md`
- `docs/ETAPA_6_10_TEST_REPORT.md`
- `docs/APLICACAO_SEGURA_ETAPA_6_10.md`
- `docs/CONTINUITY_PROMPT_ETAPA_6_10.md`

## Arquivos atualizados

- `backend/app/database/migration_runner.py`
- `backend/app/main.py`
- `backend/app/models/__init__.py`
- `backend/app/models/creative_performance.py`
- `backend/app/creative_memory/creative_memory_repository.py`
- `backend/tests/test_database_migrations.py`
- `README.md`
- `docs/ROADMAP.md`
- `architecture/MODULE_MAP.md`

## Arquivos removidos

Nenhum.

## Alterações destrutivas

Nenhuma. Não há `DROP`, `TRUNCATE`, `DELETE`, redução de coluna ou downgrade
automático.
