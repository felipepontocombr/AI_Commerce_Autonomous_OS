# APPLY NOTES — ETAPA 6.13.3

Este pacote é incremental sobre o estado após a ETAPA 6.13.2 e o Dropship Autopilot Brain.

## Substituição de arquivos
Copie apenas os caminhos presentes no pacote para a raiz do projeto. Preserve integralmente `.env`, `.git`, `backups` e arquivos adicionais existentes.

## NÃO aplicar migration automaticamente
O migration runner continua com safe default `0006_marketplace_oauth`. A nova migration `0009_invitations_org_switching` é opt-in e não deve ser selecionada sem backup verificado e homologação prévia de 0007/0008.

## Flags novas
Adicione ao `.env` somente quando for homologar o recurso:

```env
SAAS_INVITATION_TTL_HOURS=72
SAAS_INVITATION_MANUAL_DELIVERY_ENABLED=false
```

`SAAS_INVITATION_MANUAL_DELIVERY_ENABLED=false` evita que o token bruto de convite seja retornado pela API enquanto não existir um canal de entrega homologado. Para beta assistido, pode ser habilitado explicitamente após revisão.

## Ordem segura futura de homologação
1. confirmar `alembic_version`;
2. backup custom PostgreSQL + SHA-256 + `pg_restore -l`;
3. confirmar 0007 e 0008;
4. selecionar explicitamente `AI_COMMERCE_MIGRATION_TARGET=0009_invitations_org_switching`;
5. rebuild apenas do backend;
6. confirmar as duas novas tabelas;
7. executar testes;
8. manter manual delivery desligado inicialmente;
9. testar convite em conta de homologação;
10. só então habilitar tenancy/convites para beta.

Nenhum passo acima foi executado no ambiente real do usuário.
