# ETAPA 6.9.1 — Database Baseline & Safe Migrations

## Objetivo

Introduzir controle de versão do banco de dados sem apagar ou recriar a
estrutura existente do AI Commerce Autonomous OS.

## Banco auditado antes da implementação

Volume persistente identificado:

`ai_commerce_autonomous_os_sprint_220_postgres_data`

Tabelas originais preservadas:

- `ai_decision_history`
- `publication_execution_history`
- `publication_queue`

A tabela `creative_performance_history` ainda não existia no banco auditado.

## Estratégia de adoção

O startup continua chamando `create_tables()` para preservar compatibilidade,
mas essa função agora delega para o `migration_runner`.

O runner segue estas regras:

1. Se o banco já possui `alembic_version`, executa `upgrade head`.
2. Se não existem tabelas gerenciadas, cria o schema completo pelas migrations.
3. Se as três tabelas originais existem, valida suas colunas antes de registrar
   a baseline.
4. Se a baseline é válida e falta Creative Memory, registra a revisão
   `0001_core_baseline` e executa apenas a migration aditiva
   `0002_creative_memory`.
5. Se o schema está parcial ou incompatível, interrompe sem tentar corrigir ou
   remover estruturas.

## Proteções

- Nenhuma migration contém `DROP TABLE`, `DROP COLUMN`, `TRUNCATE` ou `DELETE`.
- Downgrades destrutivos estão explicitamente bloqueados.
- PostgreSQL usa advisory lock durante o processo para impedir migrations
  concorrentes.
- A tabela nova possui validações para métricas negativas e relações inválidas
  entre views, clicks e sales.
- A execução valida a revisão final e todas as colunas obrigatórias.

## Revisões

### `0001_core_baseline`

Representa o schema original. Em instalações existentes ela é apenas marcada
após validação; em bancos novos ela cria as três tabelas originais.

### `0002_creative_memory`

Cria, somente quando ausente:

- `creative_performance_history`
- índices de SKU, marketplace, tipo criativo e data
- índice composto `(sku, marketplace, created_at)`
- constraints de integridade das métricas

## Aplicação no Docker

Antes de reconstruir, mantenha um backup validado do PostgreSQL.

```powershell
cd C:\Projetos\AI_Commerce_Autonomous_OS_SPRINT_220
docker compose up -d --build
```

No startup, o backend executará a adoção da baseline e a migration aditiva.

## Verificação

```powershell
docker compose exec -T database psql -P pager=off -U postgres -d aicommerce -c "SELECT * FROM alembic_version;"
```

Resultado esperado:

`0002_creative_memory`

```powershell
docker compose exec -T database psql -P pager=off -U postgres -d aicommerce -c "\dt+ public.*"
```

A lista deve manter as três tabelas originais e acrescentar:

- `creative_performance_history`
- `alembic_version`
