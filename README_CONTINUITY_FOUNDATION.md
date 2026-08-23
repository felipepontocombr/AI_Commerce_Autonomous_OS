# AI Commerce — Fundação de Continuidade 6.11.2 R2

Este pacote é **aditivo** e não contém migration nem alteração de runtime.

## Conteúdo

- documentação de continuidade, operação, produto e segurança;
- snapshots legíveis por máquina em `continuity`;
- scripts PowerShell de diagnóstico, backup, validação e contexto;
- Prompt Mestre V3 atualizado com o checkpoint homologado;
- evidência consolidada da ETAPA 6.11.1;
- convenção segura para separar arquivos de contexto, relatórios e encerramentos.

## Estado registrado

- última etapa homologada: **6.11.1 — Stable Connector Retry**;
- migration: `0005_marketplace_connectors`;
- API: `0.1.5`;
- suíte completa: **30 testes, OK, exit code 0**;
- retry idêntico: `DUPLICATE` com payload hash estável;
- performance criativa do evento: **1**;
- dead letters da conta: **0**;
- conta mock final: `DISABLED`;
- `connector_worker`: inativo;
- backup pós-6.11.1: **ainda não confirmado**.

## Limites desta entrega

A aplicação deste pacote não deve reconstruir containers, executar migration, alterar `.env`, iniciar worker ou escrever no banco.

Leia primeiro `continuity/CONTEXT_INDEX.json` e `docs/APLICACAO_SEGURA_ETAPA_6_11_2.md`.
