from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from produto.models import Categoria, Produto


class NavegacaoLojaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tecnologia = Categoria.objects.create(nome="Tecnologia")
        cls.casa = Categoria.objects.create(nome="Casa e Cozinha")
        cls.produto_tecnologia = Produto.objects.create(
            nome="Fone de estudo",
            categoria=cls.tecnologia,
            descricao_curta="Fone de demonstração.",
            descricao_longa="Descrição para validar o filtro da categoria.",
            preco_marketing=Decimal("129.90"),
        )
        cls.produto_casa = Produto.objects.create(
            nome="Panela de estudo",
            categoria=cls.casa,
            descricao_curta="Panela de demonstração.",
            descricao_longa="Descrição para validar o filtro da categoria.",
            preco_marketing=Decimal("89.90"),
        )

    def test_nav_has_named_search_and_keyboard_operable_category_button(self):
        response = self.client.get(reverse("produto:lista"))
        html = response.content.decode()

        self.assertContains(response, 'aria-label="Navegação principal"')
        self.assertContains(response, 'role="search" aria-label="Buscar produtos no catálogo"')
        self.assertContains(response, 'type="search" name="q"')
        self.assertContains(response, 'aria-label="Buscar produtos"')
        self.assertContains(response, 'type="button" id="navbarDropdown"')
        self.assertContains(response, "100 produtos por categoria")
        self.assertContains(response, 'aria-controls="categoryNavigationMenu"')
        self.assertContains(response, 'id="categoryNavigationMenu" aria-labelledby="navbarDropdown"')
        self.assertNotIn('href="#" id="navbarDropdown"', html)

    def test_category_menu_links_filter_to_their_real_category(self):
        response = self.client.get(reverse("produto:lista"))

        self.assertContains(response, f'?categoria={self.tecnologia.slug}')
        self.assertContains(response, f'?categoria={self.casa.slug}')

        tecnologia_response = self.client.get(
            reverse("produto:lista"), {"categoria": self.tecnologia.slug}
        )
        casa_response = self.client.get(
            reverse("produto:lista"), {"categoria": self.casa.slug}
        )

        self.assertEqual(tecnologia_response.status_code, 200)
        self.assertContains(tecnologia_response, self.produto_tecnologia.nome)
        self.assertNotContains(tecnologia_response, self.produto_casa.nome)
        self.assertEqual(casa_response.status_code, 200)
        self.assertContains(casa_response, self.produto_casa.nome)
        self.assertNotContains(casa_response, self.produto_tecnologia.nome)

    def test_search_uses_get_query_and_keeps_the_current_term_visible(self):
        response = self.client.get(reverse("produto:lista"), {"q": "fone"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'method="get"')
        self.assertContains(response, 'name="q" value="fone"')
        self.assertContains(response, self.produto_tecnologia.nome)
        self.assertNotContains(response, self.produto_casa.nome)

    def test_home_and_product_detail_named_routes_resolve(self):
        home_url = reverse("produto:lista")
        detail_url = reverse(
            "produto:detalhe", kwargs={"slug": self.produto_tecnologia.slug}
        )

        self.assertEqual(self.client.get(home_url).status_code, 200)
        detail_response = self.client.get(detail_url)
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, self.produto_tecnologia.nome)
