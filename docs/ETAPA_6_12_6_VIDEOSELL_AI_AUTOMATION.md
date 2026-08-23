# ETAPA 6.12.6 — VideoSell AI Automation

## Objetivo
Adicionar ao subsistema Creative um pipeline assíncrono capaz de receber apenas produto, dor, benefícios e público e produzir um vídeo UGC final de 64 segundos.

## Arquitetura
API FastAPI -> RQ -> Redis -> video_worker -> OpenAI roteiro -> Google Veo 3.1 -> frame de referência da cena 1 -> ElevenLabs -> FFmpeg -> S3.

## Contratos principais
- `gerar_roteiro_8_cenas()` — GPT-4o, Structured Outputs, 8 cenas AIDA, máximo 22 palavras por fala.
- `gerar_8_videos_gemini()` — 8 vídeos de 8s, 9:16, retry por cena; cenas 2-8 recebem a imagem extraída da cena 1 como `reference_images` e também no prompt.
- `juntar_e_renderizar_video()` — cria `lista.txt`, concatena, remove o áudio nativo dos clipes, aplica ElevenLabs + SRT, exporta 64s, envia ao S3 e retorna URL assinada.

## Endpoints
- `POST /agents/ugc-video/auto/jobs`
- `GET /agents/ugc-video/auto/jobs/{job_id}`

## Segurança operacional
- `UGC_VIDEO_AUTOMATION_ENABLED=false` por padrão.
- Redis e `video_worker` estão no profile Compose `video` e não iniciam no `docker compose up` padrão.
- Nenhuma migration.
- Nenhuma alteração no OAuth Mercado Livre.
- `.env` real não faz parte do pacote.
- Resultados de erro da fila não expõem stack trace/segredos pela API.

## Consistência de personagem
O orquestrador manual agora inclui nas cenas 2-8:

`Use como referência esta imagem: [URL_IMAGEM_CENA1]`

No pipeline automático o worker extrai um frame real da cena 1, envia a imagem ao S3 e passa a mesma imagem ao Veo 3.1 como `VideoGenerationReferenceImage(reference_type="asset")` nas cenas 2-8.

## Áudio
Veo 3.1 pode gerar áudio nativo. O pipeline não usa esse áudio no produto final: a concatenação remove as trilhas dos clipes e a renderização aplica a narração ElevenLabs sincronizada em oito blocos de 8 segundos.

## Estado de validação do patch
- `py_compile`: PASS
- testes focados: 12/12 PASS
- suíte completa: 127/127 PASS
- YAML Compose: PASS
- chamadas reais pagas OpenAI/Google/ElevenLabs/S3: NÃO EXECUTADAS
- ativação do worker: NÃO EXECUTADA
