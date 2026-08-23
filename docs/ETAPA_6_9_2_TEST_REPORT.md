# Relatório de validação — ETAPA 6.9.2

## Testes automatizados

Foram validados 12 testes unitários:

- Creative Learning com sinal forte;
- Creative Learning com amostra insuficiente;
- criação de schema completo em banco novo;
- adoção segura do schema original;
- upgrade da revisão `0002_creative_memory` preservando dados;
- bloqueio de schema parcial;
- segunda execução de migration idempotente;
- criação e reutilização de produto persistente;
- atualização e incremento de versão;
- persistência através de nova instância do Product Engine;
- replay com chave de idempotência;
- conflito da mesma chave com payload diferente;
- execuções independentes sem chave.

Resultado:

```text
Ran 12 tests
OK
```

## Teste integrado do workflow

Validado em SQLite isolado:

- primeira execução cria produto versão 1 e uma entrada na fila;
- retry com a mesma chave reutiliza o mesmo `run_id`;
- retry não cria nova fila;
- nova chamada sem chave cria uma execução independente;
- atualização do produto incrementa a versão para 2;
- três execuções intencionais resultam em três filas e três runs.

## Teste da API

Validado com FastAPI TestClient:

- `POST /workflow/intelligent-run` retorna `workflow_waiting`;
- repetição com a mesma `X-Idempotency-Key` retorna
  `idempotent_replay=true`;
- mesma chave com payload diferente retorna HTTP 409;
- `GET /products/{sku}` retorna o produto persistido;
- `GET /workflow-executions` retorna o histórico correto.

## Alembic

- Revisão final: `0003_product_persistence`;
- `alembic check`: nenhuma operação pendente;
- upgrade de `0002` para `0003` preserva registros existentes;
- downgrade destrutivo permanece bloqueado.
