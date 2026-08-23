# Runbook operacional local

## Verificação inicial

1. Executar `scripts/preflight.ps1`.
2. Conferir `continuity/PROJECT_STATE.json`.
3. Conferir `continuity/NEXT_SAFE_ACTION.json`.
4. Não iniciar o worker sem autorização.

## Subir backend e banco

Usar o Compose atual, preservando o volume. Não usar `down -v`.

## Snapshot

Executar `scripts/continuity_snapshot.ps1` para atualizar Git, Docker, banco, dependências e health check.

## Testes

- teste focado: `scripts/run_focused_tests.ps1`;
- suíte completa: `scripts/run_full_tests.ps1`.

## Diagnóstico

Executar `scripts/collect_diagnostics.ps1`. O script grava dados em `continuity/runtime` e não altera o banco.

## Contexto para novo chat

Executar `scripts/create_context_bundle.ps1`. O ZIP exclui secrets, dumps, backups, Git e caches.
