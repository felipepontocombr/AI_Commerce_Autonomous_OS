# Modelo de segurança

## Controles existentes

- credenciais de connector por referência;
- rejeição de segredo bruto em settings;
- auditoria de ingestão e sincronização;
- idempotência de workflows e eventos;
- dead letters e retries controlados.

## Lacunas bloqueadoras para clientes

- autenticação;
- sessões;
- autorização;
- multitenancy;
- proteção CSRF quando aplicável;
- gestão de secrets real;
- políticas de senha;
- rate limit de login;
- logs de segurança;
- revisão de dependências;
- HTTPS e headers de segurança.

## Regras permanentes

- nunca registrar tokens completos;
- nunca incluir `.env` em pacotes;
- nunca persistir segredo bruto;
- mascarar identificadores sensíveis;
- princípio do menor privilégio;
- rotação e revogação de credenciais;
- auditoria com usuário e organização.
