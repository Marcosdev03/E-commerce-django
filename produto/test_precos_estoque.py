from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from produto.models import Categoria, Produto, Variacao
from utils.urls import formata_preco


class ConsistenciaDePrecoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        categoria = Categoria.objects.create(nome="Preços de estudo")
        cls.produto = Produto.objects.create(
            nome="Produto com desconto de trinta por cento",
            categoria=categoria,
            descricao_curta="Item para validar a apresentação do desconto.",
            descricao_longa="Descrição para teste de preços.",
            slug="produto-desconto-trinta",
            preco_marketing=Decimal("100.00"),
            preco_marketing_promocional=Decimal("70.00"),
        )
        cls.variacao = Variacao.objects.create(
            produto=cls.produto,
            nome="Unidade",
            preco=100.00,
            preco_promocional=70.00,
            estoque=4,
        )

    def test_formatacao_de_preco_preserva_dois_centavos_e_milhar(self):
        self.assertEqual(formata_preco(Decimal("1234.50")), "R$ 1.234,50")

    def test_badge_da_grade_reflete_o_desconto_real(self):
        response = self.client.get(reverse("produto:lista"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "30% OFF")
        self.assertContains(response, "no Pix")
        self.assertContains(response, "sem juros")
        self.assertContains(response, "Frete grátis")
        self.assertIn('class="offer-current-price">R$ 70<sup>00</sup>', response.content.decode())

    def test_badge_da_pagina_de_produto_reflete_o_desconto_real(self):
        response = self.client.get(
            reverse("produto:detalhe", kwargs={"slug": self.produto.slug})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "30% DE ESTUDO")
        self.assertContains(response, "Redução demonstrativa de 30%.")

    def test_variacao_nao_pode_anunciar_promocao_acima_do_preco_base(self):
        self.variacao.preco_promocional = 110.00
        self.variacao.save(update_fields=["preco_promocional"])

        response = self.client.post(
            reverse("carrinho_de_compras:adicionaraocarrinho"),
            {"vid": str(self.variacao.pk)},
            follow=True,
        )

        self.assertNotIn(str(self.variacao.pk), self.client.session.get("carrinho", {}))
        self.assertContains(response, "O preço dessa variação está inválido.")

    def test_promocao_igual_ao_preco_base_nao_e_exibida_como_desconto(self):
        self.variacao.preco_promocional = 100.00
        self.variacao.save(update_fields=["preco_promocional"])

        response = self.client.post(
            reverse("carrinho_de_compras:adicionaraocarrinho"),
            {"vid": str(self.variacao.pk)},
        )

        linha = self.client.session["carrinho"][str(self.variacao.pk)]
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(linha["preco_unitario_promocional"])
        self.assertIsNone(linha["preco_quantitativo_promocional"])
