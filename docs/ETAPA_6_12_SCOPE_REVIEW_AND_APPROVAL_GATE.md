# ETAPA 6.12 — Revisão de Escopo e Portão de Aprovação

**Projeto:** AI_COMMERCE_AUTONOMOUS_OS_SPRINT_220  
**Título do roadmap:** First Live Marketplace Connector + OAuth Lifecycle  
**Marketplace recomendado:** Mercado Livre  
**Status:** PROPOSTA — nenhuma alteração de runtime autorizada por este documento  
**Data da revisão:** 2026-08-05

---

## 1. Estado de entrada comprovado

A ETAPA 6.12 parte do seguinte estado operacional:

- ETAPA 6.11.1 homologada no PostgreSQL real.
- ETAPA 6.11.2 aplicada e registrada como `APPLIED_AND_SNAPSHOTTED`.
- Migration atual: `0005_marketplace_connectors`.
- API atual: `0.1.5`.
- Suíte completa anterior: 30 testes aprovados.
- 13 tabelas públicas no PostgreSQL.
- Conta mock de homologação desabilitada.
- Retry idêntico comprovado como `DUPLICATE`.
- Payload hash estável.
- Uma única performance criativa para o evento homologado.
- Zero dead letters para a conta homologada.
- `connector_worker` desligado.
- Backup PostgreSQL pós-6.11.1 criado e validado:
  - arquivo: `backups\aicommerce_after_6_11_1_20260805_203748.dump`;
  - tamanho: `79176` bytes;
  - SHA-256: `A041C0B117054FEED896989BD9C1A07BD2CDF3682A546A5408BA1C23B8901D7F`;
  - catálogo `pg_restore -l` validado;
  - backups anteriores preservados.

---

## 2. Diagnóstico do código atual

A fundação existente já possui:

- contas de conectores;
- `credential_reference`;
- rejeição de segredos brutos em `settings`;
- registry de conectores;
- conector mock;
- stub de connector API;
- cursores persistentes;
- sync runs;
- dry-run;
- rate limit local;
- backoff;
- dead letters;
- retries;
- integração com a ingestão de performance;
- worker opcional, atualmente desligado.

Lacunas para um conector real:

1. `ApiMarketplacePerformanceConnector` ainda retorna `API_CONNECTOR_NOT_IMPLEMENTED`.
2. `CredentialReferenceResolver` lê `env://`, mas não possui um provider persistente e gravável para tokens rotativos.
3. Não existe fluxo OAuth de autorização, callback, `state`, PKCE, refresh ou desconexão.
4. Não existe armazenamento criptografado para access/refresh tokens.
5. Não existe vínculo persistente entre um anúncio externo e a linhagem interna:
   - SKU;
   - workflow;
   - publication queue;
   - publication execution;
   - versão do produto.
6. Não existe cliente HTTP real com timeout, tratamento de 401/403/429 e observabilidade segura.
7. O sistema não possui autenticação, multitenancy ou RBAC; por isso a integração real deve permanecer restrita à homologação local e protegida por feature flag.
8. O modelo atual exige `sales <= clicks <= views`. A API de visitas fornece visitas, mas não fornece uma métrica equivalente a cliques no mesmo contrato. Portanto, pedidos/vendas não devem entrar nesta primeira fatia sem uma revisão separada do modelo de métricas.

---

## 3. Decisão recomendada

Implementar a ETAPA 6.12 como uma fatia vertical controlada:

> **Mercado Livre OAuth + coleta read-only de visitas de dias encerrados, para anúncios previamente vinculados a SKUs internos.**

A implementação não publicará, atualizará ou removerá anúncios.

O connector API real será habilitado somente para:

```text
marketplace = mercado_livre
connector_type = api
```

Amazon, TikTok Shop, Shopee e Shopify continuarão usando o stub `contract_ready_http_pending`.

---

## 4. Por que Mercado Livre

- Já existe como marketplace suportado no registry.
- Foi usado na homologação mock da fundação 6.11.1.
- O roadmap determina concluir um marketplace real antes de ampliar para os demais.
- A documentação oficial possui fluxo OAuth server-side, renovação de token, consulta de identidade, itens do vendedor e visitas.
- É aderente ao mercado brasileiro e permite uma primeira integração read-only.

---

## 5. Restrições oficiais que afetam a arquitetura

### 5.1 OAuth

O fluxo deve usar Authorization Code Grant do lado do servidor.

Controles obrigatórios:

- `state` aleatório, único e com expiração;
- validação estrita do redirect URI;
- PKCE quando habilitado na aplicação;
- troca do code pelo token no backend;
- token enviado em `Authorization: Bearer`;
- nenhum token em query string, log, response pública, banco em texto puro ou arquivo de contexto.

### 5.2 Rotação do refresh token

A renovação devolve um novo refresh token. Somente o último refresh token gerado permanece utilizável e ele é de uso único.

Consequências:

- rotação deve ser atômica;
- não pode haver refresh concorrente para a mesma conta;
- não deve existir retry cego de refresh após timeout ambíguo;
- uma resposta ambígua deve marcar a credencial como `REAUTH_REQUIRED` ou `TOKEN_REFRESH_UNCERTAIN`;
- o token antigo só pode ser descartado depois da persistência segura do novo bundle.

### 5.3 Segurança

Access token, refresh token e client secret devem permanecer criptografados em repouso e com acesso restrito.

O banco poderá armazenar:

- referência do segredo;
- ciphertext;
- nonce/metadata criptográfica;
- versão;
- timestamps;
- status operacional.

O banco não poderá armazenar:

- access token em texto puro;
- refresh token em texto puro;
- client secret em texto puro;
- code verifier em texto puro.

A chave mestra deverá vir do ambiente de execução e nunca do banco, repositório, ZIP, backup de contexto ou log.

---

## 6. Escopo funcional aprovado proposto

### 6.1 Secret provider gravável

Implementar `secret://` como provider criptografado e versionado.

Requisitos:

- criptografia autenticada;
- chave mestra externa;
- leitura e escrita de bundle JSON;
- rotação atômica por versão;
- exclusão lógica/segura ao desconectar;
- nenhuma exposição de plaintext em `to_dict`, logs ou exceptions;
- testes que provem que tokens não aparecem no banco em texto puro.

### 6.2 Sessões OAuth

Criar sessões temporárias para autorização:

- marketplace;
- state hash;
- referência criptografada do PKCE verifier;
- redirect URI validado;
- expiração;
- uso único;
- status;
- timestamps.

O `state` bruto não será persistido.

### 6.3 Ciclo OAuth do Mercado Livre

Rotas propostas:

```text
POST /marketplace-connectors/oauth/mercado-livre/start
GET  /marketplace-connectors/oauth/mercado-livre/callback
GET  /marketplace-connectors/accounts/{account_id}/oauth/status
POST /marketplace-connectors/accounts/{account_id}/oauth/refresh
POST /marketplace-connectors/accounts/{account_id}/oauth/disconnect
```

Comportamento:

- `start` cria uma sessão e retorna URL de autorização;
- `callback` valida state, troca code, consulta identidade e cria/atualiza a conta;
- `status` retorna somente metadata segura;
- `refresh` executa rotação atômica;
- `disconnect` elimina o bundle de tokens e desabilita a conta;
- nenhum endpoint retorna token ou client secret.

### 6.4 Cliente HTTP

Implementar cliente HTTP dedicado com:

- base URL permitida;
- timeout explícito;
- user-agent identificável;
- redaction de headers;
- tratamento de 400, 401, 403, 404, 409, 429 e 5xx;
- leitura de `Retry-After` quando disponível;
- limite de corpo de erro;
- sem retry automático para troca/refresh de token;
- retry limitado para GET idempotente;
- injeção de transporte para testes.

### 6.5 Identidade da conta

Após OAuth, consultar a identidade autenticada e registrar:

- `external_account_id`;
- nickname ou nome público em metadata não sensível;
- site/país quando disponível;
- escopos;
- validade do token;
- status da conexão.

A conta só poderá ficar `ACTIVE` depois da confirmação de identidade.

### 6.6 Vínculo anúncio ↔ linhagem interna

Criar vínculo persistente entre:

- account_id;
- marketplace;
- external_listing_id;
- SKU;
- workflow_run_id;
- publication_queue_id;
- publication_execution_id opcional;
- product_version;
- status;
- metadata não sensível.

Rotas propostas:

```text
POST /marketplace-connectors/accounts/{account_id}/listing-mappings
GET  /marketplace-connectors/accounts/{account_id}/listing-mappings
PUT  /marketplace-connectors/accounts/{account_id}/listing-mappings/{mapping_id}
POST /marketplace-connectors/accounts/{account_id}/listing-mappings/{mapping_id}/disable
```

Nenhuma coleta real poderá ocorrer para anúncio sem vínculo válido.

### 6.7 Coleta de visitas

A primeira coleta real será limitada a visitas de anúncios vinculados.

Regras:

- somente leitura;
- somente períodos encerrados, inicialmente o dia anterior;
- um evento por anúncio e por dia;
- sem coleta do dia corrente;
- sem pedidos/vendas nesta fatia;
- `views` recebe as visitas do período;
- `clicks = 0`;
- `sales = 0`;
- `metric_mode = incremental`;
- evento estável:

```text
mercado_livre:visits:{seller_id}:{item_id}:{YYYY-MM-DD}
```

- cursor por data encerrada e posição de mapping;
- retry do mesmo período deve resultar em `DUPLICATE`, nunca em segunda performance;
- mudança inesperada no payload de um período já encerrado deve ser auditada e não sobrescrita silenciosamente.

### 6.8 Feature flags

Todas as funções reais deverão nascer desligadas:

```text
MARKETPLACE_LIVE_CONNECTORS_ENABLED=false
MERCADO_LIVRE_OAUTH_ENABLED=false
MERCADO_LIVRE_SYNC_ENABLED=false
```

Mesmo com as flags habilitadas, o `connector_worker` continuará desligado durante toda a homologação manual.

---

## 7. Migration proposta

Criar uma migration aditiva:

```text
0006_marketplace_oauth_live_connector
```

Estruturas propostas:

### `runtime_secret_records`

- id;
- secret_reference único;
- provider;
- ciphertext;
- nonce/iv;
- key_id;
- version;
- status;
- created_at;
- updated_at;
- rotated_at;
- deleted_at.

### `marketplace_oauth_sessions`

- id;
- oauth_session_id único;
- marketplace;
- state_hash único;
- pkce_secret_reference;
- redirect_uri_hash;
- status;
- expires_at;
- used_at;
- error_code;
- created_at;
- updated_at.

### `marketplace_listing_mappings`

- id;
- mapping_id único;
- account_id;
- marketplace;
- external_listing_id;
- sku;
- workflow_run_id;
- publication_queue_id;
- publication_execution_id;
- product_version;
- status;
- metadata_json;
- created_at;
- updated_at.

Índices e constraints:

- unicidade por `(account_id, external_listing_id)`;
- status controlado;
- FKs lógicas ou físicas após análise de compatibilidade;
- nenhum `ON DELETE CASCADE` que elimine histórico;
- nenhuma alteração destrutiva nas tabelas existentes.

---

## 8. Subetapas fechadas

### 6.12.0 — Scope Freeze

- consolidar este documento;
- validar documentação oficial;
- congelar endpoints e critérios;
- nenhuma mudança no runtime.

### 6.12.1 — Encrypted Secret Store + Migration 0006

- modelos;
- repository;
- criptografia;
- migration;
- testes;
- backup pré-migration;
- worker desligado.

### 6.12.2 — OAuth Lifecycle

- sessão, state, PKCE;
- start/callback/status/refresh/disconnect;
- transporte HTTP simulado;
- rotação atômica;
- nenhum token exposto;
- sem credenciais reais.

### 6.12.3 — Listing Mapping + Live Visits Connector

- mapping persistente;
- conector Mercado Livre API;
- consulta de identidade;
- visitas de períodos encerrados;
- cursor;
- rate limit;
- ingestão e atribuição;
- testes simulados completos.

### 6.12.4 — Homologação com credenciais reais

- aprovação humana específica;
- app Mercado Livre configurada;
- redirect URI validado;
- uma conta de teste;
- um mapping de teste;
- dry-run;
- uma coleta real read-only;
- retry idêntico;
- conta desabilitada ao final, quando aplicável;
- worker permanece desligado.

### 6.12.5 — Ativação operacional

Não faz parte da autorização inicial.

Exige aprovação separada para:

- habilitar flags;
- iniciar worker;
- definir frequência;
- ativar alertas;
- estabelecer rollback;
- observar primeiro ciclo agendado.

---

## 9. Fora do escopo

Não implementar nesta etapa:

- publicação real de produtos;
- atualização ou remoção de anúncios;
- pedidos e vendas;
- pagamentos;
- envios;
- mensagens;
- webhooks/notificações;
- outros marketplaces;
- frontend;
- autenticação de usuários do SaaS;
- organizações/multitenancy;
- billing;
- worker ativo;
- produção pública;
- migração de todos os segredos para vault externo;
- garantia de disponibilidade comercial.

---

## 10. Critérios mínimos de aceite

### Compatibilidade

- todos os 30 testes existentes continuam aprovados;
- migration anterior permanece intacta;
- upgrade para `0006` aprovado;
- downgrade somente estrutural e nunca usado em produção sem aprovação;
- nenhum dado anterior perdido;
- contas mock continuam funcionando;
- todos os marketplaces não implementados continuam no stub.

### Segurança

- nenhum token em logs;
- nenhum token em responses;
- nenhum token em `settings_json`;
- nenhum token em plaintext no banco;
- state de uso único;
- sessão expirada rejeitada;
- callback repetido rejeitado;
- PKCE validado quando habilitado;
- refresh concorrente bloqueado;
- refresh token rotacionado atomicamente;
- segredo removido ao desconectar.

### Connector

- identidade autenticada confirmada;
- mapping obrigatório;
- dia corrente não coletado;
- cursor não avança em falha;
- 401/403 causam estado de reautorização;
- 429 respeita janela de espera;
- 5xx não corrompe token nem cursor;
- dry-run não grava cursor nem performance;
- primeira coleta aceita um evento;
- retry idêntico cria auditoria `DUPLICATE`;
- uma única performance por evento;
- dead letter somente para rejeição de ingestão;
- worker desligado.

### Continuidade

- backup pré-migration validado;
- package manifest com SHA-256;
- relatório de mudanças;
- relatório de testes;
- OpenAPI atualizado;
- PROJECT_STATE e NEXT_SAFE_ACTION atualizados;
- backup pós-homologação;
- nenhum `.env`, token ou chave em pacote/context bundle.

---

## 11. Riscos e mitigação

| Risco | Mitigação |
|---|---|
| perda do refresh token por rotação concorrente | lock por conta, compare-and-swap e versão |
| timeout ambíguo no refresh | não repetir cegamente; marcar reautorização necessária |
| vazamento em log | redaction central e testes de captura de logs |
| API pública sem autenticação | feature flag desligada, homologação local e sem exposição pública |
| mapeamento errado de anúncio | mapping explícito e validação de lineage |
| duplicidade de performance | external_event_id estável e hash canônico |
| visitas do dia mudarem | coletar somente período encerrado |
| worker disparar antes da hora | serviço desligado e portão humano separado |
| regressão do mock | suíte de regressão obrigatória |
| escopo crescer para publicação/pedidos | lista de fora do escopo e subetapas fechadas |

---

## 12. Portão de aprovação

A aprovação recomendada é:

```text
APROVO A ETAPA 6.12 COM ESCOPO CONTROLADO:
MERCADO LIVRE, OAUTH, SECRET STORE CRIPTOGRAFADO,
MAPPING DE ANUNCIOS E COLETA READ-ONLY DE VISITAS
DE PERIODOS ENCERRADOS.

PEDIDOS, VENDAS, PUBLICACAO REAL, WEBHOOKS,
OUTROS MARKETPLACES E ATIVACAO DO WORKER
PERMANECEM FORA DO ESCOPO.
```

Após essa aprovação, a próxima ação segura será preparar somente a **ETAPA 6.12.1 — Encrypted Secret Store + Migration 0006**, sem ainda usar credenciais reais e sem iniciar o worker.

---

## 13. Fontes oficiais consultadas

- Documentação Mercado Livre — Autenticação e Autorização.
- Documentação Mercado Livre — Gestão de Identidades e Acessos.
- Documentação Mercado Livre — Recurso de Visitas.
- Documentação Mercado Livre — Busca de Itens.
- Documentação Mercado Livre — Gerenciamento de Orders.
- Documentação Mercado Livre — Notificações.

As fontes foram consultadas para congelar o escopo técnico em 2026-08-05. Elas deverão ser verificadas novamente antes da homologação com credenciais reais.
