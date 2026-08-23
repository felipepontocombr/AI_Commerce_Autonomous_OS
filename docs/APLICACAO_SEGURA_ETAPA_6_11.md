# Aplicação segura — ETAPA 6.11

1. Validar o SHA-256 do pacote.
2. Criar `pg_dump -Fc` do banco atual.
3. Validar o catálogo com `pg_restore -l`.
4. Confirmar `alembic_version = 0004_performance_attribution`.
5. Extrair o ZIP em diretório temporário.
6. Validar `0005_marketplace_connectors.py`.
7. Parar somente `backend` e `connector_worker`, se existir.
8. Copiar sem `/MIR` e sem `/PURGE`.
9. Reconstruir `backend` e `connector_worker`.
10. Iniciar o backend e confirmar a migration.
11. Confirmar `alembic_version = 0005_marketplace_connectors`.
12. Confirmar as quatro novas tabelas e a preservação das nove anteriores.
13. Executar os 29 testes.
14. Homologar dry-run antes de ativar o worker automático.

Nunca executar `docker compose down -v`, `docker volume rm`, `DROP`, `TRUNCATE`
ou exclusões de dados durante a aplicação.
