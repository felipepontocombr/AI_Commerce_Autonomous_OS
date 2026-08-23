# ETAPA 6.12.2 — Dependency and Compatibility Review

## Dependencies

No new Python dependency is introduced.

The implementation uses existing project/runtime dependencies:

- Python 3.12;
- FastAPI;
- Pydantic 2;
- SQLAlchemy 2;
- Alembic 1.18+;
- cryptography 46+;
- standard-library `hashlib`, `secrets`, `urllib.parse` and `datetime`.

## Database compatibility

- migration remains `0006_marketplace_oauth`;
- public table count remains 16;
- no schema alteration is included;
- no downgrade is executed;
- no `DROP`, `TRUNCATE` or `DELETE` statement is introduced;
- session and token lifecycle use status transitions and encrypted soft delete.

## API compatibility

- the previous 71 paths and 79 operations remain available;
- six new paths/operations are added;
- target OpenAPI totals are 77 paths and 85 operations;
- existing marketplace connector routes remain unchanged except that enabling a
  Mercado Livre API account is blocked while live flags are disabled.

## Regression result

All previous 46 tests passed together with 24 OAuth tests, totaling 70 tests.

## Deployment compatibility

- no Docker Compose change;
- no `.env` change is included, only `.env.example` documentation;
- backend rebuild is required when the package is later applied;
- connector worker must remain stopped;
- no database migration should run because the Alembic head stays at 0006.
