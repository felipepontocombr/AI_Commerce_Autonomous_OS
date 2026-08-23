# Histórico de execução

Este arquivo registra apenas ações comprovadas. Novas entradas devem ser anexadas; nunca reescrever o histórico para ocultar falhas.

| Data/hora | Etapa | Ação comprovada | Resultado |
|---|---|---|---|
| 2026-08-03 | 6.9.1 | Fundação Alembic segura preparada e validada | concluída |
| 2026-08-03 | 6.9.2 | Persistência de produtos e workflow idempotente aplicada | homologada |
| 2026-08-04 | 6.10 | Performance ingestion e attribution aplicadas | homologada |
| 2026-08-04 | 6.10.1 | Retry de mock collector com hash estável | homologada no PostgreSQL real |
| 2026-08-04 17:59 -03:00 | pré-6.11 | Backup custom dump criado e validado | SHA-256 registrado |
| 2026-08-04 18:08 -03:00 | 6.11 | Pacote copiado de forma aditiva; backend e worker reconstruídos | build concluído |
| 2026-08-04 18:09 -03:00 | 6.11 | Migration `0005_marketplace_connectors` aplicada | 13 tabelas, dados preservados |
| 2026-08-04 | 6.11 | Suíte executada no backend | 29 testes, OK |
| 2026-08-05 | 6.11.1 | Pacote aplicado com backup prévio dos arquivos afetados | concluído |
| 2026-08-05 | 6.11.1 | Testes focados de marketplace connector | 10 testes, OK |
| 2026-08-05 | 6.11.1 | Suíte completa no backend | 30 testes em 7.347s, OK, exit code 0 |
| 2026-08-05 | 6.11.1 | Conta mock criada e persistida | sem run e sem ingestão na criação |
| 2026-08-05 | 6.11.1 | Dry-run | 1 evento visualizado, cursor não persistido |
| 2026-08-05 | 6.11.1 | Primeira sincronização real | `ACCEPTED`, cursor offset 1, uma performance |
| 2026-08-05 | 6.11.1 | Retry idêntico | `DUPLICATE`, mesmo payload hash, cursor offset 2 |
| 2026-08-05 | 6.11.1 | Encerramento da homologação | conta DISABLED, worker desligado, 0 dead letters |
| 2026-08-05 | 6.11.2 R2 | Fundação de continuidade revisada com o estado homologado | pacote preparado, ainda não aplicado |

## Regra para novas entradas

Registrar: comando, motivo, resultado, arquivos afetados, banco afetado, testes, erro, aprovação humana e próximo ponto.
