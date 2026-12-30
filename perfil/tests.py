from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from endereco.models import Endereco
from pedido.models import Pedido
from .models import Perfil


User = get_user_model()


class CadastroPerfilTests(TestCase):
    def setUp(self):
        self.url = reverse('perfil:perfil')
        self.dados = {
            'first_name': 'Marcos',
            'last_name': 'Silva',
            'username': 'marcos',
            'email': 'marcos@example.com',
            'password': 'senha-segura-123',
            'password2': 'senha-segura-123',
            'data_nascimento': '',
            'cpf': '',
            'telefone': '',
        }

    def test_cadastro_cria_usuario_com_senha_hash_e_perfil(self):
        response = self.client.post(self.url, self.dados)

        self.assertRedirects(response, reverse('perfil:login'))
        usuario = User.objects.get(username='marcos')
        self.assertTrue(usuario.check_password('senha-segura-123'))
        self.assertNotEqual(usuario.password, 'senha-segura-123')
        self.assertTrue(Perfil.objects.filter(usuario=usuario).exists())

    def test_cadastro_invalido_nao_persiste_usuario_ou_perfil(self):
        dados = {**self.dados, 'password2': 'senha-diferente'}

        response = self.client.post(self.url, dados)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username='marcos').count(), 0)
        self.assertEqual(Perfil.objects.count(), 0)
        self.assertIn('password2', response.context['user_form'].errors)

    def test_falha_ao_salvar_perfil_reverte_criacao_do_usuario(self):
        with patch.object(Perfil, 'save', side_effect=RuntimeError('falha de banco')):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url, self.dados)

        self.assertFalse(User.objects.filter(username='marcos').exists())
        self.assertEqual(Perfil.objects.count(), 0)


class AutenticacaoPerfilTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='cliente', password='senha-segura-123', email='cliente@example.com'
        )

    def test_login_valido_cria_sessao_e_redireciona_para_loja(self):
        response = self.client.post(
            reverse('perfil:login'),
            {'username': 'cliente', 'password': 'senha-segura-123'},
        )

        self.assertRedirects(response, reverse('produto:lista'))
        self.assertEqual(str(self.client.session['_auth_user_id']), str(self.usuario.pk))

    def test_login_invalido_nao_cria_sessao(self):
        response = self.client.post(
            reverse('perfil:login'),
            {'username': 'cliente', 'password': 'senha-incorreta'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_post_remove_sessao(self):
        self.client.force_login(self.usuario)

        response = self.client.post(reverse('perfil:logout'))

        self.assertRedirects(response, reverse('produto:lista'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_perfil_exige_login_sem_criar_perfil_para_visitante(self):
        response = self.client.get(reverse('perfil:atualizar'))

        self.assertRedirects(
            response,
            f"{reverse('perfil:login')}?next={reverse('perfil:atualizar')}",
        )
        self.assertFalse(Perfil.objects.filter(usuario=self.usuario).exists())


class AtualizacaoPerfilTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='cliente', password='senha-segura-123', first_name='Nome original'
        )
        self.perfil = Perfil.objects.create(usuario=self.usuario)
        self.client.force_login(self.usuario)
        self.dados = {
            'first_name': 'Nome novo',
            'last_name': 'Sobrenome',
            'username': 'cliente',
            'email': 'novo@example.com',
            'data_nascimento': '',
            'cpf': '',
            'telefone': '11999998888',
        }

    def test_atualiza_dados_do_usuario_e_perfil(self):
        response = self.client.post(reverse('perfil:atualizar'), self.dados)

        self.assertRedirects(response, reverse('perfil:atualizar'))
        self.usuario.refresh_from_db()
        self.perfil.refresh_from_db()
        self.assertEqual(self.usuario.first_name, 'Nome novo')
        self.assertEqual(self.usuario.email, 'novo@example.com')
        self.assertEqual(self.perfil.telefone, '11999998888')

    def test_cpf_invalido_impede_salvar_dados_parciais(self):
        dados = {**self.dados, 'cpf': '111.111.111-11'}

        response = self.client.post(reverse('perfil:atualizar'), dados)

        self.assertEqual(response.status_code, 200)
        self.usuario.refresh_from_db()
        self.perfil.refresh_from_db()
        self.assertEqual(self.usuario.first_name, 'Nome original')
        self.assertIsNone(self.perfil.cpf)
        self.assertIn('cpf', response.context['perfil_form'].errors)

    def test_falha_ao_salvar_perfil_reverte_atualizacao_do_usuario(self):
        with patch.object(Perfil, 'save', side_effect=RuntimeError('falha de banco')):
            with self.assertRaises(RuntimeError):
                self.client.post(reverse('perfil:atualizar'), self.dados)

        self.usuario.refresh_from_db()
        self.perfil.refresh_from_db()
        self.assertEqual(self.usuario.first_name, 'Nome original')
        self.assertIsNone(self.perfil.telefone)

    def test_pagina_mostra_somente_pedidos_e_enderecos_do_usuario_logado(self):
        outro_usuario = User.objects.create_user(username='outra', password='senha-segura-123')
        outro_perfil = Perfil.objects.create(usuario=outro_usuario)
        pedido_proprio = Pedido.objects.create(usuario=self.usuario, total=100, status='C')
        pedido_alheio = Pedido.objects.create(usuario=outro_usuario, total=200, status='C')
        endereco_proprio = Endereco.objects.create(
            perfil=self.perfil,
            cep='12345678', rua='Rua Um', numero='10', bairro='Centro',
            cidade='São Paulo', estado='SP',
        )
        endereco_alheio = Endereco.objects.create(
            perfil=outro_perfil,
            cep='87654321', rua='Rua Dois', numero='20', bairro='Centro',
            cidade='São Paulo', estado='SP',
        )

        response = self.client.get(reverse('perfil:atualizar'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['pedidos']), [pedido_proprio])
        self.assertEqual(list(response.context['enderecos']), [endereco_proprio])
        self.assertNotIn(pedido_alheio, response.context['pedidos'])
        self.assertNotIn(endereco_alheio, response.context['enderecos'])
