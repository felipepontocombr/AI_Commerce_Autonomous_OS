# ETAPA 6.12.1 — Encrypted Secret Store + Migration 0006

## Objetivo

Criar a fundação persistente e criptográfica necessária para o primeiro
connector real, sem iniciar OAuth, sem usar credenciais reais e sem ativar o
`connector_worker`.

## Revisão Alembic

A revisão aplicada pelo pacote é:

```text
0006_marketplace_oauth
```

O nome curto foi escolhido para permanecer compatível com a coluna padrão de
32 caracteres da tabela `alembic_version`. O arquivo da migration mantém o
nome descritivo `0006_marketplace_oauth_live_connector.py`.

## Estruturas adicionadas

### `runtime_secret_records`

Armazena somente material criptografado e metadata operacional:

- `secret_reference` única;
- provider `database_aesgcm`;
- ciphertext autenticado;
- nonce de 96 bits;
- `key_id` externo;
- versão positiva;
- status `ACTIVE` ou `DELETED`;
- timestamps de criação, rotação e exclusão.

Não existe coluna para access token, refresh token, client secret ou plaintext.

### `marketplace_oauth_sessions`

Reserva a estrutura persistente da próxima subetapa:

- identificador de sessão;
- marketplace;
- hash do `state`;
- referência criptografada do PKCE verifier;
- hash do redirect URI;
- status e expiração.

A ETAPA 6.12.1 não expõe endpoints OAuth nem cria sessões reais.

### `marketplace_listing_mappings`

Reserva o vínculo entre anúncio externo e linhagem interna:

- conta;
- marketplace;
- listing externo;
- SKU;
- workflow;
- fila/publicação;
- versão do produto;
- status e metadata não sensível.

A ETAPA 6.12.1 não cria mappings reais nem inicia coleta.

## Criptografia

O serviço usa AES-256-GCM por meio do pacote `cryptography`.

Propriedades:

- nonce aleatório de 12 bytes por gravação;
- ciphertext autenticado;
- associated data vinculando referência, provider, key id e versão;
- falha explícita quando ciphertext, nonce, referência ou versão são alterados;
- chave mestra fora do banco;
- key ring versionado por `key_id`;
- rotação com `expected_version`;
- bloqueio de rotação com versão obsoleta;
- exclusão lógica com substituição do ciphertext atual por tombstone aleatório;
- responses e metadata públicas não incluem ciphertext ou nonce.

## Variáveis de configuração

Modo recomendado:

```text
AI_COMMERCE_SECRET_KEYS_JSON={"local-v1":"BASE64URL_DE_32_BYTES"}
AI_COMMERCE_ACTIVE_SECRET_KEY_ID=local-v1
```

Modo de compatibilidade com uma chave:

```text
AI_COMMERCE_SECRET_MASTER_KEY_B64=BASE64URL_DE_32_BYTES
AI_COMMERCE_SECRET_KEY_ID=local-v1
```

Nenhuma chave real é incluída no pacote. A aplicação continua iniciando sem
essas variáveis enquanto nenhum `secret://` for resolvido.

## Referências aceitas

```text
secret://namespace/recurso
secret://marketplace/mercado_livre/account-id/oauth
```

Referências inválidas são rejeitadas antes de qualquer escrita.

## Compatibilidade

- `env://` permanece funcionando;
- `vault://` permanece explicitamente não configurado;
- contas mock permanecem funcionando;
- connectors API continuam no stub;
- nenhuma credencial real é necessária;
- feature flags reais permanecem `false`;
- worker permanece desligado.

## Limites de segurança

A exclusão lógica remove o ciphertext ativo da linha atual, mas não promete
remoção física de páginas históricas, WAL ou backups. Esses artefatos contêm
ciphertext, não plaintext, e continuam dependentes da proteção da chave mestra.

A ETAPA 6.12.1 não resolve a ausência de autenticação, RBAC e multitenancy da
API. Por isso não inclui endpoints administrativos de secrets.
