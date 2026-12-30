"""Importa o catálogo local de estudo com fotografias de produtos."""

import json
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify
from PIL import Image, UnidentifiedImageError

from produto.models import Categoria, Produto, Variacao

PRODUCTS_PER_CATEGORY = 100
EXPECTED_CATEGORIES = (
    "Automóveis e Motos",
    "Beleza e Perfumaria",
    "Casa e Cozinha",
    "Casa e Decoração",
    "Esporte e Lazer",
    "Mercearia",
    "Moda e Acessórios",
    "Tecnologia",
)


class Command(BaseCommand):
    help = "Carrega 800 itens de estudo: 100 por categoria, com fotos locais e preços demonstrativos."

    @transaction.atomic
    def handle(self, *args, **options):
        raiz = Path(__file__).resolve().parents[3]
        media_root = (raiz / "media").resolve()
        catalogo_path = raiz / "produto" / "catalogo_estudo.json"
        textos_path = raiz / "produto" / "catalogo_estudo_descricoes_pt.json"
        if not catalogo_path.exists():
            raise CommandError(f"Arquivo de catálogo não encontrado: {catalogo_path}")

        try:
            catalogo = json.loads(catalogo_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as erro:
            raise CommandError(f"Não foi possível ler o catálogo: {erro}") from erro

        if not isinstance(catalogo, dict):
            raise CommandError("O arquivo de catálogo precisa conter um objeto JSON.")
        itens = catalogo.get("items", [])
        if not isinstance(itens, list):
            raise CommandError("A propriedade 'items' do catálogo precisa ser uma lista.")
        contagem_categorias = Counter(
            item.get("categoria") for item in itens if isinstance(item, dict)
        )
        if len(itens) != PRODUCTS_PER_CATEGORY * len(EXPECTED_CATEGORIES):
            raise CommandError(
                "O catálogo precisa ter exatamente 800 itens (100 em cada categoria); "
                f"encontrei {len(itens)}."
            )
        if set(contagem_categorias) != set(EXPECTED_CATEGORIES) or any(
            contagem_categorias.get(categoria) != PRODUCTS_PER_CATEGORY
            for categoria in EXPECTED_CATEGORIES
        ):
            raise CommandError(
                "O catálogo precisa conter exatamente 100 itens em cada uma das 8 categorias; "
                f"distribuição encontrada: {dict(contagem_categorias)}."
            )

        textos = {}
        if textos_path.exists():
            try:
                traducoes = json.loads(textos_path.read_text(encoding="utf-8"))
                traducoes_itens = traducoes.get("items", [])
            except (OSError, json.JSONDecodeError, AttributeError) as erro:
                raise CommandError(f"Não foi possível ler as descrições em português: {erro}") from erro
            if not isinstance(traducoes_itens, list):
                raise CommandError("A propriedade 'items' das descrições precisa ser uma lista.")
            if any(not isinstance(item, dict) or item.get("id") is None for item in traducoes_itens):
                raise CommandError("Cada descrição precisa ser um objeto com ID.")
            ids_textos = [str(item["id"]) for item in traducoes_itens]
            if len(ids_textos) != len(set(ids_textos)):
                raise CommandError("As descrições precisam ter um ID único para cada item.")
            textos = {str(item["id"]): item for item in traducoes_itens}

        preparados = []
        ids_catalogo = set()
        slugs_catalogo = set()
        posicoes_categoria = defaultdict(int)
        for indice, item in enumerate(itens, 1):
            if not isinstance(item, dict):
                raise CommandError(f"O item {indice} do catálogo precisa ser um objeto JSON.")

            campos_obrigatorios = (
                "id", "nome", "categoria", "preco_origem", "image_local", "image_url", "product_url"
            )
            ausentes = [
                campo for campo in campos_obrigatorios
                if item.get(campo) is None or item.get(campo) == ""
            ]
            if ausentes:
                raise CommandError(f"O item {indice} não tem os campos obrigatórios: {', '.join(ausentes)}.")

            item_id = item["id"]
            if isinstance(item_id, bool) or not isinstance(item_id, int) or item_id <= 0:
                raise CommandError(f"O item {indice} precisa ter um ID inteiro positivo.")
            if item_id in ids_catalogo:
                raise CommandError(f"O ID {item_id} aparece mais de uma vez no catálogo.")
            ids_catalogo.add(item_id)

            nome_original = item["nome"]
            categoria_nome = item["categoria"]
            posicoes_categoria[categoria_nome] += 1
            indice_categoria = posicoes_categoria[categoria_nome]
            image_local = item["image_local"]
            if not all(isinstance(valor, str) and valor.strip() for valor in (nome_original, categoria_nome, image_local)):
                raise CommandError(f"O item {item_id} tem nome, categoria ou caminho de imagem inválido.")

            try:
                preco_origem = Decimal(str(item["preco_origem"]))
            except (InvalidOperation, TypeError, ValueError) as erro:
                raise CommandError(f"Preço de origem inválido no item {item_id}.") from erro
            if not preco_origem.is_finite() or preco_origem <= 0:
                raise CommandError(f"Preço de origem deve ser positivo no item {item_id}.")

            caminho_relativo = Path(image_local)
            imagem = (media_root / caminho_relativo).resolve()
            try:
                imagem.relative_to(media_root)
            except ValueError as erro:
                raise CommandError(f"Caminho de imagem fora da pasta media no item {item_id}.") from erro
            if not imagem.is_file():
                raise CommandError(f"Imagem local ausente para {nome_original}: {imagem}")
            try:
                with Image.open(imagem) as arquivo_imagem:
                    arquivo_imagem.verify()
            except (OSError, UnidentifiedImageError, ValueError) as erro:
                raise CommandError(f"Imagem local inválida para {nome_original}: {imagem}") from erro

            texto = textos.get(str(item_id), {})
            nome = texto.get("nome_pt") or nome_original
            prefixo_slug = f"vitrine-real-{item_id}-"
            limite_slug = Produto._meta.get_field("slug").max_length
            slug = prefixo_slug + slugify(nome)[: limite_slug - len(prefixo_slug)]
            if slug in slugs_catalogo:
                raise CommandError(f"O slug '{slug}' se repete no catálogo.")
            slugs_catalogo.add(slug)
            descricao_curta = texto.get("descricao_curta") or (
                f"{nome}: confira os detalhes e a foto do produto na vitrine de estudo."
            )
            descricao_longa = texto.get("descricao_longa") or (
                f"{nome} faz parte da categoria {categoria_nome}. "
                "Confira a foto do item e use este cadastro para avaliar a apresentação da loja."
            )

            # O valor de origem serve apenas como base para um preço de estudo. A
            # conversão abaixo não é uma cotação cambial nem uma pesquisa de mercado.
            preco_base = preco_origem * Decimal("5.50")
            preco = (preco_base / Decimal("10")).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP
            ) * Decimal("10") - Decimal("0.10")
            preco = max(preco, Decimal("19.90")).quantize(Decimal("0.01"))
            promocional = (
                (preco * Decimal("0.90")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                if indice_categoria % 5 == 0
                else Decimal("0.00")
            )
            detalhes = (
                f"{descricao_longa}\n\n"
                f"Preço de demonstração em reais, calculado para estudo local. "
                "Não representa preço atual de mercado. Estoque e avaliação também são dados de estudo.\n\n"
                f"Fonte do cadastro: {item['product_url']}\n"
                f"Fonte da foto: {item['image_url']}"
            )
            preparados.append((item, slug, nome, descricao_curta, detalhes, preco, promocional))

        criados = 0
        atualizados = 0
        for indice, (item, slug, nome, descricao_curta, detalhes, preco, promocional) in enumerate(
            preparados, 1
        ):
            categoria, _ = Categoria.objects.get_or_create(nome=item["categoria"])
            defaults = {
                "nome": nome,
                "categoria": categoria,
                "descricao_curta": descricao_curta[:255],
                "descricao_longa": detalhes,
                "imagem": item["image_local"],
                "preco_marketing": preco,
                "preco_marketing_promocional": promocional,
                "tipo": "V",
            }
            # Reutiliza o produto mesmo quando uma tradução mudou seu slug. O
            # prefixo inclui o ID e um hífen para não confundir, por exemplo, 12
            # com 123. Assim os IDs referenciados por pedidos antigos continuam válidos.
            produto = Produto.objects.filter(slug=slug).first()
            if produto is None:
                prefixo_legado = f"vitrine-real-{item['id']}-"
                candidatos = list(Produto.objects.filter(slug__startswith=prefixo_legado)[:2])
                if len(candidatos) > 1:
                    raise CommandError(
                        f"Há mais de um produto associado ao ID {item['id']}; resolva a duplicidade antes da carga."
                    )
                produto = candidatos[0] if candidatos else None

            if produto is None:
                produto = Produto.objects.create(slug=slug, **defaults)
                criado = True
            else:
                produto.slug = slug
                for campo, valor in defaults.items():
                    setattr(produto, campo, valor)
                produto.save()
                criado = False
            criados += int(criado)
            atualizados += int(not criado)
            Variacao.objects.update_or_create(
                produto=produto,
                nome="Unidade",
                defaults={
                    "preco": float(preco),
                    "preco_promocional": float(promocional),
                    "estoque": 8 + (item["id"] * 13) % 42,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Catálogo de estudo pronto: {len(preparados)} produtos em 8 categorias, "
                "com 100 em cada uma e fotos locais; "
                f"{criados} criados, {atualizados} atualizados."
            )
        )
