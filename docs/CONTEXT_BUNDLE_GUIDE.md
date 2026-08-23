# Guia do pacote de contexto

Para iniciar uma nova conversa, anexar:

1. `docs/PROMPT_MESTRE_CONTINUIDADE_AI_COMMERCE_V3.md`;
2. `docs/PROJECT_STATE.md`;
3. `docs/ETAPA_6_11_1_HOMOLOGATION_EVIDENCE.md`;
4. `docs/NEXT_SAFE_ACTION.md`;
5. `docs/EXECUTION_HISTORY.md`;
6. `continuity/PROJECT_STATE.json`;
7. `continuity/HOMOLOGATION_6_11_1.json`;
8. `continuity/DATABASE_SNAPSHOT.json`;
9. `continuity/DOCKER_SNAPSHOT.txt`;
10. `continuity/GIT_SNAPSHOT.txt`;
11. `continuity/LAST_TEST_RUN.txt`;
12. último log e pacote da etapa.

O script `create_context_bundle.ps1` automatiza a criação de um ZIP sem secrets.

Ao localizar contextos em `backups`, siga `docs/CONTINUITY_ARTIFACT_NAMING.md`; não use wildcard amplo que também capture relatórios.
