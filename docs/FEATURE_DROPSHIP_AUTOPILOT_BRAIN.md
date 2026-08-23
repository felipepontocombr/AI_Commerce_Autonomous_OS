# FEATURE — DROPSHIP AUTOPILOT BRAIN

## Objetivo

Adicionar um orquestrador de preparação de produto para linhas importadas da planilha TrazPraCa sem substituir os motores existentes.

Fluxo:

TrazPraCa row -> Product Intelligence -> fiscal/logistics validation -> marketplace copy -> marketplace anti-ban agents -> image prompts -> UGC orchestrator input -> compliance summary.

## Segurança de dados

O agente não inventa NCM, CEST, peso, dimensões, marca ou garantia. Valores ausentes permanecem pendentes e impedem `PRONTO_PARA_CADASTRO` quando forem bloqueadores.

`modelo` pode ser sugerido a partir de token alfanumérico presente no nome do produto, mas é marcado como `sugerido_do_nome`.

As 13 tags são candidatos SEO derivados dos fatos recebidos. Não são apresentadas como ranking de volume de busca sem uma fonte externa validada.

## Endpoint

`POST /agents/dropship-autopilot/prepare`

## Reuso arquitetural

- ProductIntelligenceService
- MercadoLivreAntiBanAgent
- ShopeeAntiBanAgent
- AmazonBrasilAntiBanAgent
- TikTokShopAntiBanAgent
- Orquestrador UGC (como destino do pacote de vídeo)

O agente não publica produtos, não ativa connectors, não grava banco e não altera OAuth.
