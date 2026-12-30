from django.test import SimpleTestCase
from django.conf import settings
from django.urls import Resolver404, resolve, reverse
from django.views.static import serve


class HealthRouteTest(SimpleTestCase):
    def test_health_endpoint(self):
        response = self.client.get(reverse("health"), secure=not settings.DEBUG)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "healthy"})

    def test_state_changing_routes_reject_get(self):
        self.assertEqual(
            self.client.get(
                reverse("carrinho_de_compras:adicionaraocarrinho"),
                secure=not settings.DEBUG,
            ).status_code,
            405,
        )
        self.assertEqual(
            self.client.get(
                reverse("carrinho_de_compras:remover"),
                secure=not settings.DEBUG,
            ).status_code,
            405,
        )
        self.assertEqual(
            self.client.get(reverse("perfil:logout"), secure=not settings.DEBUG).status_code,
            405,
        )


class MediaRouteSecurityTest(SimpleTestCase):
    def test_local_media_server_is_only_routed_in_debug(self):
        try:
            match = resolve("/media/config-check.png")
        except Resolver404:
            match = None

        local_media_url = not settings.MEDIA_URL.startswith(("http://", "https://"))
        if settings.DEBUG and local_media_url:
            self.assertIsNotNone(match)
            self.assertEqual(match.func, serve)
        else:
            self.assertIsNone(match)
