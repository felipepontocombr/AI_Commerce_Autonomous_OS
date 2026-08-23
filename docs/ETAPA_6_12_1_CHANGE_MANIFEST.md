# ETAPA 6.12.1 — Change Manifest

## Arquivos adicionados

- `backend/alembic/versions/0006_marketplace_oauth_live_connector.py`
- `backend/app/models/runtime_secret.py`
- `backend/app/models/marketplace_live_connector.py`
- `backend/app/repositories/runtime_secret_repository.py`
- `backend/app/services/runtime_secret_service.py`
- `backend/tests/test_runtime_secret_store.py`
- `docs/ETAPA_6_12_SCOPE_REVIEW_AND_APPROVAL_GATE.md`
- `docs/ETAPA_6_12_1_ENCRYPTED_SECRET_STORE.md`
- `docs/ETAPA_6_12_1_CHANGE_MANIFEST.md`
- `docs/ETAPA_6_12_1_TEST_REPORT.md`
- `docs/ETAPA_6_12_1_DEPENDENCY_COMPATIBILITY.md`
- `docs/APLICACAO_SEGURA_ETAPA_6_12_1.md`

## Arquivos atualizados

- `.env.example`
- `README.md`
- `backend/requirements.txt`
- `backend/app/main.py`
- `backend/app/models/__init__.py`
- `backend/app/database/migration_runner.py`
- `backend/app/connectors/credentials.py`
- `backend/tests/test_database_migrations.py`

## Alterações de banco propostas

Migration aditiva `0006_marketplace_oauth`:

- cria `runtime_secret_records`;
- cria `marketplace_oauth_sessions`;
- cria `marketplace_listing_mappings`;
- cria constraints e índices;
- não altera ou remove colunas das 13 tabelas existentes;
- não migra dados existentes;
- bloqueia downgrade destrutivo.

Após aplicação, o PostgreSQL deverá possuir 16 tabelas públicas, incluindo
`alembic_version`.

## Alterações de runtime

- API passa de `0.1.5` para `0.1.6`;
- `CredentialReferenceResolver` passa a resolver `secret://` quando o provider
  criptografado estiver configurado;
- `env://` continua inalterado;
- connectors HTTP reais continuam não implementados;
- worker não é ativado.

## Dependência adicionada

```text
cryptography>=46,<50
```

## Arquivos não alterados

- `docker-compose.yml`;
- `.env`;
- volumes do PostgreSQL;
- adapters de publicação;
- scheduler;
- worker e daemon;
- APIs de OAuth;
- connectors reais de marketplace.

## Itens fora do escopo

- credenciais reais;
- OAuth start/callback/refresh;
- chamadas HTTP ao Mercado Livre;
- coleta de visitas;
- publicação, pedidos, vendas ou webhooks;
- ativação do worker.
