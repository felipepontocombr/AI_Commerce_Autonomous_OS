# Matriz de ambientes

| Item | Local | Staging | Produção |
|---|---|---|---|
| Backend | Docker, porta 8000 | não configurado | não configurado |
| PostgreSQL | Docker PostgreSQL 16, porta 5433 | não configurado | não configurado |
| Worker | existe, inativo no checkpoint | não configurado | não configurado |
| Frontend | inexistente | inexistente | inexistente |
| HTTPS | não aplicável local | pendente | pendente |
| Secrets manager | referências previstas | pendente | pendente |
| Monitoramento | logs Docker manuais | pendente | pendente |
| Backup | pg_dump manual validado | pendente | pendente |
| CI/CD | inexistente | inexistente | inexistente |
