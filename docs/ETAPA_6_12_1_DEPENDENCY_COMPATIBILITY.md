# ETAPA 6.12.1 — Dependências e compatibilidade

## Dependência criptográfica

O pacote adiciona `cryptography>=46,<50` e usa exclusivamente a API pública
`cryptography.hazmat.primitives.ciphers.aead.AESGCM`.

AES-GCM fornece confidencialidade e integridade. O código usa chave de 32
bytes, nonce aleatório de 12 bytes e nunca reutiliza intencionalmente um nonce.

## SQLAlchemy e concorrência

A rotação usa:

- consulta com `SELECT ... FOR UPDATE` quando suportada;
- `expected_version` obrigatório;
- incremento da versão dentro da transação;
- rollback em conflito.

SQLite ignora o lock de linha, mas os testes validam a semântica de versão. A
homologação PostgreSQL deverá validar o lock real.

## Alembic

A revisão é curta (`0006_marketplace_oauth`) para caber na coluna padrão de
`alembic_version`. A migration é idempotente quanto à criação: quando uma
tabela já existe, ela valida as colunas obrigatórias e não tenta reconstruí-la.

## Compatibilidade retroativa

- todos os modelos anteriores permanecem importados;
- o migration runner reconhece e atualiza `0005_marketplace_connectors`;
- bases não versionadas com schema completo de 0005 são adotadas em 0005 antes
  do upgrade aditivo;
- schemas parciais da nova etapa são recusados;
- mock connectors e `env://` não dependem de chave criptográfica.

## Limitação conhecida

As dependências históricas do projeto continuam amplamente não fixadas. Esta
etapa fixa somente uma faixa compatível para `cryptography`; a criação de um
lockfile reproduzível permanece uma ação futura do roadmap SaaS.
