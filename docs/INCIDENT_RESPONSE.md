# Resposta a incidentes

## Classificação

- SEV-1: perda ou vazamento de dados, indisponibilidade total, acesso entre clientes
- SEV-2: workflow crítico indisponível, duplicação financeira ou publicação incorreta
- SEV-3: degradação parcial, connector ou worker com falha
- SEV-4: warning ou problema cosmético

## Procedimento

1. interromper ações dependentes;
2. preservar logs e evidências;
3. não apagar registros;
4. registrar data, impacto e ambiente;
5. desativar feature flag ou worker, quando seguro e autorizado;
6. criar backup antes de correção no banco;
7. corrigir minimamente;
8. adicionar teste de regressão;
9. homologar em staging;
10. documentar causa raiz e prevenção.
