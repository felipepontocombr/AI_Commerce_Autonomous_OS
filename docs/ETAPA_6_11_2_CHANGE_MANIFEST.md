# Manifesto de mudanças — ETAPA 6.11.2 R2

Todos os arquivos são aditivos e ficam na raiz documental, em `docs`, `continuity` ou `scripts`.

## Atualizações principais

- estado oficial atualizado para 6.11.1 homologada;
- 30 testes registrados como aprovados;
- contagens PostgreSQL pós-homologação incorporadas;
- evidência de retry estável adicionada em Markdown e JSON;
- próxima ação alterada para aplicação da fundação e backup pós-6.11.1;
- problema KI-002 marcado como resolvido;
- convenção de nomes e helper de seleção segura adicionados;
- Prompt Mestre V3 recebe checkpoint canônico atualizado.

## Nenhuma alteração em

- backend;
- migrations;
- modelos;
- banco;
- Docker Compose;
- `.env`;
- worker;
- credenciais.

## Arquivos novos nesta revisão

- `docs/ETAPA_6_11_1_HOMOLOGATION_EVIDENCE.md`
- `docs/CONTINUITY_ARTIFACT_NAMING.md`
- `continuity/HOMOLOGATION_6_11_1.json`
- `scripts/get_latest_continuity_context.ps1`
