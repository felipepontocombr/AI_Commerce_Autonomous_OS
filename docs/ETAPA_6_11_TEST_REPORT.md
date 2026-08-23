# Relatório de testes — ETAPA 6.11

## Resultado

```text
Ran 29 tests
OK
```

## Cobertura adicionada

- criação e persistência de contas de connector;
- recusa de credenciais brutas em settings;
- referência `env://` sem exposição do segredo;
- falha auditada quando a credencial de runtime não existe;
- dry-run sem ingestão e sem avanço do cursor;
- ingestão aceita com avanço de cursor;
- evento duplicado sem nova Creative Memory;
- evento rejeitado sem avanço de cursor;
- dead-letter persistente;
- retry de dead-letter com backoff;
- rate limit local auditado;
- upgrade de `0004_performance_attribution` para
  `0005_marketplace_connectors` sem perda de dados;
- migrations idempotentes.

## Outras validações

- compilação completa do backend;
- `alembic check`: nenhuma operação pendente;
- OpenAPI carregado com 71 paths;
- integração FastAPI: criar conta, sincronizar, consultar cursor e runs;
- migration nova validada em SQLite.

## Limitação declarada

A migration ainda deve ser aplicada e homologada no PostgreSQL real do usuário.
Os connectors HTTP reais continuam intencionalmente pendentes; o tipo `api`
possui contrato e resolução segura de credenciais, mas retorna erro auditado até
a implementação específica de cada marketplace.
