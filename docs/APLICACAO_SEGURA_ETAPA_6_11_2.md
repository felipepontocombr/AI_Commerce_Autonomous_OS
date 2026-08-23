# Aplicação segura — ETAPA 6.11.2 R2

## Escopo

Esta etapa é documental e operacional. Não altera runtime nem banco.

## Procedimento

1. Validar nome, tamanho e SHA-256 do ZIP publicado externamente.
2. Confirmar que o ZIP não contém `.env`, `.git`, backups, dumps, caches, backend, migration ou Docker Compose.
3. Extrair para pasta temporária fora do projeto.
4. Validar `continuity/FILE_MANIFEST.sha256`.
5. Revisar `docs/ETAPA_6_11_2_CHANGE_MANIFEST.md`.
6. Obter aprovação humana para a cópia.
7. Criar backup dos arquivos de continuidade que já existirem no projeto.
8. Copiar de forma aditiva com `robocopy /E`, sem `/MIR` e sem `/PURGE`.
9. Não reconstruir containers e não executar migration.
10. Executar `scripts/preflight.ps1`.
11. Executar `scripts/continuity_snapshot.ps1`.
12. Revisar os snapshots produzidos.
13. Em checkpoint separado, criar e validar backup PostgreSQL pós-6.11.1.
14. Manter o `connector_worker` desligado.

## Destinos permitidos

- `README_CONTINUITY_FOUNDATION.md`
- `docs/**`
- `continuity/**`
- `scripts/**`

## Interrupção obrigatória

Interromper se o pacote contiver arquivos fora dos destinos permitidos, se houver hash divergente, se o manifesto falhar ou se qualquer comando tentar alterar runtime ou banco.
