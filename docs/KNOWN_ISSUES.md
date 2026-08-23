# Problemas conhecidos

## Abertos

| ID | Severidade | Situação | Próxima ação |
|---|---|---|---|
| KI-001 | alta | etapas recentes ainda não protegidas por commit/tag | atualizar snapshot Git, revisar secrets e criar checkpoint aprovado |
| KI-003 | alta | não existe autenticação | implementar antes de clientes externos |
| KI-004 | alta | não existe isolamento multitenant | implementar antes de múltiplos clientes |
| KI-005 | alta | connectors reais ainda são stubs/adapters simulados | concluir um marketplace real |
| KI-006 | média | frontend inexistente | registrar ADR e construir uma fatia vertical |
| KI-007 | média | dependências sem versões exatas | criar lockfile após teste de compatibilidade |
| KI-008 | média | `database/schema.sql` não representa o schema Alembic atual | marcar como legado ou gerar documentação nova |
| KI-009 | baixa | uso de `datetime.utcnow()` gera warnings no Python 3.12 | corrigir em etapa específica com teste |
| KI-010 | alta | antigos prompts de continuidade são contraditórios | usar Prompt Mestre V3 e snapshots canônicos; preservar histórico |
| KI-011 | alta | arquivo `.env` apareceu no arquivo de projeto analisado | excluir de pacotes futuros e verificar histórico Git |
| KI-012 | média | staging, CI/CD e observabilidade inexistentes | implementar antes do beta externo |
| KI-013 | alta | não há backup confirmado após a homologação 6.11.1 | criar e validar novo dump custom sem apagar os anteriores |

## Resolvidos

| ID | Resultado | Evidência |
|---|---|---|
| KI-002 | 6.11.1 aplicada, 30 testes aprovados e retry homologado no PostgreSQL real | `docs/ETAPA_6_11_1_HOMOLOGATION_EVIDENCE.md` |
| KI-014 | seleção ampla de artefatos de homologação poderia confundir contexto e relatório | convenção em `docs/CONTINUITY_ARTIFACT_NAMING.md` e helper dedicado |
