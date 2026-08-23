# ETAPA 6.9 — Creative Memory + Performance Feedback Loop

## Objetivo

Persistir métricas de criativos e transformar os resultados observados em sinais seguros para o Strategy Engine e para o Creative Execution Engine.

## Fluxo integrado

```text
Performance Data
        ↓
Creative Memory Repository
        ↓
Creative Learning Engine
        ↓
Adaptive Strategy Engine
        ↓
Creative Execution Engine
        ↓
Publication Queue
```

## Persistência

Tabela criada e versionada no startup pelas migrations seguras do Alembic:

`creative_performance_history`

Campos:

- `sku`
- `marketplace`
- `creative_type`
- `hook`
- `views`
- `clicks`
- `sales`
- `conversion_rate`
- `created_at`

Cada envio registra um snapshot de performance, preservando o histórico para análise agregada.

## Endpoints

### Registrar performance

`POST /creative-memory/performance`

```json
{
  "sku": "023",
  "marketplace": "mercado_livre",
  "creative_type": "problem_solution",
  "hook": "Sua casa está realmente protegida?",
  "views": 2000,
  "clicks": 180,
  "sales": 24,
  "conversion_rate": 13.3333
}
```

Quando `conversion_rate` não é enviado, o serviço calcula `sales / clicks * 100`.

### Consultar histórico

`GET /creative-memory/history`

Filtros opcionais:

- `sku`
- `marketplace`
- `creative_type`
- `limit`

### Consultar aprendizado

`GET /creative-memory/learning?sku=023`

Retorna ranking por hook, marketplace e tipo criativo, além das recomendações para a estratégia.

### Consultar recomendação de um SKU

`GET /creative-memory/recommendation/023`

## Regras de segurança do aprendizado

- Um hook só substitui o hook-base quando existe sinal mínimo de performance.
- Amostras muito pequenas permanecem registradas, mas não alteram automaticamente a execução.
- Hooks e tipos criativos globais não são aplicados a outro SKU sem histórico específico.
- Sinais globais podem ajustar marketplaces de forma limitada e ponderada por confiança.
- Se a memória estiver indisponível, o Strategy Engine preserva integralmente a estratégia anterior.
- Os ajustes de marketplace são limitados e o score final permanece entre 0 e 100.

## Integrações realizadas

- `StrategyEngine` consulta Creative Memory antes de ordenar marketplaces.
- `MarketplaceScoringEngine` recebe ajustes opcionais de performance.
- `CreativeExecutionEngine` reutiliza o hook vencedor quando o sinal é acionável.
- `WorkflowIntelligenceService` registra a etapa `CREATIVE_MEMORY_FEEDBACK`.
- `PublicationQueueEngine` preserva `creative_intelligence` e `creative_execution` no metadata da fila.
- `PublicationExecutionManager` mantém rastreabilidade do criativo publicado.


## Controle de schema

A partir da ETAPA 6.9.1, `Base.metadata.create_all()` não é mais responsável
por evoluir o banco. O startup preserva a função pública `create_tables()`, mas
ela delega para o migration runner, que valida o schema existente, registra a
baseline e aplica somente migrations aditivas.
