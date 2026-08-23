# AI Commerce Autonomous Universal Intelligence OS

Pacote mestre das SPRINTs 001 até 221 com backend FastAPI para comércio
eletrônico autônomo.

## Estado atual

- ETAPA 6.9 — Creative Memory + Performance Feedback Loop
- ETAPA 6.9.1 — Database Baseline & Safe Migrations
- ETAPA 6.9.2 — Product Persistence + Idempotent Workflow
- ETAPA 6.10 — Performance Ingestion + Creative Attribution
- ETAPA 6.10.1 — Stable Retry Payload Hash Hotfix
- ETAPA 6.11 — Marketplace Connector Foundation + Automated Sync
- ETAPA 6.11.1 — Stable Connector Retry, homologada
- ETAPA 6.12.1 — Encrypted Secret Store + Live Connector Foundations
- Revisão Alembic: `0006_marketplace_oauth`

## Recursos atuais

- catálogo persistente e versionado por SKU;
- workflow idempotente por `X-Idempotency-Key`;
- rastreabilidade entre workflow, fila e publicação;
- ingestão individual, em lote e por collector simulado;
- auditoria de eventos aceitos, duplicados e rejeitados;
- snapshots cumulativos convertidos em deltas;
- atribuição de métricas ao criativo publicado;
- feedback automático para Creative Memory;
- contas persistentes de connectors por marketplace;
- referências seguras de credenciais (`env://`, `vault://`, `secret://`);
- secret store AES-256-GCM com chave externa e rotação versionada;
- fundações persistentes para sessões OAuth e mapping anúncio/SKU;
- bloqueio de credenciais brutas em `settings`;
- cursores persistentes por conta;
- histórico completo de sincronizações;
- dry-run sem alterar cursor ou Creative Memory;
- rate limit local auditável;
- backoff exponencial por falha;
- dead-letter persistente para eventos rejeitados;
- worker automático opcional via Docker Compose;
- integração do ciclo de connectors ao Scheduler existente.

## Segurança de banco

As migrations são aditivas, validam a estrutura antes da adoção, usam advisory
lock no PostgreSQL e bloqueiam downgrades destrutivos.

Documentação principal:

- `docs/ETAPA_6_11_MARKETPLACE_CONNECTORS.md`
- `docs/ETAPA_6_11_CHANGE_MANIFEST.md`
- `docs/ETAPA_6_11_TEST_REPORT.md`
- `docs/APLICACAO_SEGURA_ETAPA_6_11.md`
- `docs/CONTINUITY_PROMPT_ETAPA_6_11.md`


## ETAPA 6.11.1

Hotfix de estabilidade do payload em retries de connectors. A revisão do banco permanece `0005_marketplace_connectors`.


## ETAPA 6.12.1

Fundação criptográfica e persistente do primeiro connector real. A etapa cria
`runtime_secret_records`, `marketplace_oauth_sessions` e
`marketplace_listing_mappings`, mas ainda não inicia OAuth, não usa credenciais
reais, não chama APIs externas e não ativa o `connector_worker`.

Documentação:

- `docs/ETAPA_6_12_SCOPE_REVIEW_AND_APPROVAL_GATE.md`
- `docs/ETAPA_6_12_1_ENCRYPTED_SECRET_STORE.md`
- `docs/ETAPA_6_12_1_CHANGE_MANIFEST.md`
- `docs/ETAPA_6_12_1_DEPENDENCY_COMPATIBILITY.md`
- `docs/ETAPA_6_12_1_TEST_REPORT.md`
- `docs/APLICACAO_SEGURA_ETAPA_6_12_1.md`

## ETAPA 6.12.2 — OAuth Lifecycle (simulated only)

This stage adds a server-side OAuth lifecycle foundation for Mercado Livre
using an injected, in-memory simulated transport. It implements one-time state,
PKCE S256, encrypted session context, encrypted token bundles, versioned token
rotation, soft-delete disconnect, safe account status, and disabled API
accounts. It does not perform external HTTP calls, does not contain real
credentials, does not enable live marketplace integrations, and does not start
the connector worker.

Target runtime metadata:

- API: `0.1.7`
- migration: remains `0006_marketplace_oauth`
- public tables: remain 16
- automated tests: 69
