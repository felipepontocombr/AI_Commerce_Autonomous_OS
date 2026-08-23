# ETAPA 6.12.1 — Test Report

## Ambiente de preparação

- Python: ambiente local de geração do pacote;
- SQLAlchemy: 2.0.50;
- Alembic: 1.18.4;
- cryptography: 46.0.4;
- banco dos testes automatizados: SQLite temporário por teste.

## Resultado

```text
Ran 46 tests
OK
```

## Cobertura nova

- criação do schema completo em `0006`;
- upgrade de `0005` sem perda de conta de connector;
- idempotência do migration runner;
- criação e resolução de segredo textual;
- bundle JSON criptografado;
- ausência de plaintext no registro;
- metadata sem ciphertext e nonce;
- nonce aleatório;
- rotação versionada;
- rejeição de versão obsoleta;
- exclusão lógica e bloqueio da resolução;
- detecção de ciphertext adulterado;
- proteção contra troca de ciphertext entre referências;
- erro explícito quando uma chave histórica não está disponível;
- referência duplicada;
- formato `secret://` inválido;
- key ring carregado do ambiente;
- rejeição de chave com tamanho inválido;
- compatibilidade de `CredentialReferenceResolver` com `secret://` e `env://`;
- regressão completa das 30 verificações anteriores.

## Validações adicionais

- `compileall`: aprovado;
- integridade do ZIP: será validada pelo manifesto do pacote;
- nenhum token, chave mestra ou `.env` real incluído.

## Ainda não executado

- build Docker no Windows do usuário;
- migration no PostgreSQL real;
- testes dentro do container reconstruído;
- rotação concorrente real no PostgreSQL;
- homologação de secret store com chave efêmera no ambiente do usuário.

Esses itens pertencem aos checkpoints posteriores e não devem ser inferidos a
partir dos testes locais.
