# Estado de implantação

| Ambiente | Estado | Evidência |
|---|---|---|
| Local | parcialmente homologado | backend e PostgreSQL via Docker Compose |
| Staging | não configurado | nenhum arquivo ou ambiente confirmado |
| Produção | não configurado | nenhum domínio, HTTPS ou deploy confirmado |

## Local

- Serviços conhecidos: `database`, `backend`, `connector_worker`
- Backend: porta 8000
- PostgreSQL: porta externa 5433
- Migration confirmada: `0005_marketplace_connectors`
- Worker: inativo no último checkpoint

## Staging pendente

Necessita: Compose ou infraestrutura própria, domínio de staging, HTTPS, secrets, logs, monitoramento, backups e smoke tests.

## Produção pendente

Necessita: arquitetura aprovada, autenticação, tenancy, frontend, marketplace real, observabilidade, legal, suporte, rollback e checklist de lançamento.

## Checkpoint 6.11.1

- ETAPA 6.11.1 homologada no PostgreSQL local.
- Conta mock final `DISABLED`.
- `connector_worker` permanece desligado.
- Nenhum staging ou produção foi criado.
