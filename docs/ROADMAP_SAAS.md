# Roadmap até SaaS Premium

## Fase 0 — Proteção e continuidade

- [x] Homologar 6.11.1
- [ ] Aplicar a fundação de continuidade 6.11.2 R2
- [ ] Criar e validar backup pós-6.11.1
- [ ] Atualizar snapshot Git e revisar secrets
- [ ] Proteger o estado no Git com commit e tag aprovados

## Fase 1 — Estabilização operacional

- [x] Homologar connector mock no PostgreSQL real
- [ ] Corrigir warnings de `datetime.utcnow()` em etapa isolada
- [ ] Criar lockfile reproduzível após teste de compatibilidade
- [ ] Ativar worker sob feature flag e aprovação separada
- [ ] Consolidar health checks, logs e runbooks

## Fase 2 — Identidade e multitenancy

- Usuários, sessões, organizações, papéis, permissões e isolamento

## Fase 3 — Primeiro marketplace real

- OAuth, token refresh, rate limit, mapeamento, webhooks e observabilidade

## Fase 4 — Frontend Premium

- Design system e fatia vertical do onboarding ao resultado

## Fase 5 — Staging

- CI/CD, ambiente, HTTPS, monitoramento, backups e smoke tests

## Fase 6 — Beta privado

- Convites, onboarding assistido, suporte e cobrança manual

## Fase 7 — Produção comercial

- Billing automático, planos, limites, legal, suporte e primeiros clientes pagantes
