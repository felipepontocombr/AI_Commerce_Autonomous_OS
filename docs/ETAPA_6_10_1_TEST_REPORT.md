# Relatório de testes — ETAPA 6.10.1

## Resultado

```text
Ran 19 tests in 1.606s
OK
```

## Novo teste de regressão

- o collector simulado recebe o mesmo payload duas vezes;
- os eventos construídos são idênticos;
- `event_occurred_at` permanece `None` quando não foi fornecido;
- a primeira ingestão é `ACCEPTED`;
- a segunda ingestão é `DUPLICATE`;
- o `payload_hash` é preservado;
- `error_code` e `error_message` permanecem nulos;
- nenhuma performance duplicada é criada.

## Cobertura preservada

Todos os 18 testes da ETAPA 6.10 continuam aprovados, incluindo migrations,
atribuição, snapshots cumulativos, rejeições, persistência de produto e
idempotência do workflow.

## Banco de dados

A revisão permanece `0004_performance_attribution`. Nenhuma migration nova foi
necessária.
