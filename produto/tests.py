from decimal import Decimal

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from produto.models import Categoria, Produto


class StorefrontRenderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Categoria.objects.create(nome="Tecnologia")
        cls.products = []
        for index in range(12):
            cls.products.append(
                Produto.objects.create(
                    nome=f"Produto de Interface {index}",
                    categoria=cls.category,
                    descricao_curta="Descrição de demonstração para validar o cartão.",
                    descricao_longa="Descrição completa de demonstração.",
                    slug=f"vitrine-real-{index}-produto-de-interface",
                    preco_marketing=Decimal("129.90"),
                    preco_marketing_promocional=(
                        Decimal("116.91") if index == 0 else Decimal("0.00")
                    ),
                )
            )

    def test_home_renders_banner_discovery_cards_and_product_rail(self):
        Produto.objects.filter(pk__in=[product.pk for product in self.products[:9]]).update(
            imagem="catalogo-teste/produto.webp"
        )
        response = self.client.get(reverse("produto:lista"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Loja Tech")
        self.assertContains(response, "Buscar produtos, marcas e muito mais")
        self.assertContains(response, "Férias em casa")
        self.assertContains(response, "Próximo destaque")
        self.assertContains(response, "Destaque anterior")
        self.assertContains(response, "Compre seu favorito")
        self.assertContains(response, "DESTAQUE DA VITRINE")
        self.assertContains(response, "Ver próximos destaques")
        self.assertNotContains(response, "Compre por categoria")
        self.assertContains(response, "Mais produtos para explorar")
        self.assertEqual(response.content.count(b'class="hero-product '), 9)
        self.assertEqual(response.content.count(b'data-hero-slide'), 3)
        self.assertEqual(response.content.count(b'data-hero-index='), 3)
        self.assertEqual(response.content.count(b'class="discovery-card'), 6)
        self.assertEqual(response.content.count(b'class="recommendation-card"'), 2)

    def test_category_and_search_pages_hide_home_only_banner(self):
        category_response = self.client.get(
            reverse("produto:lista"), {"categoria": self.category.slug}
        )
        search_response = self.client.get(
            reverse("produto:lista"), {"q": "Produto de Interface 3"}
        )

        self.assertEqual(category_response.status_code, 200)
        self.assertEqual(search_response.status_code, 200)
        self.assertNotContains(category_response, "TUDO PARA SUA")
        self.assertNotContains(search_response, "TUDO PARA SUA")
        self.assertContains(search_response, "Produto de Interface 3")

    def test_detail_labels_demo_values_and_does_not_claim_customer_rating(self):
        product = self.products[0]
        response = self.client.get(
            reverse("produto:detalhe", kwargs={"slug": product.slug})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "PREÇO DE DEMONSTRAÇÃO")
        self.assertContains(response, "DADOS DE ESTUDO")
        self.assertContains(response, "Redução demonstrativa de 10%.")
        self.assertNotContains(response, "★★★★★")

    def test_mobile_menu_has_matching_toggle_target_and_accessible_name(self):
        response = self.client.get(reverse("produto:lista"))

        self.assertContains(response, 'aria-controls="navbarSupportedContent"')
        self.assertContains(response, 'id="navbarSupportedContent"')
        self.assertContains(response, 'aria-label="Abrir menu"')

    def test_discovery_rail_replaces_old_category_tile_grid(self):
        response = self.client.get(reverse("produto:lista"))

        html = response.content.decode()
        self.assertIn('class="home-discovery-strip"', html)
        self.assertIn('data-discovery-rail', html)
        self.assertNotIn('class="shortcut-card"', html)

    def test_discovery_rail_can_scroll_horizontally(self):
        css_path = settings.BASE_DIR / "templates/static/assets/custom/css/style.css"
        css = css_path.read_text(encoding="utf-8")
        self.assertRegex(css, r"\.discovery-rail\s*\{[^}]*overflow-x:\s*auto")
        self.assertIn(".home-discovery-strip { margin-top: 24px; }", css)

    def test_storefront_uses_readable_lato_and_larger_card_text(self):
        css_path = settings.BASE_DIR / "templates/static/assets/custom/css/style.css"
        css = css_path.read_text(encoding="utf-8")

        self.assertIn('font-family: "Lato", Arial, sans-serif;', css)
        self.assertIn("font-size: 16px;", css)
        self.assertIn("body { color: #2b2f36; }", css)
        self.assertIn(".discovery-card h2,", css)
        self.assertIn(".discovery-product-name { min-height: 42px; color: #343434; font-size: 13px;", css)

    def test_home_hero_is_full_width_cycles_colors_and_has_no_product_balloons(self):
        css_path = settings.BASE_DIR / "templates/static/assets/custom/css/style.css"
        css = css_path.read_text(encoding="utf-8")

        self.assertIn("width: 100vw", css)
        self.assertIn("margin-left: calc(50% - 50vw)", css)
        self.assertIn("linear-gradient(108deg, #ffe600", css)
        self.assertIn("linear-gradient(180deg, #7faec5", css)
        self.assertIn("linear-gradient(180deg, #ffe600", css)
        self.assertIn("linear-gradient(180deg, #c29be4", css)
        self.assertIn(".hero-product::before { display: none; }", css)
        self.assertIn("mix-blend-mode: multiply", css)
        self.assertIn(".hero-panel::after { display: none; }", css)

    def test_empty_catalog_renders_recovery_state(self):
        Produto.objects.all().delete()

        response = self.client.get(reverse("produto:lista"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nenhum achado por aqui")
        self.assertContains(response, "Ver a vitrine")
