# Runbook de backup e restauração

## Backup aprovado

Use `scripts/backup_database.ps1`. Ele:

- cria dump custom;
- valida que o arquivo não está vazio;
- copia para `backups`;
- calcula SHA-256;
- valida o catálogo com `pg_restore -l`;
- não exclui backups anteriores.

## Validação

Use `scripts/validate_backup.ps1 -BackupPath <arquivo>`.

## Restauração

Restauração nunca deve ocorrer automaticamente no banco principal.

Procedimento obrigatório:

1. declarar incidente;
2. obter aprovação humana;
3. criar um banco de validação separado;
4. restaurar o dump nesse banco isolado;
5. validar schema, contagens e integridade;
6. elaborar plano de troca ou recuperação;
7. obter nova aprovação antes de afetar produção.

Não usar comandos de restauração no banco principal sem plano e aprovação formal.
