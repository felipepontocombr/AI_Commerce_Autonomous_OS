# ETAPA 6.13.2 — RBAC + Tenant Backfill + Worker Isolation

## Objetivo

Completar a fundação SaaS iniciada nas etapas 6.13.0/6.13.1 sem criar nova migration:

1. aplicar autorização por papel OWNER / ADMIN / MEMBER;
2. proteger a gestão de membros e impedir organização sem OWNER ativo;
3. disponibilizar backfill explícito e auditável dos registros legados `organization_id IS NULL`;
4. tornar workers de marketplace, publicação e UGC tenant-aware;
5. impedir ativação automática do connector worker.

## RBAC

Permissões centrais:

- OWNER: gestão completa da organização e recursos operacionais;
- ADMIN: gestão operacional, sem gestão de OWNER/membros;
- MEMBER: leitura operacional + execução de agentes/UGC, sem publicação/configuração crítica.

Com `SAAS_TENANT_ISOLATION_ENABLED=false`, a camada RBAC permanece inativa para preservar o comportamento homologado anterior.

## Backfill legado

Nenhuma organização é inferida. O operador precisa informar explicitamente o `organization_id`.

O comando é dry-run por padrão:

```bash
PYTHONPATH=backend python scripts/tenant_backfill.py --organization-id org_xxx
```

A aplicação exige simultaneamente:

- banco já em `0008_tenant_scope_columns`;
- organização existente;
- `SAAS_TENANT_BACKFILL_ENABLED=true`;
- `--apply`;
- confirmação literal `BACKFILL_LEGACY_TO:org_xxx`;
- revisão explícita caso já existam registros de outras organizações.

O backfill executa apenas:

```sql
UPDATE <tabela> SET organization_id = :organization_id
WHERE organization_id IS NULL
```

Não há DELETE, DROP, TRUNCATE ou alteração de schema.

## Workers

### Marketplace connector worker

- passou a processar cada conta dentro do respectivo tenant context;
- dead letters também são processadas no tenant correto;
- contas/dead letters legadas sem `organization_id` são ignoradas e reportadas;
- não executa migrations no boot;
- profile Docker `connectors`;
- `MARKETPLACE_CONNECTOR_WORKER_ENABLED=false` por padrão.

### Publication scheduler

Itens da fila são executados dentro do tenant proprietário. Registros legados sem owner são ignorados quando o isolamento está ativo.

### UGC worker

O job RQ restaura o tenant context recebido no payload antes de executar o pipeline.

## Banco

Nenhuma migration nova.

A última migration preparada continua sendo:

`0008_tenant_scope_columns`

O target seguro padrão continua:

`0006_marketplace_oauth`

## Validação local

- testes focados 6.13.2: 10/10 PASS;
- suíte completa: 177/177 PASS;
- compileall: PASS;
- docker-compose YAML/profile: PASS;
- nenhuma chamada externa paga realizada;
- PostgreSQL real do usuário não foi alterado.
