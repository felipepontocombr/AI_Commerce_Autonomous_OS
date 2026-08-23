# ETAPA 6.11 — Marketplace Connector Foundation + Automated Performance Sync

## Objetivo

Criar a fundação persistente para conectar contas de marketplaces, coletar
métricas por cursor e encaminhar todos os eventos pela camada de Performance
Ingestion 6.10, sem duplicar lógica de deduplicação ou Creative Memory.

## Fluxo

```text
Marketplace Account
        ↓
Credential Reference Resolver
        ↓
Connector Registry
        ↓
Persistent Cursor
        ↓
Sync Run / Rate Limit / Dry Run
        ↓
Performance Ingestion 6.10
        ↓
Creative Attribution
        ↓
Creative Memory
```

Eventos rejeitados seguem para:

```text
Rejected Ingestion
        ↓
Marketplace Sync Dead Letter
        ↓
Exponential Retry Backoff
        ↓
Performance Ingestion 6.10
```

## Novas tabelas

### marketplace_connector_accounts

Configura uma conta por marketplace. Armazena apenas `credential_reference`,
nunca o token ou segredo em texto puro.

### marketplace_sync_cursors

Mantém o cursor e o estado da última sincronização concluída sem rejeições.

### marketplace_sync_runs

Audita cada execução, incluindo dry-run, rate limit, contagens, cursor anterior,
cursor posterior e erros.

### marketplace_sync_dead_letters

Preserva eventos rejeitados para inspeção, retry e resolução manual.

## Segurança de credenciais

Referências aceitas:

- `env://NOME_DA_VARIAVEL`
- `vault://caminho/do/segredo`
- `secret://identificador`

As chaves `access_token`, `refresh_token`, `token`, `password`, `secret`,
`client_secret`, `api_key` e `private_key` são recusadas dentro de `settings`.

## Connector types

- `mock`: funcional e determinístico para homologação.
- `api`: contrato e resolução segura de credenciais prontos; HTTP real será
  implementado marketplace por marketplace.

## Cursor seguro

O cursor avança somente quando não existem eventos rejeitados. Eventos já
aceitos podem reaparecer no retry porque a deduplicação 6.10 impede contagem
dupla.

## Backoff

Falhas e execuções parciais aumentam `consecutive_failures` e reagendam a conta
com backoff exponencial limitado a 24 horas. Um sucesso zera o contador.

## Worker automático

O serviço `connector_worker` executa ciclos periódicos. O Scheduler existente
também inclui o resultado de sincronização no campo `marketplace_sync`.
