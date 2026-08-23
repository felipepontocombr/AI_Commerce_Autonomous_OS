# ETAPA 6.13.0 — SaaS Identity & Tenancy Foundation

## Objetivo

Criar a primeira fundação real de identidade do SaaS sem alterar as tabelas comerciais existentes e sem aplicar automaticamente a nova migration no PostgreSQL ativo.

## Escopo implementado

- usuários persistentes;
- organizações;
- membership com papéis OWNER / ADMIN / MEMBER;
- senha com Argon2id;
- access token JWT assinado;
- refresh token opaco armazenado somente como SHA-256;
- rotação de refresh token;
- sessões revogáveis;
- logout;
- contexto de tenant reutilizável;
- endpoints de cadastro, login, refresh, logout, usuário atual e organização atual;
- feature flag de identidade desligada por padrão.

## Migration preparada

Revision: `0007_identity_tenancy`

Down revision: `0006_marketplace_oauth`

Novas tabelas aditivas:

1. `users`
2. `organizations`
3. `organization_members`
4. `user_sessions`

Nenhuma tabela existente é alterada nesta etapa.

## Gate de migration

O migration runner foi alterado para NÃO usar `alembic upgrade head` implicitamente.

Alvo padrão seguro:

`0006_marketplace_oauth`

A migration 0007 somente é aplicada quando explicitamente selecionada por:

`AI_COMMERCE_MIGRATION_TARGET=0007_identity_tenancy`

ou por chamada explícita do runner com `target_revision="0007_identity_tenancy"`.

Se o banco já estiver em 0007, o alvo padrão 0006 nunca causa downgrade; o runner apenas valida o schema atual.

## Feature flag

`SAAS_IDENTITY_ENABLED=false`

Mesmo com o código presente, cadastro/login ficam indisponíveis até habilitação explícita e configuração do JWT secret.

## Variáveis

- `SAAS_IDENTITY_ENABLED`
- `AI_COMMERCE_AUTH_JWT_SECRET`
- `AI_COMMERCE_AUTH_ACCESS_MINUTES`
- `AI_COMMERCE_AUTH_REFRESH_DAYS`
- `AI_COMMERCE_MIGRATION_TARGET`

O JWT secret deve ter pelo menos 32 caracteres e nunca deve ser commitado.

## Endpoints

- `GET /auth/status`
- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`
- `GET /organizations/current`
- `GET /organizations/current/members`

## Limite proposital desta etapa

As tabelas comerciais existentes (`products`, connectors, publication queue, performance, creative memory, jobs de vídeo) ainda NÃO receberam `organization_id`.

Portanto esta etapa cria a identidade e o contexto de tenant, mas não declara isolamento completo dos dados comerciais.

A próxima migration deverá propagar tenancy de forma aditiva e testada, tabela por tabela.

## Segurança

- sem senha em texto claro;
- sem refresh token bruto no banco;
- access token expirável;
- refresh rotativo;
- sessão revogável;
- nenhuma migration aplicada automaticamente acima da revisão homologada;
- nenhum downgrade destrutivo;
- OAuth Mercado Livre não alterado.
