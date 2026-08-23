# ETAPA 6.12.2 — OAuth Lifecycle
## Revisão técnica e portão de aprovação

**Projeto:** `AI_COMMERCE_AUTONOMOUS_OS_SPRINT_220`  
**Status:** proposta para preparação de pacote — não aplicada  
**Marketplace:** Mercado Livre  
**Modo:** simulado, sem credenciais reais e sem chamadas HTTP externas  
**Data:** 2026-08-05

---

## 1. Estado de entrada confirmado

- ETAPA 6.12.1 homologada.
- API: `0.1.6`.
- Migration: `0006_marketplace_oauth`.
- PostgreSQL: 16 tabelas.
- Testes automatizados: 46 aprovados.
- Secret store homologado no PostgreSQL real.
- Registro de homologação:
  - total: 1;
  - `ACTIVE`: 0;
  - `DELETED`: 1;
  - versão final: 3.
- Plaintext persistido: não.
- Material da chave persistido: não.
- OAuth real: desligado.
- Connector HTTP real: desligado.
- `connector_worker`: desligado.
- Backup PostgreSQL pós-6.12.1:
  - arquivo: `backups\aicommerce_after_6_12_1_20260805_232848.dump`;
  - tamanho: `97104` bytes;
  - SHA-256: `E8181F61F142C5D3246945EC44BEA31A067CBAF793A757BAD90A4DD2294D3397`;
  - 16 tabelas confirmadas no catálogo;
  - backups anteriores preservados.

---

## 2. Objetivo da ETAPA 6.12.2

Implementar e testar o ciclo de vida OAuth do Mercado Livre usando somente transporte simulado:

1. iniciar uma sessão de autorização;
2. gerar `state` aleatório e de uso único;
3. gerar PKCE verifier e challenge;
4. persistir apenas o hash do `state`;
5. armazenar o verifier no secret store;
6. validar o callback;
7. trocar um code simulado por um token bundle simulado;
8. armazenar o token bundle criptografado;
9. criar ou atualizar uma conta de conector API desabilitada;
10. consultar status seguro;
11. rotacionar tokens de forma versionada;
12. desconectar a conta por soft delete dos tokens;
13. exigir nova autorização quando refresh falhar;
14. impedir exposição de tokens em responses e logs.

Nenhum endpoint fará chamada real ao Mercado Livre nesta subetapa.

---

## 3. Decisões de arquitetura

### 3.1 Sem nova migration

A ETAPA 6.12.2 utilizará as estruturas já criadas pela migration `0006`:

- `runtime_secret_records`;
- `marketplace_oauth_sessions`;
- `marketplace_connector_accounts`.

Não é proposta migration `0007` nesta subetapa.

Uma migration adicional só será criada se os testes demonstrarem uma necessidade estrutural que não possa ser atendida com segurança pelas tabelas existentes. Nesse caso, a preparação será interrompida e submetida a uma nova aprovação.

### 3.2 Sessão OAuth

Cada início de autorização criará:

- `oauth_session_id`;
- `marketplace = mercado_livre`;
- `state_hash`;
- `pkce_secret_reference`;
- `redirect_uri_hash`;
- `status = PENDING`;
- `expires_at`;
- timestamps.

O valor bruto de `state` não será armazenado.

### 3.3 Contexto confidencial da sessão

O registro apontado por `pkce_secret_reference` armazenará um JSON criptografado contendo somente o contexto temporário necessário:

```json
{
  "code_verifier": "...",
  "redirect_uri": "...",
  "account_id": null,
  "created_for": "AUTHORIZE"
}
```

Esse segredo será soft-deleted após:

- callback concluído;
- expiração;
- cancelamento;
- falha definitiva.

### 3.4 PKCE

- verifier gerado com fonte criptograficamente segura;
- challenge calculado com SHA-256;
- método `S256`;
- verifier nunca retornado pela API;
- challenge pode constar na URL de autorização;
- verifier armazenado somente criptografado.

### 3.5 Token bundle

O retorno simulado será normalizado para:

```json
{
  "access_token": "...",
  "refresh_token": "...",
  "token_type": "Bearer",
  "expires_in": 21600,
  "scope": "offline_access",
  "user_id": 123456,
  "obtained_at": "...",
  "expires_at": "..."
}
```

O bundle ficará no secret store. A conta armazenará apenas:

```text
credential_reference = secret://marketplace/mercado_livre/accounts/<account_id>/oauth-token
```

### 3.6 Estado da conta

Ao concluir o callback simulado:

- `connector_type = api`;
- `marketplace = mercado_livre`;
- `external_account_id` preenchido pelo transporte simulado;
- `credential_reference` apontando para `secret://`;
- `status = DISABLED`;
- `sync_enabled = false`;
- `next_sync_at = null`.

A conta não será ativada automaticamente.

### 3.7 Refresh

A rotação deverá:

- ler a versão atual do token bundle;
- usar lock lógico por conta;
- exigir `expected_version`;
- receber novo access token e novo refresh token;
- gravar a nova versão atomicamente;
- rejeitar concorrência com versão obsoleta;
- não repetir automaticamente um refresh de resultado ambíguo;
- marcar a conta para reautorização quando o refresh for inválido.

### 3.8 Desconexão

A desconexão deverá:

- soft-delete do token bundle;
- definir `status = DISABLED`;
- definir `sync_enabled = false`;
- remover `next_sync_at`;
- não apagar histórico;
- impedir resolução do token;
- não executar `DELETE` SQL.

---

## 4. Componentes propostos

### Novos arquivos

```text
backend/app/connectors/oauth/__init__.py
backend/app/connectors/oauth/base.py
backend/app/connectors/oauth/pkce.py
backend/app/connectors/oauth/simulated_transport.py
backend/app/repositories/marketplace_oauth_repository.py
backend/app/services/marketplace_oauth_service.py
backend/app/schemas/marketplace_oauth_schema.py
backend/app/api/marketplace_oauth.py
backend/tests/test_marketplace_oauth.py
docs/ETAPA_6_12_2_OAUTH_LIFECYCLE.md
docs/ETAPA_6_12_2_SECURITY_REVIEW.md
docs/ETAPA_6_12_2_TEST_REPORT.md
```

### Arquivos que poderão ser atualizados

```text
backend/app/main.py
backend/app/models/__init__.py
backend/app/services/marketplace_connector_service.py
backend/app/repositories/marketplace_connector_repository.py
backend/app/connectors/credentials.py
backend/tests/test_marketplace_connectors.py
backend/requirements.txt
.env.example
README.md
```

Nenhum `.env` real será incluído ou alterado pelo pacote.

---

## 5. Endpoints propostos

Prefixo:

```text
/marketplace-oauth
```

Rotas:

```text
POST /mercado-livre/start
GET  /mercado-livre/callback
GET  /accounts/{account_id}/status
POST /accounts/{account_id}/refresh
POST /accounts/{account_id}/disconnect
POST /sessions/{oauth_session_id}/cancel
```

### Proteção por feature flag

```text
MERCADO_LIVRE_OAUTH_ENABLED=false
```

Com a flag desligada:

- rotas reais de start/callback/refresh responderão indisponíveis;
- testes utilizarão o serviço com transporte simulado injetado;
- nenhuma chamada externa será feita;
- nenhuma credencial real será aceita.

Não será criado endpoint público que aceite access token ou refresh token fornecido manualmente.

---

## 6. Transporte simulado

O transporte implementará a mesma interface planejada para o cliente HTTP futuro:

```text
build_authorization_url(...)
exchange_code(...)
refresh_token(...)
revoke_token(...)
fetch_identity(...)
```

Cenários simulados obrigatórios:

- sucesso;
- code inválido;
- code já utilizado;
- state inválido;
- sessão expirada;
- callback repetido;
- refresh bem-sucedido;
- refresh token inválido;
- timeout ambíguo;
- identidade divergente;
- revogação simulada;
- erro interno sanitizado.

O transporte simulado não abrirá sockets e não dependerá da internet.

---

## 7. Segurança obrigatória

### State

- aleatório;
- exclusivo;
- armazenado somente como hash;
- expiração curta;
- uso único;
- comparação segura;
- callback repetido rejeitado.

### Redirect URI

- lista de URIs permitidas;
- correspondência exata;
- nenhuma query variável;
- hash persistido na sessão;
- callback rejeitado em caso de divergência.

### Tokens

- nenhum token em log;
- nenhum token em exception pública;
- nenhum token em response;
- nenhum token em `settings_json`;
- nenhum token em query string;
- nenhum token em arquivo de pacote;
- criptografia em repouso pelo secret store;
- acesso via `Authorization: Bearer` apenas na futura fase HTTP real.

### Auditoria

Responses públicas poderão expor apenas:

- account ID;
- marketplace;
- external account ID;
- status;
- token status;
- versão do secret;
- expiração;
- escopos não sensíveis;
- necessidade de reautorização.

---

## 8. Estados propostos

### Sessão OAuth

```text
PENDING
USED
EXPIRED
FAILED
CANCELLED
```

### Status público do vínculo OAuth

```text
NOT_CONNECTED
PENDING_AUTHORIZATION
CONNECTED_DISABLED
REAUTH_REQUIRED
DISCONNECTED
ERROR
```

O status público será derivado dos registros existentes; não exigirá uma nova coluna nesta subetapa.

---

## 9. Critérios de aceite

### Regressão

- os 46 testes existentes continuam aprovados;
- migration permanece `0006_marketplace_oauth`;
- tabelas permanecem 16;
- dados existentes permanecem intactos;
- conector mock continua funcionando;
- OpenAPI anterior continua disponível.

### Sessão e state

- state bruto nunca é persistido;
- state incorreto é rejeitado;
- state reutilizado é rejeitado;
- sessão expirada é rejeitada;
- callback repetido é rejeitado;
- sessão concluída fica `USED`;
- segredo temporário da sessão termina `DELETED`.

### PKCE

- verifier não aparece em response;
- challenge S256 é reproduzível;
- verifier incorreto é rejeitado pelo transporte simulado;
- verifier permanece criptografado em repouso.

### Token bundle

- token bundle é armazenado criptografado;
- metadata não expõe ciphertext, nonce ou tokens;
- conta guarda somente `credential_reference`;
- refresh gera nova versão;
- versão obsoleta é rejeitada;
- token anterior deixa de ser resolvido após rotação;
- desconexão termina com secret `DELETED`.

### Conta

- callback cria conta `api` desabilitada;
- `sync_enabled = false`;
- nenhuma execução de sync é disparada;
- nenhuma ativação automática;
- external account ID é confirmado pelo transporte simulado;
- refresh inválido gera `REAUTH_REQUIRED`.

### Operação

- OAuth real desligado;
- nenhum socket externo;
- nenhuma credencial real;
- nenhum HTTP real;
- `connector_worker` desligado;
- nenhuma publicação;
- nenhum pedido ou venda;
- nenhum webhook.

---

## 10. Homologação proposta

A homologação da 6.12.2 será feita no PostgreSQL real, mas com dados simulados e chave efêmera.

Sequência:

1. confirmar backup pós-6.12.1;
2. criar sessão OAuth;
3. confirmar state hash e segredo PKCE criptografado;
4. executar callback simulado;
5. confirmar conta API desabilitada;
6. confirmar token bundle criptografado;
7. consultar status seguro;
8. executar refresh simulado;
9. confirmar incremento de versão;
10. testar refresh obsoleto;
11. desconectar;
12. confirmar token secret `DELETED`;
13. confirmar sessão `USED`;
14. confirmar `sync_enabled = false`;
15. manter worker desligado.

Nenhum registro será apagado. Os registros de homologação permanecerão desabilitados ou `DELETED` para auditoria.

---

## 11. Fora do escopo

- chamadas reais ao Mercado Livre;
- client ID, client secret ou tokens reais;
- redirect público real;
- publicação de anúncios;
- consulta de visitas;
- pedidos e vendas;
- mensagens;
- pagamentos;
- webhooks;
- outros marketplaces;
- ativação do worker;
- scheduler OAuth;
- frontend;
- autenticação e multitenancy do SaaS.

---

## 12. Riscos e controles

| Risco | Controle |
|---|---|
| state reutilizado | hash único, status e uso único |
| redirect URI adulterado | allowlist e comparação exata |
| verifier exposto | secret store e responses sanitizadas |
| token em log | redaction e testes de captura |
| refresh concorrente | versão esperada e lock lógico |
| refresh ambíguo | sem retry cego e reautorização |
| conta ativada prematuramente | `DISABLED` e `sync_enabled=false` |
| chamada externa acidental | transporte simulado e rede bloqueada nos testes |
| regressão da 6.11 | suíte completa obrigatória |
| perda de histórico | soft delete e proibição de SQL destrutivo |

---

## 13. Resultado esperado do pacote

```text
API proposta: 0.1.7
Migration: permanece 0006_marketplace_oauth
Tabelas: permanecem 16
OAuth real: desligado
HTTP real: desligado
Credenciais reais: ausentes
connector_worker: desligado
```

O pacote será entregue inicialmente como:

```text
PREPARED_NOT_APPLIED
```

Ele terá:

- ZIP flat;
- manifesto SHA-256;
- release manifest;
- relatório de compatibilidade;
- relatório de testes;
- guia de aplicação segura;
- validador separado.

---

## 14. Portão de aprovação

Para autorizar a preparação do pacote, registrar:

```text
APROVO A PREPARACAO DA ETAPA 6.12.2 — OAUTH LIFECYCLE,
COM TRANSPORTE EXCLUSIVAMENTE SIMULADO, STATE DE USO UNICO,
PKCE, TOKEN BUNDLE CRIPTOGRAFADO, ROTACAO VERSIONADA,
DESCONEXAO POR SOFT DELETE E CONTA API DESABILITADA.

NAO AUTORIZO CREDENCIAIS REAIS, CHAMADAS HTTP REAIS,
ATIVACAO DO WORKER, PUBLICACAO, VISITAS, PEDIDOS,
VENDAS, WEBHOOKS OU OUTROS MARKETPLACES.
```

Essa aprovação autoriza apenas criar e testar o pacote. A aplicação no projeto exigirá um checkpoint separado.
