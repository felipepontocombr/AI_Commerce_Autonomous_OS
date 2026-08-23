# Critérios de aceitação

## Continuidade

- Uma nova conversa identifica a última etapa, migration, teste, pacote, backup e próximo comando.
- Informações não comprovadas são marcadas `NÃO CONFIRMADO`.
- O pacote de contexto não contém `.env`, backups, dumps, `.git` ou caches.
- Contextos, relatórios e encerramentos têm nomes distintos e seleção ancorada.

## ETAPA 6.11.1 — atendidos

- [x] Mesmo evento em retry produz o mesmo payload hash.
- [x] Retry retorna `DUPLICATE`.
- [x] Não existe `DUPLICATE_PAYLOAD_MISMATCH` no retry idêntico.
- [x] Apenas uma performance é criada.
- [x] Event registry permanece único e registra duas tentativas.
- [x] Cursor avança de 1 para 2.
- [x] Nenhuma dead letter é criada.
- [x] Conta de homologação é desabilitada ao final.
- [x] Migration permanece em `0005_marketplace_connectors`.
- [x] 30 testes passam com exit code 0.

## ETAPA 6.11.2

- O ZIP contém somente raiz documental, `docs`, `continuity` e `scripts`.
- Não contém `.env`, `.git`, backups, dumps, caches ou código de runtime.
- Todos os JSONs são válidos.
- O manifesto SHA-256 cobre todos os arquivos, exceto ele próprio.
- A aplicação não reconstrói containers nem executa migration.
- Preflight e snapshot são executados depois da cópia.

## Primeiros clientes

- Login funcional.
- Organização isolada.
- Marketplace prioritário conectado.
- Fluxo principal completo.
- Resultado visível no frontend.
- Erros rastreáveis.
- Onboarding e suporte disponíveis.
- Staging aprovado antes de produção.
