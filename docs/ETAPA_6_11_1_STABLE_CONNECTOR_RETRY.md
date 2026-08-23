# ETAPA 6.11.1 — Stable Connector Retry Payload

## Problema corrigido

O sincronizador adicionava `connector_sync_run_id` dentro de `metadata` antes
de enviar o evento para a Performance Ingestion. Como cada execução possui um
novo identificador, um retry legítimo do mesmo evento externo recebia um
`payload_hash` diferente e era auditado incorretamente como
`DUPLICATE_PAYLOAD_MISMATCH`.

## Correção

O evento coletado agora permanece imutável entre a coleta e a ingestão. O
`sync_run_id` continua auditado em `marketplace_sync_runs`, e cada resultado de
sincronização mantém o `ingestion_id`, preservando a rastreabilidade sem
contaminar o hash do payload.

## Compatibilidade

- nenhuma migration nova;
- revisão permanece `0005_marketplace_connectors`;
- nenhuma tabela ou registro é removido;
- deduplicação da ETAPA 6.10 continua sendo a autoridade;
- retries idênticos mantêm o mesmo `payload_hash`;
- payloads realmente alterados continuam gerando mismatch.
