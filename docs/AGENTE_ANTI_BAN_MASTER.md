# AGENTE ANTI-BAN MASTER

## Objetivo

Adicionar ao subsistema existente de agentes uma especialização de remediação de compliance para textos de SKUs destinados a Mercado Livre, Shopee, Amazon BR e TikTok Shop.

O nome operacional é **Anti-Ban Master**, mas a função técnica é reduzir risco de política por meio de diagnóstico e reescrita conservadora. O agente não deve ser usado para ocultar infrações ou burlar moderação.

## Regras internas configuradas

1. Remover promessas/superlativos de risco como `melhor`, `cura`, `garante` e `nº1`.
2. Remover `original` e `genuíno` quando não houver declaração explícita de comprovação de autenticidade.
3. Trabalhar com título de até 80 caracteres e buscar a faixa de 60–80 somente quando os dados fornecidos permitirem, sem inventar atributos para preencher tamanho.
4. Estruturar a descrição em ficha técnica, benefícios informados, como usar e conteúdo da embalagem.
5. Registrar no plano de ação que imagens precisam de validação separada para marca d'água, logo de outro marketplace e excesso de texto.

## Regra de segurança

O agente **não garante aprovação** em nenhum marketplace. Políticas mudam e podem variar por categoria, conta, país, produto, evidências e contexto. A saída é uma remediação preventiva baseada nas regras internas configuradas e deve passar pela validação de política vigente antes da publicação.

O agente não inventa:

- marca;
- nota fiscal;
- autenticidade;
- benefícios;
- certificações;
- modo de uso;
- conteúdo da embalagem.

Quando um dado não existir no SKU original, a saída informa que ele não foi fornecido.

## Endpoint

`POST /agents/anti-ban/rewrite`

### Entrada

```json
{
  "marketplace": "Mercado Livre",
  "categoria": "Casa e Cozinha",
  "sku_original": "SKU-001",
  "titulo": "Título original",
  "descricao": "Descrição original",
  "palavras_chave": ["palavra 1", "palavra 2"],
  "motivo_queda_aviso": null,
  "marca": null,
  "comprovante_autenticidade": false
}
```

Os campos `marca` e `comprovante_autenticidade` são opcionais e existem para evitar que o agente invente informações necessárias à análise.

### Saída

```json
{
  "diagnostico": "",
  "nivel_risco": "VERDE | AMARELO | VERMELHO",
  "plano_acao": ["", "", ""],
  "titulo_novo": "",
  "descricao_nova": "",
  "bullet_points": ["", "", "", "", ""]
}
```

## Escopo desta integração

Esta etapa registra e disponibiliza o agente por endpoint próprio. Ela **não altera automaticamente** o pipeline de publicação, o Compliance Engine existente, OAuth, connectors, banco, migrations ou workers.

A integração automática entre Listing -> Anti-Ban -> Compliance -> Security deve ser tratada em checkpoint separado porque muda o comportamento operacional do workflow.
