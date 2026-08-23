# Relatório de testes — ETAPA 6.10

## Resultado

```text
Ran 18 tests
OK
```

## Cobertura principal

- schema completo em banco novo;
- adoção segura do schema histórico;
- upgrade da revisão `0002` preservando Creative Memory;
- upgrade exato da revisão `0003` preservando produtos e performances;
- segunda execução de migration idempotente;
- recusa de schema parcial não versionado;
- ingestão incremental atribuída ao workflow e fila;
- gravação automática na Creative Memory;
- deduplicação por evento externo;
- snapshots cumulativos gravando apenas deltas;
- rejeição de regressão de contador;
- rejeição de workflow inexistente;
- persistência e versionamento de produtos;
- idempotência do workflow existente.

## Validação adicional

- compilação completa de `app`, `alembic` e `tests`;
- geração do OpenAPI 0.1.4;
- presença dos cinco endpoints de Performance Ingestion;
- 55 paths FastAPI carregados sem falha de importação.

Os avisos de `datetime.utcnow()` pertencem a módulos anteriores e permanecem
não bloqueantes; o código novo de ingestão usa UTC normalizado.
