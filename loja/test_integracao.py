from decimal import Decimal

from django.contrib.staticfiles import finders
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from produto.models import Categoria, Produto


class StorefrontIntegrationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.categories = [
            Categoria.objects.create(nome=f"Categoria integrada {index}")
            for index in range(2)
        ]
        cls.products = []
        for index in range(12):
            category = cls.categories[index % len(cls.categories)]
            cls.products.append(
                Produto.objects.create(
                    nome=f"Item integração {index:02}",
                    categoria=category,
                    descricao_curta="Item criado para validar a integração da vitrine.",
                    descricao_longa="Descrição completa de teste.",
                    slug=f"item-integracao-{index:02}",
                    preco_marketing=Decimal("149.90"),
                )
            )

    def test_search_and_category_filters_keep_their_state_through_pagination(self):
        category = self.categories[0]
        response = self.client.get(reverse("produto:lista"), {"categoria": category.slug})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["paginator"].count, 6)
        self.assertContains(response, f"?categoria={category.slug}")
        self.assertContains(response, "aria-label=\"Filtrar por categoria\"")
        self.assertNotContains(response, "TUDO PARA SUA")

        search = self.client.get(reverse("produto:lista"), {"q": "Item integração 03"})
        self.assertEqual(search.status_code, 200)
        self.assertEqual(search.context["paginator"].count, 1)
        self.assertContains(search, "Resultados para “Item integração 03”")

    def test_empty_search_and_unknown_category_render_recovery_state(self):
        for parameters in ({"q": "sem correspondência"}, {"categoria": "nao-existe"}):
            with self.subTest(parameters=parameters):
                response = self.client.get(reverse("produto:lista"), parameters)

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Nenhum achado por aqui")
                self.assertContains(response, "Ver a vitrine")

    def test_page_two_keeps_search_parameter(self):
        # The storefront paginates in batches of 100 so every category can
        # show its complete 100-product study catalog on the first page.
        for index in range(12, 202):
            Produto.objects.create(
                nome=f"Item extra {index:02}",
                categoria=self.categories[0],
                descricao_curta="Descrição curta.",
                descricao_longa="Descrição completa.",
                slug=f"item-extra-{index:02}",
                preco_marketing=Decimal("99.90"),
            )

        response = self.client.get(reverse("produto:lista"), {"q": "Item", "page": 2})

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("?page=1", html)
        self.assertIn("?page=3", html)
        self.assertGreaterEqual(html.count("q=Item"), 2)

    def test_detail_without_photo_category_or_variations_still_renders(self):
        product = Produto.objects.create(
            nome="Produto sem categoria e foto",
            descricao_curta="Descrição sem mídia para teste.",
            descricao_longa="Detalhes sem mídia.",
            slug="produto-sem-categoria-e-foto-integracao",
            preco_marketing=Decimal("59.90"),
        )

        response = self.client.get(
            reverse("produto:detalhe", kwargs={"slug": product.slug})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Produto sem categoria e foto")
        self.assertContains(response, "detail-fallback")
        self.assertContains(response, "Adicionar à sacola")

    def test_custom_static_assets_referenced_by_the_homepage_exist(self):
        response = self.client.get(reverse("produto:lista"))

        self.assertEqual(response.status_code, 200)
        for asset in (
            "assets/custom/css/style.css",
            "assets/custom/js/scripts.js",
        ):
            with self.subTest(asset=asset):
                self.assertIsNotNone(finders.find(asset), f"Static asset is missing: {asset}")
                self.assertContains(response, asset)
        html = response.content.decode()
        self.assertRegex(html, r"style\.css\?v=[^\"\s]+")
        self.assertRegex(html, r"scripts\.js\?v=[^\"\s]+")


class StorefrontQueryGrowthTests(TestCase):
    def test_home_query_count_does_not_grow_with_more_product_categories(self):
        categories = [
            Categoria.objects.create(nome=f"Categoria N+1 {index}")
            for index in range(2)
        ]
        for index in range(10):
            Produto.objects.create(
                nome=f"Produto N+1 {index:02}",
                categoria=categories[index % 2],
                descricao_curta="Item para orçamento de consulta.",
                descricao_longa="Item para orçamento de consulta.",
                slug=f"produto-n-mais-um-{index:02}",
                preco_marketing=Decimal("79.00"),
            )

        with CaptureQueriesContext(connection) as few_categories:
            self.client.get(reverse("produto:lista"))

        for index in range(2, 8):
            category = Categoria.objects.create(nome=f"Categoria N+1 {index}")
            Produto.objects.create(
                nome=f"Produto extra N+1 {index:02}",
                categoria=category,
                descricao_curta="Item para orçamento de consulta.",
                descricao_longa="Item para orçamento de consulta.",
                slug=f"produto-extra-n-mais-um-{index:02}",
                preco_marketing=Decimal("79.00"),
            )

        with CaptureQueriesContext(connection) as many_categories:
            self.client.get(reverse("produto:lista"))

        self.assertLessEqual(
            len(many_categories),
            len(few_categories) + 1,
            "Adding six categories caused per-category queries on the home page.",
        )
