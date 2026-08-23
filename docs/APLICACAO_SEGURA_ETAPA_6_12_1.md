# Aplicação segura — ETAPA 6.12.1

## Portão inicial

Não aplicar sem:

- backup pós-6.11.1 validado;
- migration atual `0005_marketplace_connectors`;
- 13 tabelas públicas;
- API `0.1.5` disponível;
- `connector_worker` desligado;
- pacote e aplicador com SHA-256 conferidos.

## Ordem de aplicação

1. validar o ZIP sem extrair no projeto;
2. criar backup de código dos arquivos que serão substituídos;
3. extrair para estágio separado;
4. copiar somente os arquivos manifestados;
5. reconstruir apenas a imagem do backend;
6. manter `connector_worker` desligado;
7. iniciar/recriar somente o backend;
8. permitir que o startup aplique `0006_marketplace_oauth`;
9. validar 16 tabelas e preservar todas as contagens anteriores;
10. executar testes focados;
11. executar os 46 testes;
12. testar secret store com chave efêmera, sem credencial real;
13. remover a chave efêmera do ambiente do processo de teste;
14. criar backup PostgreSQL pós-6.12.1;
15. atualizar continuidade.

## Contagens que não podem diminuir

Antes da migration:

```text
products = 1
workflow_execution_history = 1
publication_queue = 11
publication_execution_history = 5
ai_decision_history = 10
creative_performance_history = 5
performance_ingestion_history = 7
performance_event_registry = 4
marketplace_connector_accounts = 1
marketplace_sync_cursors = 1
marketplace_sync_runs = 3
marketplace_sync_dead_letters = 0
```

Após a migration, as contagens acima devem permanecer iguais. As três novas
tabelas devem começar vazias.

## Condições de interrupção

- SHA-256 divergente;
- worker ativo;
- migration diferente de 0005 antes da aplicação;
- contagem anterior divergente;
- backup ausente ou inválido;
- falha no build;
- falha na migration;
- tabela nova ausente;
- plaintext detectado no banco;
- teste anterior regressivo;
- API indisponível.

## Ações proibidas

- `docker compose down -v`;
- `docker volume prune` ou `docker volume rm`;
- `DROP`, `TRUNCATE` ou `DELETE`;
- apagar backups;
- inserir chave real no pacote ou repositório;
- iniciar o worker;
- iniciar OAuth ou chamadas ao marketplace.
