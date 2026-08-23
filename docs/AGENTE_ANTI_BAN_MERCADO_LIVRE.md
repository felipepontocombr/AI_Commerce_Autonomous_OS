# AGENTE ANTI-BAN — MERCADO LIVRE

## Objetivo

Especialização do subsistema de Compliance para revisar SKUs destinados ao Mercado Livre antes de publicação ou republicação.

## Endpoint

`POST /agents/anti-ban/mercado-livre/rewrite`

## Entrada

- `sku`
- `titulo`
- `descricao`
- `atributos` (mapa chave/valor)
- `caracteristica` (opcional)
- `compatibilidade` (opcional)
- `atributos_obrigatorios` (opcional; permite receber a lista real da categoria consultada na API do Mercado Livre)

## Saída

- `titulo_novo`
- `descricao_nova`
- `atributos_faltantes`

## Regras internas

- máximo de 60 caracteres no título;
- estrutura conservadora: Marca + produto + característica + Modelo;
- remoção de termos promocionais e alegações de risco definidas pelo perfil;
- remoção de links externos e referências de contato social da descrição;
- descrição inicia com cinco bullets e depois apresenta ficha técnica;
- checklist interno padrão: Marca, Modelo, NCM, Garantia e Cor;
- quando `atributos_obrigatorios` é fornecido, essa lista prevalece sobre o checklist interno, pois atributos exigidos pelo Mercado Livre dependem da categoria;
- não inventar atributos ausentes;
- não inventar compatibilidade;
- não prometer aprovação de anúncio.

## Observação de factualidade

O termo `Original` não é convertido cegamente em `Compatível com`, pois isso poderia alterar a natureza real do produto. A conversão só ocorre quando `compatibilidade` é explicitamente informada. Sem essa informação, a alegação é removida.

## Banco / migration

Nenhuma alteração de banco e nenhuma migration são necessárias para este agente.
