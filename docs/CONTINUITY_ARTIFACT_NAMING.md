# Convenção de nomes para artefatos de continuidade

## Problema evitado

Um wildcard amplo como `homologation_6_11_1_*.json` pode selecionar um relatório ou arquivo final no lugar do contexto operacional original. Isso não deve ser usado em novos scripts.

## Convenção canônica

- Contexto mutável de execução: `context_<escopo>_<UTC>_<id>.json`
- Relatório de validação: `report_<escopo>_<UTC>.json`
- Relatório final imutável: `final_<escopo>_<UTC>.json`
- Snapshot de estado: nome fixo dentro de `continuity`, por exemplo `PROJECT_STATE.json`

## Seleção segura

- Usar regex ancorada, por exemplo `^context_.*\.json$`.
- Para artefatos legados da 6.11.1, aceitar apenas `^homologation_6_11_1_\d{14}-[0-9a-f]{8}\.json$`.
- Nunca selecionar por `*` quando contexto, relatório e encerramento compartilham o mesmo prefixo.
- Relatórios não devem ser modificados depois de criados.

## Helper

Use `scripts/get_latest_continuity_context.ps1` para resolver o contexto mais recente com filtros ancorados.
