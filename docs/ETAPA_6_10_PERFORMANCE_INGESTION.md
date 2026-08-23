# ETAPA 6.10 — Performance Ingestion + Creative Attribution

## Objetivo

Transformar métricas externas de marketplace em eventos auditáveis,
deduplicados e atribuídos ao workflow, fila, publicação, versão do produto e
criativo que originaram o resultado.

## Fluxo

```text
Marketplace / collector
        ↓
Performance Ingestion API
        ↓
Validação e normalização
        ↓
Event Registry (deduplicação)
        ↓
Creative Attribution
        ↓
Delta de métricas
        ↓
Creative Performance History
        ↓
Creative Learning Engine
        ↓
Adaptive Strategy Engine
```

## Novas tabelas

### `performance_ingestion_history`

Registra todas as tentativas: `ACCEPTED`, `DUPLICATE` ou `REJECTED`. Mantém o
payload original, métricas brutas, deltas, erro, atribuição, origem, janela de
coleta e rastreabilidade.

### `performance_event_registry`

Mantém uma chave única por origem, conta, marketplace e evento externo. É a
camada transacional que impede que retries alimentem a Creative Memory mais de
uma vez.

## Extensão de `creative_performance_history`

Foram acrescentados campos opcionais de linhagem:

- `workflow_run_id`;
- `publication_queue_id`;
- `publication_execution_id`;
- `product_version`;
- `ingestion_id`;
- `external_event_id`;
- `source`;
- `metric_mode`;
- `event_occurred_at`.

Registros manuais anteriores continuam válidos porque os campos são anuláveis.

## Modos de métrica

### Incremental

Os valores recebidos já representam o incremento do evento e são enviados
para a Creative Memory após validação.

### Cumulativo

Os valores são comparados ao último snapshot aceito da mesma origem, conta,
marketplace e atribuição. Somente o delta alimenta a Creative Memory. Regressão
de contador e versão de snapshot obsoleta são rejeitadas e auditadas.

## Atribuição

Prioridade de resolução:

1. `publication_execution_id` explícito;
2. `publication_queue_id` explícito;
3. `workflow_run_id` explícito;
4. execução mais recente do SKU no marketplace;
5. workflow mais recente do SKU;
6. produto persistido mais creative data explícita.

Identificadores explícitos são cruzados para detectar conflito de SKU,
marketplace, workflow, fila ou versão do produto. O hook e o creative type
publicados são preservados quando o payload externo diverge.

## Endpoints

- `POST /performance-ingestion/events`
- `POST /performance-ingestion/batch`
- `POST /performance-ingestion/mock-collector`
- `GET /performance-ingestion/history`
- `GET /performance-ingestion/summary`
- `GET /performance-ingestion/{ingestion_id}`

## Deduplicação

A chave do evento é SHA-256 de:

```text
source | source_account | marketplace | external_event_id
```

O primeiro evento aceito cria o registro único e, quando há delta, uma linha em
`creative_performance_history`. Retries geram linhas `DUPLICATE` no histórico,
mas não criam nova performance. Payload diferente com o mesmo evento externo é
marcado com `DUPLICATE_PAYLOAD_MISMATCH`.

## Collector simulado

O mock collector produz IDs determinísticos por SKU, marketplace e versão do
snapshot. Ele permite testar coleta cumulativa, retries, deltas e atribuição
antes de conectar APIs reais.

## Migration

```text
0003_product_persistence
        ↓
0004_performance_attribution
```

A migration é estritamente aditiva e o downgrade destrutivo permanece
bloqueado.
