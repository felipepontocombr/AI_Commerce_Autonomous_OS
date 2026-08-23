# Dicionário de dados

> Gerado dos modelos SQLAlchemy presentes no código analisado. O PostgreSQL real possui também `alembic_version`.

## `ai_decision_history`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `sku` | `VARCHAR` | não | não | não | `` |
| `decision_type` | `VARCHAR` | não | não | não | `` |
| `source` | `VARCHAR` | não | não | não | `` |
| `decision_data` | `JSON` | sim | não | não | `` |
| `reason` | `VARCHAR` | sim | não | não | `` |
| `workflow_run_id` | `VARCHAR` | sim | não | não | `` |
| `product_version` | `INTEGER` | sim | não | não | `` |
| `created_at` | `DATETIME` | sim | não | não | `` |

## `creative_performance_history`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `sku` | `VARCHAR` | não | não | não | `` |
| `marketplace` | `VARCHAR` | não | não | não | `` |
| `creative_type` | `VARCHAR` | não | não | não | `` |
| `hook` | `TEXT` | não | não | não | `` |
| `views` | `BIGINT` | não | não | não | `ScalarElementColumnDefault(0)` |
| `clicks` | `BIGINT` | não | não | não | `ScalarElementColumnDefault(0)` |
| `sales` | `BIGINT` | não | não | não | `ScalarElementColumnDefault(0)` |
| `conversion_rate` | `FLOAT` | não | não | não | `ScalarElementColumnDefault(0.0)` |
| `workflow_run_id` | `VARCHAR` | sim | não | não | `` |
| `publication_queue_id` | `INTEGER` | sim | não | não | `` |
| `publication_execution_id` | `INTEGER` | sim | não | não | `` |
| `product_version` | `INTEGER` | sim | não | não | `` |
| `ingestion_id` | `VARCHAR` | sim | não | não | `` |
| `external_event_id` | `VARCHAR` | sim | não | não | `` |
| `source` | `VARCHAR` | sim | não | não | `` |
| `metric_mode` | `VARCHAR` | sim | não | não | `` |
| `event_occurred_at` | `DATETIME` | sim | não | não | `` |
| `created_at` | `DATETIME` | não | não | não | `CallableColumnDefault(<function datetime.utcnow at 0x7fae82aa5d00>)` |

## `marketplace_connector_accounts`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `account_id` | `VARCHAR` | não | não | não | `` |
| `marketplace` | `VARCHAR` | não | não | não | `` |
| `display_name` | `VARCHAR` | não | não | não | `` |
| `external_account_id` | `VARCHAR` | sim | não | não | `` |
| `connector_type` | `VARCHAR` | não | não | não | `ScalarElementColumnDefault('mock')` |
| `credential_reference` | `VARCHAR` | sim | não | não | `` |
| `settings_json` | `JSON` | não | não | não | `CallableColumnDefault(<function dict at 0x7fae82ae9080>)` |
| `status` | `VARCHAR` | não | não | não | `ScalarElementColumnDefault('ACTIVE')` |
| `sync_enabled` | `BOOLEAN` | não | não | não | `ScalarElementColumnDefault(True)` |
| `sync_interval_minutes` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(60)` |
| `rate_limit_requests` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(60)` |
| `rate_limit_window_seconds` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(60)` |
| `consecutive_failures` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(0)` |
| `last_error_code` | `VARCHAR` | sim | não | não | `` |
| `last_error_at` | `DATETIME` | sim | não | não | `` |
| `last_sync_at` | `DATETIME` | sim | não | não | `` |
| `next_sync_at` | `DATETIME` | sim | não | não | `` |
| `created_at` | `DATETIME` | não | não | não | `` |
| `updated_at` | `DATETIME` | não | não | não | `` |

## `marketplace_sync_cursors`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `account_id` | `VARCHAR` | não | não | não | `` |
| `cursor_value` | `VARCHAR` | sim | não | não | `` |
| `cursor_state` | `JSON` | não | não | não | `CallableColumnDefault(<function dict at 0x7fae82aead40>)` |
| `last_event_at` | `DATETIME` | sim | não | não | `` |
| `last_snapshot_version` | `INTEGER` | sim | não | não | `` |
| `last_successful_sync_at` | `DATETIME` | sim | não | não | `` |
| `updated_at` | `DATETIME` | não | não | não | `` |

## `marketplace_sync_dead_letters`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `dead_letter_id` | `VARCHAR` | não | não | não | `` |
| `dead_letter_key` | `VARCHAR` | não | não | não | `` |
| `account_id` | `VARCHAR` | não | não | não | `` |
| `sync_run_id` | `VARCHAR` | sim | não | não | `` |
| `marketplace` | `VARCHAR` | não | não | não | `` |
| `external_event_id` | `VARCHAR` | sim | não | não | `` |
| `event_payload` | `JSON` | não | não | não | `` |
| `error_code` | `VARCHAR` | sim | não | não | `` |
| `error_message` | `TEXT` | sim | não | não | `` |
| `retry_count` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(0)` |
| `status` | `VARCHAR` | não | não | não | `ScalarElementColumnDefault('OPEN')` |
| `next_retry_at` | `DATETIME` | sim | não | não | `` |
| `created_at` | `DATETIME` | não | não | não | `` |
| `updated_at` | `DATETIME` | não | não | não | `` |
| `resolved_at` | `DATETIME` | sim | não | não | `` |

## `marketplace_sync_runs`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `sync_run_id` | `VARCHAR` | não | não | não | `` |
| `account_id` | `VARCHAR` | não | não | não | `` |
| `marketplace` | `VARCHAR` | não | não | não | `` |
| `connector_type` | `VARCHAR` | não | não | não | `` |
| `trigger_source` | `VARCHAR` | não | não | não | `` |
| `dry_run` | `BOOLEAN` | não | não | não | `ScalarElementColumnDefault(False)` |
| `status` | `VARCHAR` | não | não | não | `` |
| `cursor_before` | `JSON` | sim | não | não | `` |
| `cursor_after` | `JSON` | sim | não | não | `` |
| `fetched_count` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(0)` |
| `accepted_count` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(0)` |
| `duplicate_count` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(0)` |
| `rejected_count` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(0)` |
| `request_count` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(0)` |
| `rate_limit_remaining` | `INTEGER` | sim | não | não | `` |
| `error_code` | `VARCHAR` | sim | não | não | `` |
| `error_message` | `TEXT` | sim | não | não | `` |
| `details_json` | `JSON` | sim | não | não | `` |
| `started_at` | `DATETIME` | não | não | não | `` |
| `completed_at` | `DATETIME` | sim | não | não | `` |

## `performance_event_registry`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `event_key` | `VARCHAR` | não | não | não | `` |
| `accepted_payload_hash` | `VARCHAR` | não | não | não | `` |
| `source` | `VARCHAR` | não | não | não | `` |
| `source_account` | `VARCHAR` | sim | não | não | `` |
| `marketplace` | `VARCHAR` | não | não | não | `` |
| `external_event_id` | `VARCHAR` | não | não | não | `` |
| `accepted_ingestion_id` | `VARCHAR` | não | não | não | `` |
| `creative_performance_id` | `INTEGER` | sim | não | não | `` |
| `attempt_count` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(1)` |
| `created_at` | `DATETIME` | não | não | não | `` |
| `last_seen_at` | `DATETIME` | não | não | não | `` |

## `performance_ingestion_history`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `ingestion_id` | `VARCHAR` | não | não | não | `` |
| `event_key` | `VARCHAR` | não | não | não | `` |
| `payload_hash` | `VARCHAR` | não | não | não | `` |
| `external_event_id` | `VARCHAR` | sim | não | não | `` |
| `source` | `VARCHAR` | sim | não | não | `` |
| `source_account` | `VARCHAR` | sim | não | não | `` |
| `marketplace` | `VARCHAR` | sim | não | não | `` |
| `metric_mode` | `VARCHAR` | sim | não | não | `` |
| `status` | `VARCHAR` | não | não | não | `` |
| `sync_status` | `VARCHAR` | não | não | não | `` |
| `retry_count` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(0)` |
| `sku` | `VARCHAR` | sim | não | não | `` |
| `workflow_run_id` | `VARCHAR` | sim | não | não | `` |
| `publication_queue_id` | `INTEGER` | sim | não | não | `` |
| `publication_execution_id` | `INTEGER` | sim | não | não | `` |
| `product_version` | `INTEGER` | sim | não | não | `` |
| `creative_performance_id` | `INTEGER` | sim | não | não | `` |
| `creative_type` | `VARCHAR` | sim | não | não | `` |
| `hook` | `TEXT` | sim | não | não | `` |
| `attribution_key` | `VARCHAR` | sim | não | não | `` |
| `attribution_method` | `VARCHAR` | sim | não | não | `` |
| `attribution_confidence` | `FLOAT` | sim | não | não | `` |
| `attribution_warnings` | `JSON` | sim | não | não | `` |
| `views` | `BIGINT` | sim | não | não | `` |
| `clicks` | `BIGINT` | sim | não | não | `` |
| `sales` | `BIGINT` | sim | não | não | `` |
| `delta_views` | `BIGINT` | sim | não | não | `` |
| `delta_clicks` | `BIGINT` | sim | não | não | `` |
| `delta_sales` | `BIGINT` | sim | não | não | `` |
| `conversion_rate` | `FLOAT` | sim | não | não | `` |
| `snapshot_version` | `INTEGER` | sim | não | não | `` |
| `collection_window_start` | `DATETIME` | sim | não | não | `` |
| `collection_window_end` | `DATETIME` | sim | não | não | `` |
| `event_occurred_at` | `DATETIME` | sim | não | não | `` |
| `received_at` | `DATETIME` | não | não | não | `` |
| `processed_at` | `DATETIME` | sim | não | não | `` |
| `duplicate_of_ingestion_id` | `VARCHAR` | sim | não | não | `` |
| `error_code` | `VARCHAR` | sim | não | não | `` |
| `error_message` | `TEXT` | sim | não | não | `` |
| `raw_payload` | `JSON` | sim | não | não | `` |
| `metadata_json` | `JSON` | sim | não | não | `` |

## `products`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `sku` | `VARCHAR` | não | não | não | `` |
| `name` | `VARCHAR` | não | não | não | `` |
| `category` | `VARCHAR` | não | não | não | `` |
| `brand` | `VARCHAR` | não | não | não | `` |
| `cost` | `FLOAT` | não | não | não | `` |
| `price` | `FLOAT` | não | não | não | `` |
| `stock` | `INTEGER` | não | não | não | `` |
| `margin` | `FLOAT` | não | não | não | `` |
| `ai_status` | `VARCHAR` | não | não | não | `ScalarElementColumnDefault('analyzed')` |
| `status` | `VARCHAR` | não | não | não | `ScalarElementColumnDefault('active')` |
| `version` | `INTEGER` | não | não | não | `ScalarElementColumnDefault(1)` |
| `created_at` | `DATETIME` | não | não | não | `` |
| `updated_at` | `DATETIME` | não | não | não | `` |
| `last_workflow_at` | `DATETIME` | sim | não | não | `` |

## `publication_execution_history`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `sku` | `VARCHAR` | não | não | não | `` |
| `marketplace` | `VARCHAR` | não | não | não | `` |
| `status` | `VARCHAR` | não | não | não | `` |
| `execution_time` | `DATETIME` | sim | não | não | `` |
| `workflow_run_id` | `VARCHAR` | sim | não | não | `` |
| `publication_queue_id` | `INTEGER` | sim | não | não | `` |
| `product_version` | `INTEGER` | sim | não | não | `` |
| `result_json` | `JSON` | sim | não | não | `` |

## `publication_queue`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `sku` | `VARCHAR` | não | não | não | `` |
| `title` | `VARCHAR` | não | não | não | `` |
| `status` | `VARCHAR` | sim | não | não | `ScalarElementColumnDefault('scheduled')` |
| `priority` | `INTEGER` | sim | não | não | `ScalarElementColumnDefault(5)` |
| `queue_position` | `INTEGER` | sim | não | não | `` |
| `delay_minutes` | `INTEGER` | sim | não | não | `` |
| `scheduled_at` | `DATETIME` | sim | não | não | `` |
| `workflow_run_id` | `VARCHAR` | sim | não | não | `` |
| `product_version` | `INTEGER` | sim | não | não | `` |
| `metadata_json` | `JSON` | sim | não | não | `` |

## `workflow_execution_history`

| Campo | Tipo | Nulo | PK | Único | Padrão |
|---|---|---:|---:|---:|---|
| `id` | `INTEGER` | não | sim | não | `` |
| `run_id` | `VARCHAR` | não | não | não | `` |
| `idempotency_key` | `VARCHAR` | sim | não | não | `` |
| `request_hash` | `VARCHAR` | não | não | não | `` |
| `sku` | `VARCHAR` | não | não | não | `` |
| `product_version` | `INTEGER` | sim | não | não | `` |
| `status` | `VARCHAR` | não | não | não | `` |
| `current_stage` | `VARCHAR` | não | não | não | `` |
| `request_payload` | `JSON` | sim | não | não | `` |
| `result_payload` | `JSON` | sim | não | não | `` |
| `error_message` | `TEXT` | sim | não | não | `` |
| `created_at` | `DATETIME` | não | não | não | `` |
| `updated_at` | `DATETIME` | não | não | não | `` |
| `completed_at` | `DATETIME` | sim | não | não | `` |

## `alembic_version`

Tabela de controle do Alembic. No PostgreSQL real, a revisão confirmada é `0005_marketplace_connectors`.

| Campo | Função |
|---|---|
| `version_num` | revisão de schema atualmente aplicada |
