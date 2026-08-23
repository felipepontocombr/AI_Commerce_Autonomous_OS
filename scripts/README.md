# Scripts de continuidade

Todos os scripts são projetados para PowerShell e preservação de dados.

Eles não usam `down -v`, remoção de volume, `/MIR`, `/PURGE`, `DROP`, `TRUNCATE` ou `DELETE`.

Scripts que escrevem arquivos gravam apenas em `continuity`, `continuity/runtime`, `context-bundles` ou `backups`.

Antes de executar scripts de alteração, obtenha aprovação humana.

## Destaques

- `update_continuity_record.ps1` exige `-ApprovedByHuman` e apenas anexa uma entrada ao ledger.
- `create_context_bundle.ps1` exclui secrets, Git, backups, dumps e caches.
- `backup_database.ps1` cria um novo dump e não remove backups anteriores.
- `get_latest_continuity_context.ps1` seleciona contexto por regex ancorada e evita confundir relatório com estado operacional.
