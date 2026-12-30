from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from endereco.models import Endereco
from perfil.models import Perfil

from .models import ItemPedido, Pedido


class PedidoCheckoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='comprador', password='senha-teste')
        self.profile = Perfil.objects.create(usuario=self.user)
        self.endereco = Endereco.objects.create(
            perfil=self.profile,
            cep='12345678',
            rua='Rua Teste',
            numero='10',
            bairro='Centro',
            cidade='São Paulo',
            estado='SP',
        )
        self.client.force_login(self.user)

    def _definir_carrinho(self):
        sessao = self.client.session
        sessao['carrinho'] = {
            '7': {
                'produto_id': 11,
                'produto_nome': 'Produto de estudo',
                'variacao_nome': 'Azul',
                'variacao_id': 7,
                'preco_unitario': 50.0,
                'preco_unitario_promocional': 40.0,
                'preco_quantitativo': 100.0,
                'preco_quantitativo_promocional': 80.0,
                'quantidade': 2,
                'imagem': 'produto_imagens/produto.webp',
            },
        }
        sessao.save()

    def _criar_checkout(self):
        self._definir_carrinho()
        resposta = self.client.get(reverse('pedido:pagar'))
        self.assertEqual(resposta.status_code, 200)
        return resposta.context['pedido']

    def test_checkout_cria_snapshot_e_reutiliza_rascunho_na_repeticao(self):
        resposta = self.client.get(reverse('pedido:pagar'))
        self.assertRedirects(resposta, reverse('carrinho_de_compras:carrinho'))

        self._definir_carrinho()
        resposta = self.client.get(reverse('pedido:pagar'))
        self.assertEqual(resposta.status_code, 200)
        pedido = resposta.context['pedido']
        item = pedido.itempedido_set.get()

        self.assertAlmostEqual(pedido.total, 80.0)
        self.assertEqual(item.produto, 'Produto de estudo')
        self.assertEqual(item.quantidade, 2)
        self.assertAlmostEqual(item.preco, 50.0)
        self.assertAlmostEqual(item.preco_promocional, 40.0)
        self.assertAlmostEqual(item.total, 80.0)
        self.assertContains(resposta, 'R$ 80,00')

        segunda_resposta = self.client.get(reverse('pedido:pagar'))
        self.assertEqual(segunda_resposta.status_code, 200)
        self.assertEqual(segunda_resposta.context['pedido'].pk, pedido.pk)
        self.assertEqual(Pedido.objects.filter(usuario=self.user).count(), 1)

    def test_confirmacao_e_idempotente_em_reenvio(self):
        pedido = self._criar_checkout()
        url = reverse('pedido:fechar-pedido', kwargs={'pedido_id': pedido.pk})

        primeira = self.client.post(url)
        pedido.refresh_from_db()
        self.assertEqual(primeira.status_code, 302)
        self.assertEqual(pedido.status, 'P')

        segunda = self.client.post(url)
        pedido.refresh_from_db()
        self.assertEqual(segunda.status_code, 302)
        self.assertEqual(pedido.status, 'P')
        self.assertEqual(pedido.itempedido_set.count(), 1)
        self.assertNotIn('carrinho', self.client.session)

    def test_pedido_rascunho_so_pode_ser_enviado_pela_sessao_que_o_criou(self):
        pedido = self._criar_checkout()
        sessao = self.client.session
        del sessao['pedido_id']
        sessao.save()

        resposta = self.client.post(
            reverse('pedido:fechar-pedido', kwargs={'pedido_id': pedido.pk})
        )

        pedido.refresh_from_db()
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(pedido.status, 'C')
        self.assertIn('carrinho', self.client.session)

    def test_usuario_nao_pode_ver_ou_enviar_pedido_de_outra_conta(self):
        outro = User.objects.create_user(username='outro', password='senha-teste')
        pedido = Pedido.objects.create(usuario=outro, total=80, status='C')
        ItemPedido.objects.create(
            pedido=pedido,
            produto='Produto de outro usuário',
            produto_id=99,
            preco=40,
            quantidade=2,
            imagem='',
        )

        detalhe = self.client.get(
            reverse('pedido:detalhe', kwargs={'pedido_id': pedido.pk})
        )
        envio = self.client.post(
            reverse('pedido:fechar-pedido', kwargs={'pedido_id': pedido.pk})
        )

        pedido.refresh_from_db()
        self.assertEqual(detalhe.status_code, 404)
        self.assertEqual(envio.status_code, 404)
        self.assertEqual(pedido.status, 'C')

    def test_detalhe_nao_exibe_botao_de_finalizacao_para_pedido_pendente(self):
        pedido = Pedido.objects.create(usuario=self.user, total=80, status='P')
        resposta = self.client.get(
            reverse('pedido:detalhe', kwargs={'pedido_id': pedido.pk})
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertNotContains(resposta, 'Finalizar compra')
        self.assertNotContains(resposta, 'Enviar pedido')
