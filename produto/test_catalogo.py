import csv
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from PIL import Image

from produto.models import Categoria, Produto, Variacao


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "produto" / "catalogo_estudo.json"
TRANSLATIONS_PATH = ROOT / "produto" / "catalogo_estudo_descricoes_pt.json"
SOURCES_PATH = ROOT / "produto" / "catalogo_estudo_fontes.csv"
MEDIA_ROOT = ROOT / "media"


class CatalogDataIntegrityTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        cls.translations = json.loads(TRANSLATIONS_PATH.read_text(encoding="utf-8"))

    def test_catalog_has_100_unique_complete_products_in_each_category(self):
        items = self.catalog["items"]
        self.assertEqual(len(items), 800)

        for field in ("id", "nome", "sku_origem", "image_local", "image_url", "product_url"):
            values = [item[field] for item in items]
            self.assertEqual(len(set(values)), 800, f"O campo {field} tem duplicatas.")
            self.assertTrue(all(values), f"O campo {field} contém valores vazios.")

        counts = Counter(item["categoria"] for item in items)
        self.assertEqual(len(counts), 8)
        self.assertEqual(set(counts.values()), {100})
        self.assertTrue(all(item["categoria"].strip() for item in items))
        self.assertTrue(all(Decimal(str(item["preco_origem"])) > 0 for item in items))

    def test_all_product_images_exist_and_are_valid(self):
        items = self.catalog["items"]
        paths = [item["image_local"] for item in items]
        self.assertEqual(len(set(paths)), 800)
        image_path_limit = Produto._meta.get_field("imagem").max_length
        self.assertGreaterEqual(image_path_limit, max(map(len, paths)))

        for relative_path in paths:
            path = (MEDIA_ROOT / relative_path).resolve()
            path.relative_to(MEDIA_ROOT.resolve())
            self.assertTrue(path.is_file(), f"Imagem ausente: {relative_path}")
            with Image.open(path) as image:
                image.verify()

    def test_iphone_13_pro_hero_image_shows_the_full_device(self):
        item = next(item for item in self.catalog["items"] if item["id"] == 123)
        self.assertTrue(item["image_url"].endswith("/iphone-13-pro/2.webp"))

        image_path = MEDIA_ROOT / item["image_local"]
        with Image.open(image_path).convert("RGBA") as image:
            visible_bounds = image.getchannel("A").getbbox()

        self.assertIsNotNone(visible_bounds)
        self.assertLess(visible_bounds[3], image.height)

    def test_translations_reference_existing_catalog_items(self):
        catalog_ids = {item["id"] for item in self.catalog["items"]}
        translation_ids = [item["id"] for item in self.translations["items"]]
        self.assertEqual(len(translation_ids), len(set(translation_ids)))
        self.assertEqual(set(translation_ids), catalog_ids)
        translated_names = [item["nome_pt"] for item in self.translations["items"]]
        self.assertEqual(len(set(translated_names)), 800)
        self.assertTrue(
            all(
                item.get("nome_pt") and item.get("descricao_curta") and item.get("descricao_longa")
                for item in self.translations["items"]
            )
        )

    def test_source_registry_covers_all_products_and_license_sources(self):
        with SOURCES_PATH.open(encoding="utf-8-sig", newline="") as source_file:
            rows = list(csv.DictReader(source_file))

        self.assertEqual(len(rows), 800)
        self.assertEqual(len({row["id"] for row in rows}), 800)
        self.assertEqual(sum(row["licenca"] == "CC BY 4.0" for row in rows), 700)


class PopularCatalogoCommandTests(TestCase):
    def test_import_is_idempotent_and_preserves_unrelated_products(self):
        categoria_manual = Categoria.objects.create(nome="Categoria manual de teste")
        produto_manual = Produto.objects.create(
            nome="Produto manual",
            categoria=categoria_manual,
            descricao_curta="Registro que deve permanecer.",
            descricao_longa="Registro fora do catálogo importado.",
            slug="vitrine-manual",
            preco_marketing=Decimal("10.00"),
            preco_marketing_promocional=Decimal("0.00"),
        )

        first_item = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))["items"][0]
        product_id = first_item["id"]
        produto_legado = Produto.objects.create(
            nome="Cadastro importado anteriormente",
            descricao_curta="Será atualizado em lugar de ser excluído.",
            descricao_longa="Registro do mesmo item com slug antigo.",
            slug=f"vitrine-real-{product_id}-slug-antigo",
            preco_marketing=Decimal("20.00"),
            preco_marketing_promocional=Decimal("0.00"),
        )
        id_legado = produto_legado.pk

        call_command("popular_catalogo", verbosity=0)
        primeira_rodada_ids = set(
            Produto.objects.filter(slug__startswith="vitrine-real-").values_list("pk", flat=True)
        )
        self.assertEqual(Produto.objects.filter(slug__startswith="vitrine-real-").count(), 800)
        self.assertEqual(Produto.objects.filter(pk=id_legado).count(), 1)
        self.assertEqual(Produto.objects.get(pk=produto_manual.pk).slug, "vitrine-manual")
        self.assertTrue(Categoria.objects.filter(pk=categoria_manual.pk).exists())

        catalog_products = list(Produto.objects.filter(slug__startswith="vitrine-real-").select_related("categoria"))
        limite_slug = Produto._meta.get_field("slug").max_length
        self.assertTrue(all(len(produto.slug) <= limite_slug for produto in catalog_products))
        self.assertEqual({produto.imagem.name for produto in catalog_products}, {
            item["image_local"] for item in json.loads(CATALOG_PATH.read_text(encoding="utf-8"))["items"]
        })
        for categoria in Categoria.objects.exclude(nome="Categoria manual de teste"):
            response = self.client.get(reverse("produto:lista"), {"categoria": categoria.slug})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context["paginator"].count, 100)
            self.assertEqual(len(response.context["produtos"]), 100)
        for produto in catalog_products:
            self.assertTrue(produto.nome)
            self.assertTrue(produto.categoria)
            self.assertTrue(produto.descricao_curta)
            self.assertIn("Fonte do cadastro:", produto.descricao_longa)
            self.assertIn("Fonte da foto:", produto.descricao_longa)
            self.assertGreater(produto.preco_marketing, Decimal("0.00"))
            self.assertEqual(Variacao.objects.filter(produto=produto).count(), 1)

        call_command("popular_catalogo", verbosity=0)
        segunda_rodada_ids = set(
            Produto.objects.filter(slug__startswith="vitrine-real-").values_list("pk", flat=True)
        )

        self.assertEqual(primeira_rodada_ids, segunda_rodada_ids)
        self.assertEqual(Produto.objects.filter(slug__startswith="vitrine-real-").count(), 800)
        self.assertEqual(Produto.objects.get(pk=produto_manual.pk).nome, "Produto manual")
        self.assertEqual(Produto.objects.filter(pk=id_legado).count(), 1)
        self.assertEqual(Variacao.objects.filter(produto_id__in=primeira_rodada_ids).count(), 800)
