# ETAPA 6.9.2 — Product Persistence + Idempotent Workflow

## Objetivo

Remover a dependência do catálogo temporário em memória e permitir que o
mesmo SKU seja processado novamente com segurança, sem perder histórico e sem
duplicar efeitos quando uma requisição HTTP é repetida.

## Estruturas adicionadas

### `products`

Armazena o estado atual de cada SKU com versão incremental:

- `sku` único;
- dados comerciais e estoque;
- margem calculada;
- `version`;
- datas de criação, atualização e último workflow.

Um SKU novo recebe `version = 1`. Reenvio sem mudanças mantém a versão.
Mudança em dados comerciais incrementa a versão.

### `workflow_execution_history`

Registra cada execução do workflow:

- `run_id` único;
- chave de idempotência opcional;
- hash canônico do payload;
- SKU e versão do produto;
- estágio e status;
- payload de entrada;
- resultado completo;
- erro e timestamps.

## Idempotência

O endpoint continua sendo:

```http
POST /workflow/intelligent-run
```

Uma chave pode ser enviada no header:

```http
X-Idempotency-Key: pedido-externo-123
```

Comportamento:

1. Primeira chamada executa o workflow e salva o resultado.
2. Repetição da mesma chave e mesmo payload devolve o resultado salvo.
3. Repetição da mesma chave com payload diferente retorna HTTP 409.
4. Chamadas sem chave representam reprocessamentos independentes.

## Reprocessamento do mesmo SKU

O Product Engine agora faz upsert persistente:

- `created`: SKU novo;
- `unchanged`: SKU existente sem mudança;
- `updated`: SKU existente alterado e versão incrementada.

Cada nova execução recebe `workflow_run_id`. A fila permite múltiplas
execuções intencionais do mesmo SKU, mas mantém uma única entrada por run.
O Scheduler atualiza a fila por `queue_id`, evitando alterar uma execução
antiga do mesmo SKU.

## Rastreabilidade adicionada

Campos novos e nullable foram adicionados às tabelas existentes:

- `ai_decision_history.workflow_run_id`
- `ai_decision_history.product_version`
- `publication_queue.workflow_run_id`
- `publication_queue.product_version`
- `publication_execution_history.workflow_run_id`
- `publication_execution_history.publication_queue_id`
- `publication_execution_history.product_version`

Registros antigos permanecem válidos com esses campos nulos.

## Endpoints adicionados

```http
GET /products/{sku}
GET /workflow-executions
GET /workflow-executions/{run_id}
```

## Migration

Revisão atual:

```text
0003_product_persistence
```

A migration é exclusivamente aditiva. O downgrade destrutivo permanece
bloqueado.
