from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from produto.models import Categoria, Produto, Variacao


class CarrinhoTests(TestCase):
    def setUp(self):
        categoria = Categoria.objects.create(nome='Teste')
        produto = Produto.objects.create(
            nome='Produto de teste',
            categoria=categoria,
            descricao_curta='Descrição de teste',
            descricao_longa='Descrição longa de teste',
            preco_marketing=Decimal('12.00'),
            preco_marketing_promocional=Decimal('0.00'),
            slug='produto-de-teste',
        )
        self.variacao = Variacao.objects.create(
            produto=produto,
            nome='Padrão',
            preco=10.10,
            preco_promocional=8.99,
            estoque=3,
        )
        self.url_carrinho = reverse('carrinho_de_compras:carrinho')
        self.url_adicionar = reverse('carrinho_de_compras:adicionaraocarrinho')
        self.url_atualizar = reverse('carrinho_de_compras:atualizar')
        self.url_remover = reverse('carrinho_de_compras:remover')

    def _adicionar(self, variacao=None, referer='http://testserver/', follow=False):
        return self.client.post(
            self.url_adicionar,
            {'vid': str((variacao or self.variacao).pk)},
            HTTP_REFERER=referer,
            follow=follow,
        )

    def _carrinho_da_sessao(self):
        return self.client.session.get('carrinho', {})

    def test_carrinho_vazio_abre_sem_erro(self):
        response = self.client.get(self.url_carrinho)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'O carrinho de compras está vazio.')

    def test_adicionar_variacao_salva_promocao_e_respeita_referer_local(self):
        response = self._adicionar(referer='http://testserver/produto-de-teste/')

        self.assertRedirects(
            response,
            'http://testserver/produto-de-teste/',
            fetch_redirect_response=False,
        )
        linha = self._carrinho_da_sessao()[str(self.variacao.pk)]
        self.assertEqual(linha['quantidade'], 1)
        self.assertEqual(linha['preco_quantitativo'], '10.10')
        self.assertEqual(linha['preco_quantitativo_promocional'], '8.99')

    def test_referer_externo_nao_vira_redirecionamento_aberto(self):
        response = self._adicionar(referer='https://site-malicioso.example/')

        self.assertRedirects(response, reverse('produto:lista'), fetch_redirect_response=False)

    def test_id_de_variacao_invalido_nao_quebra_o_carrinho(self):
        response = self.client.post(
            self.url_adicionar,
            {'vid': 'nao-e-numero'},
            HTTP_REFERER='https://site-malicioso.example/',
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self._carrinho_da_sessao(), {})
        self.assertContains(response, 'Produto não encontrado.')

    def test_adicionar_sem_estoque_nao_cria_linha(self):
        self.variacao.estoque = 0
        self.variacao.save(update_fields=['estoque'])

        self._adicionar()

        self.assertEqual(self._carrinho_da_sessao(), {})

    def test_adicionar_nao_aceita_preco_unitario_invalido(self):
        self.variacao.preco = 0
        self.variacao.save(update_fields=['preco'])

        response = self._adicionar(follow=True)

        self.assertEqual(self._carrinho_da_sessao(), {})
        self.assertContains(response, 'O preço dessa variação está inválido.')

    def test_adicionar_mais_que_estoque_mantem_quantidade_e_nao_confirma_sucesso(self):
        self.variacao.estoque = 1
        self.variacao.save(update_fields=['estoque'])
        self._adicionar()
        response = self._adicionar(follow=True)

        self.assertEqual(self._carrinho_da_sessao()[str(self.variacao.pk)]['quantidade'], 1)
        self.assertContains(response, 'Você já adicionou todo o estoque disponível desse produto.')

    def test_preco_sem_promocao_e_total_do_carrinho_sao_corretos(self):
        self.variacao.preco_promocional = 0
        self.variacao.save(update_fields=['preco_promocional'])
        self._adicionar()
        response = self.client.get(self.url_carrinho)

        linha = self._carrinho_da_sessao()[str(self.variacao.pk)]
        self.assertIsNone(linha['preco_unitario_promocional'])
        self.assertEqual(linha['preco_quantitativo_promocional'], None)
        self.assertContains(response, 'R$ 10,10')

    def test_tela_exibe_controle_editavel_e_rotulo_da_quantidade(self):
        self._adicionar()

        response = self.client.get(self.url_carrinho)

        self.assertContains(response, 'name="quantidade"')
        self.assertContains(response, 'Quantidade de Produto de teste')
        self.assertContains(response, 'max="3"')

    def test_atualizar_quantidade_recalcula_total_promocional_com_centavos(self):
        self._adicionar()
        response = self.client.post(
            self.url_atualizar,
            {'vid': str(self.variacao.pk), 'quantidade': '3'},
        )

        self.assertRedirects(response, self.url_carrinho, fetch_redirect_response=False)
        linha = self._carrinho_da_sessao()[str(self.variacao.pk)]
        self.assertEqual(linha['quantidade'], 3)
        self.assertEqual(linha['preco_quantitativo'], '30.30')
        self.assertEqual(linha['preco_quantitativo_promocional'], '26.97')
        carrinho = self.client.get(self.url_carrinho)
        self.assertContains(carrinho, 'R$ 26,97')

    def test_atualizar_quantidade_limita_ao_estoque(self):
        self._adicionar()
        response = self.client.post(
            self.url_atualizar,
            {'vid': str(self.variacao.pk), 'quantidade': '99'},
            follow=True,
        )

        self.assertEqual(response.redirect_chain[-1][0], self.url_carrinho)
        self.assertEqual(self._carrinho_da_sessao()[str(self.variacao.pk)]['quantidade'], 3)
        self.assertContains(response, 'ajustada para o estoque disponível: 3')

    def test_atualizar_rejeita_quantidade_invalida_sem_alterar_carrinho(self):
        self._adicionar()

        for quantidade in ('0', '-2', 'abc'):
            self.client.post(
                self.url_atualizar,
                {'vid': str(self.variacao.pk), 'quantidade': quantidade},
            )
            self.assertEqual(self._carrinho_da_sessao()[str(self.variacao.pk)]['quantidade'], 1)

    def test_atualizar_so_aceita_post(self):
        response = self.client.get(self.url_atualizar)

        self.assertEqual(response.status_code, 405)

    def test_atualizar_recusa_variacao_que_nao_esta_no_carrinho(self):
        response = self.client.post(
            self.url_atualizar,
            {'vid': str(self.variacao.pk), 'quantidade': '2'},
        )

        self.assertRedirects(response, self.url_carrinho, fetch_redirect_response=False)
        self.assertEqual(self._carrinho_da_sessao(), {})

    def test_remover_so_remove_a_variacao_especificada(self):
        self._adicionar()

        response = self.client.post(self.url_remover, {'vid': str(self.variacao.pk)})

        self.assertRedirects(response, self.url_carrinho, fetch_redirect_response=False)
        self.assertEqual(self._carrinho_da_sessao(), {})

    def test_remover_por_get_nao_altera_carrinho(self):
        self._adicionar()

        response = self.client.get(self.url_remover, {'vid': str(self.variacao.pk)})

        self.assertEqual(response.status_code, 405)
        self.assertIn(str(self.variacao.pk), self._carrinho_da_sessao())
