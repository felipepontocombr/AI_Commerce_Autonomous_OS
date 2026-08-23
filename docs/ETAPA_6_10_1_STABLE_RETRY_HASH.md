# ETAPA 6.10.1 — Stable Retry Payload Hash Hotfix

## Problema identificado

O collector simulado preenchia `event_occurred_at` com o horário atual quando o
marketplace não fornecia esse campo. Como o payload normalizado participa do
`payload_hash`, duas tentativas idênticas do mesmo evento recebiam hashes
diferentes e eram auditadas como `DUPLICATE_PAYLOAD_MISMATCH`.

A deduplicação principal pelo `external_event_id` continuava segura e não criava
performance duplicada, mas a classificação do retry exato ficava incorreta.

## Correção

- o collector simulado não injeta mais timestamps voláteis;
- `event_occurred_at` é preservado quando vem da fonte;
- quando ausente, permanece `None`;
- `received_at` e `processed_at` continuam sendo gerados pela camada de ingestão;
- retries idênticos agora preservam o mesmo `payload_hash`;
- payload realmente alterado continua gerando `DUPLICATE_PAYLOAD_MISMATCH`.

## Banco de dados

Nenhuma migration nova. A revisão permanece `0004_performance_attribution`.
Nenhuma tabela, coluna ou dado existente é removido ou alterado.

## Teste de regressão

Foi acrescentado um teste que executa duas vezes o mesmo payload pelo collector
simulado e valida:

- primeiro evento `ACCEPTED`;
- segundo evento `DUPLICATE`;
- mesmo `payload_hash`;
- `error_code` e `error_message` nulos;
- nenhuma performance adicional.
