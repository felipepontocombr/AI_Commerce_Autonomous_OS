# Aplicação segura — ETAPA 6.9.2

## Antes da atualização

1. Permanecer no projeto correto.
2. Confirmar containers `backend` e `database`.
3. Criar e validar um novo `pg_dump`.
4. Não executar `docker compose down -v`.

## Aplicação

O pacote é plano. Extraia em uma pasta temporária, valide os arquivos e copie
sobre a raiz ativa sem `/MIR`, sem `/PURGE` e preservando `.env`, `.git` e
`backups`.

Depois reconstrua somente o backend:

```powershell
docker compose build --no-cache backend
docker compose up -d backend
```

## Resultado esperado

```text
alembic_version = 0003_product_persistence
```

Novas tabelas:

- `products`
- `workflow_execution_history`

As tabelas anteriores e seus registros permanecem preservados.
