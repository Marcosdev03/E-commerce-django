# Deploy e Manutenção

## Publicação na VPS

O deploy existente é acionado por push no branch `producao` e usa as credenciais e o caminho configurados nos secrets do GitHub Actions (`VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY` e `VPS_PROJECT_PATH`).

O workflow atualiza o checkout existente da VPS, reconstrói o container, sincroniza as fotos versionadas para o volume `media_data`, inicia os serviços, aplica as migrações e executa `python manage.py popular_catalogo` dentro do Compose. A carga é idempotente: mantém 800 produtos, com 100 por categoria, e atualiza os registros sem substituir o banco persistente da VPS.

O `.env` fica fora do Git e mantém `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, as credenciais do PostgreSQL e `TRUST_PROXY_SSL_HEADER=True` para o HTTPS encaminhado pelo Nginx. O Compose mantém o banco no volume nomeado `postgres_data` e as fotos em `media_data`; `docker compose down` preserva esses volumes. As imagens versionadas em `media/` são incluídas na carga do catálogo e copiadas para o volume persistente.

O Nginx serve os arquivos de mídia pelo volume `e-commerce-django_media_data`. A regra está em `deploy/nginx/lojatech-media.conf` e precisa ficar incluída dentro do servidor HTTPS para `lojatech.store`. No host, `/var/lib/docker` deve permitir somente travessia pelo grupo `www-data` (`root:www-data`, modo `710`) para o Nginx abrir os arquivos do volume sem poder listar esse diretório.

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
