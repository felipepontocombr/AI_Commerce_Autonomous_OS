# ETAPA 6.13.3 — Invitations + Onboarding SaaS + Organization Switching

## Objetivo
Permitir entrada controlada de equipes no SaaS, múltiplas organizações por usuário e troca segura do tenant ativo sem alterar o núcleo de e-commerce.

## Entregas
- migration aditiva `0009_invitations_org_switching`;
- convites com token bruto entregue somente no momento da criação e persistência apenas do SHA-256;
- aceite por usuário novo sem criar organização paralela;
- aceite por usuário existente e inclusão em segunda organização;
- listagem de organizações do usuário;
- troca de organização com rotação de refresh token;
- contexto de organização persistido por sessão;
- refresh preserva a organização selecionada;
- ADMIN pode convidar MEMBER; somente OWNER pode convidar ADMIN;
- revogação e expiração de convites;
- onboarding read-only baseado no estado real de marketplace/produtos;
- compatibilidade do isolamento tenant com targets 0008 e 0009.

## Segurança
- nenhum token bruto de convite é armazenado;
- OWNER não pode ser criado por convite;
- migration 0009 permanece opt-in;
- safe default do migration runner continua em `0006_marketplace_oauth`;
- nenhuma tabela comercial é alterada pela 0009;
- OAuth Mercado Livre não é modificado;
- manual delivery de convite é desligado por padrão.

## Novos endpoints
- `GET /organizations`
- `POST /organizations/switch`
- `GET /auth/invitations/{token}`
- `POST /auth/invitations/accept-new-user`
- `POST /auth/invitations/accept-existing`
- `POST /organizations/current/invitations`
- `GET /organizations/current/invitations`
- `DELETE /organizations/current/invitations/{invitation_id}`
- `GET /onboarding/status`

## Migration
`0008_tenant_scope_columns -> 0009_invitations_org_switching`

Cria apenas:
- `organization_invitations`
- `session_organization_contexts`

## Feature flags
- `SAAS_INVITATION_TTL_HOURS=72`
- `SAAS_INVITATION_MANUAL_DELIVERY_ENABLED=false`

## Evidência local
- testes focados da etapa: 10/10 PASS;
- regressão tenancy/RBAC relacionada: PASS;
- suíte completa: 187 testes, OK;
- Python compileall: PASS.

Nenhuma evidência deste documento representa aplicação no PostgreSQL real do usuário.
