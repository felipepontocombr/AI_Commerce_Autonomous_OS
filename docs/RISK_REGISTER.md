# Registro de riscos

| Risco | Probabilidade | Impacto | Mitigação |
|---|---|---|---|
| perda de alterações locais | alta | crítico | Git, remote privado, commit e tag por etapa |
| execução destrutiva acidental | média | crítico | portões humanos, scripts seguros e lista de proibições |
| divergência entre código e banco | média | alto | snapshots, Alembic, backup e contagens antes/depois |
| vazamento de secrets | média | crítico | referências de segredo, exclusões de pacote e varredura antes de commit |
| duplicação de performance em retries | baixa após correções | alto | idempotência, hash estável e testes de regressão |
| acesso cruzado entre clientes | alta sem tenancy | crítico | organization_id e testes de isolamento |
| atraso por escopo amplo | alta | alto | uma fatia vertical, um marketplace e beta privado |
| dependências mudarem em build futuro | média | alto | versões fixas e lockfile |
| worker processar antes da homologação | média | alto | feature flag e worker inativo por padrão |
| produção sem observabilidade | alta se lançada agora | crítico | staging, logs, métricas, alertas e rollback |
