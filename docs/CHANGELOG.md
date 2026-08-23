# Changelog consolidado

## ETAPA 6.11.2 R2 — preparada, ainda não aplicada

- Fundação documental de continuidade revisada após a homologação 6.11.1
- Estado do projeto e banco atualizado
- Evidência de homologação legível por humanos e por máquina
- Snapshots e próxima ação corrigidos
- Convenção de nomes para separar contexto, relatório e encerramento
- Helper seguro para localizar contexto sem wildcard amplo
- Nenhuma migration
- Nenhuma alteração de runtime
- Nenhuma escrita no banco pela aplicação do pacote

## ETAPA 6.11.1 — homologada

- Estabilização do payload hash no retry de connector
- 10 testes focados aprovados
- 30 testes completos aprovados
- Dry-run, sincronização e retry homologados no PostgreSQL real
- Retry idêntico retornou `DUPLICATE`
- Payload hash permaneceu idêntico
- Nenhuma performance duplicada
- Nenhuma dead letter
- Conta mock desabilitada ao final

## ETAPA 6.11

- Contas de connector, cursores, runs e dead letters
- Worker opcional, mock e API stub
- Migration `0005_marketplace_connectors`

## ETAPA 6.10.1

- Hash estável no mock collector

## ETAPA 6.10

- Ingestão, deduplicação e atribuição de performance

## ETAPA 6.9.2

- Produtos persistentes e workflow idempotente

## ETAPA 6.9 / 6.9.1

- Creative Memory e fundação Alembic segura
