# Deploy e Manutenção

## Publicação na VPS

O deploy existente é acionado por push no branch `producao` e usa as credenciais e o caminho configurados nos secrets do GitHub Actions (`VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY` e `VPS_PROJECT_PATH`).

O workflow atualiza o checkout existente da VPS, reconstrói o container, aplica as migrações e executa `python manage.py popular_catalogo` dentro do Compose antes de iniciar o serviço. A carga é idempotente: mantém 800 produtos, com 100 por categoria, e atualiza os registros sem substituir o arquivo de banco persistente da VPS. As fotos locais do catálogo são versionadas em `media/` e acompanham o checkout.

O `.env` e `db.sqlite3` ficam fora do Git. O `.env` da VPS precisa manter `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` e as demais configurações de produção. O volume `.:/app` do Compose mantém o banco SQLite e os arquivos da aplicação no diretório do projeto da VPS.

## Qualidade e testes

Antes de publicar, rode:

```bash
python manage.py test
```

Depois do deploy, o workflow verifica a resposta HTTP de `https://lojatech.store`.

## Referências internas

- Diagnostico de rotas: `DOCUMENTACAO_ERRO_URLS.md`
- Documento principal: `README.MD`
- Indice desta pasta: `docs/index.md`
