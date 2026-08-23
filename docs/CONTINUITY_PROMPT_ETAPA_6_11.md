# Continuidade — após ETAPA 6.11

Estado esperado:

- Alembic em `0005_marketplace_connectors`;
- Performance Ingestion e Creative Attribution homologadas;
- contas, cursores, sync runs e dead letters persistentes;
- worker automático disponível no Compose;
- credenciais armazenadas somente por referência;
- connector mock funcional;
- connector API com contrato pronto e HTTP pendente.

Próxima evolução sugerida:

## ETAPA 6.12 — First Live Marketplace Connector + OAuth Lifecycle

Implementar um marketplace por vez, mantendo:

- secrets fora do banco e do código;
- renovação de token auditada;
- cursor persistente;
- rate limit e backoff;
- normalização para Performance Ingestion 6.10;
- dry-run e modo sandbox quando disponível;
- nenhuma alteração destrutiva de banco.
