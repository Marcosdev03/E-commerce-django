from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from perfil.models import Perfil

from .forms import EnderecoForm
from .models import Endereco


User = get_user_model()


def dados_endereco(**alteracoes):
    dados = {
        'cep': '12345-678',
        'rua': 'Rua das Flores',
        'numero': '42',
        'complemento': 'Apto 3',
        'bairro': 'Centro',
        'cidade': 'São Paulo',
        'estado': 'SP',
    }
    dados.update(alteracoes)
    return dados


class EnderecoFormTests(TestCase):
    def test_form_normaliza_cep_com_hifen(self):
        form = EnderecoForm(dados_endereco())

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['cep'], '12345678')

    def test_form_rejeita_letras_no_cep_em_vez_de_remove_las(self):
        form = EnderecoForm(dados_endereco(cep='abc12345678'))

        self.assertFalse(form.is_valid())
        self.assertIn('cep', form.errors)

    def test_model_rejeita_cep_com_quantidade_diferente_de_oito_digitos(self):
        usuario = User.objects.create_user(username='cliente', password='senha-segura-123')
        perfil = Perfil.objects.create(usuario=usuario)

        for cep in ('1234567', '123456789'):
            with self.subTest(cep=cep):
                endereco = Endereco(
                    perfil=perfil,
                    cep=cep,
                    rua='Rua das Flores',
                    numero='42',
                    bairro='Centro',
                    cidade='São Paulo',
                    estado='SP',
                )
                with self.assertRaises(ValidationError):
                    endereco.full_clean()


class EnderecoCrudTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='cliente', password='senha-segura-123'
        )
        self.client.force_login(self.usuario)

    def test_criar_endereco_cria_perfil_ausente_e_normaliza_cep(self):
        self.assertFalse(Perfil.objects.filter(usuario=self.usuario).exists())

        response = self.client.post(reverse('endereco:novo'), dados_endereco())

        self.assertRedirects(response, reverse('perfil:atualizar'))
        perfil = Perfil.objects.get(usuario=self.usuario)
        endereco = Endereco.objects.get(perfil=perfil)
        self.assertEqual(endereco.cep, '12345678')

    def test_criar_endereco_invalido_nao_persiste_registro(self):
        response = self.client.post(
            reverse('endereco:novo'), dados_endereco(cep='1234x678')
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('cep', response.context['form'].errors)
        self.assertEqual(Endereco.objects.count(), 0)

    def test_usuario_edita_e_exclui_endereco_proprio(self):
        perfil = Perfil.objects.create(usuario=self.usuario)
        endereco = Endereco.objects.create(
            perfil=perfil,
            cep='12345678',
            rua='Rua antiga',
            numero='10',
            bairro='Centro',
            cidade='São Paulo',
            estado='SP',
        )

        editar = reverse('endereco:editar', args=[endereco.pk])
        response = self.client.post(editar, dados_endereco(rua='Rua atualizada'))

        self.assertRedirects(response, reverse('perfil:atualizar'))
        endereco.refresh_from_db()
        self.assertEqual(endereco.rua, 'Rua atualizada')
        self.assertEqual(endereco.cep, '12345678')

        excluir = reverse('endereco:excluir', args=[endereco.pk])
        self.assertEqual(self.client.get(excluir).status_code, 200)
        self.assertTrue(Endereco.objects.filter(pk=endereco.pk).exists())

        response = self.client.post(excluir)

        self.assertRedirects(response, reverse('perfil:atualizar'))
        self.assertFalse(Endereco.objects.filter(pk=endereco.pk).exists())

    def test_edicao_invalida_preserva_endereco_original(self):
        perfil = Perfil.objects.create(usuario=self.usuario)
        endereco = Endereco.objects.create(
            perfil=perfil,
            cep='12345678',
            rua='Rua original',
            numero='10',
            bairro='Centro',
            cidade='São Paulo',
            estado='SP',
        )

        response = self.client.post(
            reverse('endereco:editar', args=[endereco.pk]),
            dados_endereco(cep='123456789', rua='Rua alterada'),
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('cep', response.context['form'].errors)
        endereco.refresh_from_db()
        self.assertEqual(endereco.rua, 'Rua original')
        self.assertEqual(endereco.cep, '12345678')

    def test_usuario_nao_pode_ver_editar_ou_excluir_endereco_alheio(self):
        outra = User.objects.create_user(username='outra', password='senha-segura-123')
        perfil_alheio = Perfil.objects.create(usuario=outra)
        endereco = Endereco.objects.create(
            perfil=perfil_alheio,
            cep='87654321',
            rua='Rua privada',
            numero='99',
            bairro='Centro',
            cidade='São Paulo',
            estado='SP',
        )

        editar = reverse('endereco:editar', args=[endereco.pk])
        excluir = reverse('endereco:excluir', args=[endereco.pk])
        self.assertEqual(self.client.get(editar).status_code, 404)
        self.assertEqual(self.client.post(editar, dados_endereco()).status_code, 404)
        self.assertEqual(self.client.get(excluir).status_code, 404)
        self.assertEqual(self.client.post(excluir).status_code, 404)

        endereco.refresh_from_db()
        self.assertEqual(endereco.rua, 'Rua privada')
        self.assertTrue(Endereco.objects.filter(pk=endereco.pk).exists())

    def test_rotas_de_endereco_exigem_login(self):
        self.client.logout()

        for url in (
            reverse('endereco:novo'),
            reverse('endereco:editar', args=[1]),
            reverse('endereco:excluir', args=[1]),
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse('perfil:login'), response.url)
