# Aplicação segura — ETAPA 6.10

1. Criar novo backup `pg_dump -Fc` do banco atual.
2. Validar tamanho, SHA-256 e catálogo com `pg_restore -l`.
3. Extrair o pacote em pasta temporária.
4. Validar `0004_performance_attribution.py` antes da cópia.
5. Parar somente o backend.
6. Copiar com `robocopy /E`, sem `/MIR` e sem `/PURGE`.
7. Preservar `.env`, `.git` e `backups`.
8. Reconstruir somente o backend com `--no-cache`.
9. Confirmar `alembic_version = 0004_performance_attribution`.
10. Confirmar dados anteriores e executar os 18 testes.

Nunca executar `docker compose down -v`, `volume prune`, `DROP`, `TRUNCATE` ou
`DELETE` durante a aplicação.
