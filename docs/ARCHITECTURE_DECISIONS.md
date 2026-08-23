# Decisões arquiteturais

## ADR-0001 — Preservar o fluxo existente

- Status: CONFIRMADA
- Decisão: manter o fluxo Product Engine → Intelligence → Decision Memory → Creative → Listing → Compliance → Security → Queue → Scheduler → Performance → Memory → Connectors.
- Consequência: novos módulos devem integrar-se ao fluxo, sem criar arquitetura paralela.

## ADR-0002 — Migrations aditivas com Alembic

- Status: CONFIRMADA
- Decisão: alterações de schema são aditivas; migrations aplicadas não são editadas.
- Consequência: correções de schema exigem nova revision.

## ADR-0003 — Credenciais por referência

- Status: CONFIRMADA
- Decisão: guardar referências `env://`, `vault://` ou `secret://`, nunca segredo bruto no banco.

## ADR-0004 — Homologação mock antes de integração real

- Status: CONFIRMADA
- Decisão: dry-run, mock connector, cursor, retries e dead letters são validados antes da API real.

## ADR-0005 — Continuidade baseada em evidência

- Status: APROVAÇÃO PENDENTE
- Decisão proposta: `docs/` e `continuity/` serão a memória permanente do projeto.
- Consequência: novas conversas não dependerão apenas da memória do ChatGPT.

## ADR-0006 — Primeiro marketplace em fatia vertical

- Status: PROPOSTA
- Decisão proposta: concluir um marketplace real antes de implementar os demais.
- Benefício: menor tempo até validação com clientes.

## ADR-0007 — Beta privado com cobrança manual

- Status: PROPOSTA
- Decisão proposta: permitir primeiros clientes por convite e cobrança manual antes do billing automático.
- Benefício: reduzir tempo até receita e validar o produto.

## ADR-0008 — Frontend orientado a uma fatia vertical

- Status: PROPOSTA
- Decisão proposta: construir login → onboarding → conexão → ação principal → resultado antes de ampliar telas.
