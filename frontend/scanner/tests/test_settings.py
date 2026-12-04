import importlib
import os
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase


def load_settings(**env):
    """Importa config.settings con un entorno controlado."""
    import config.settings as module

    with mock.patch.dict(os.environ, env, clear=False):
        return importlib.reload(module)


class SettingsTests(SimpleTestCase):
    def tearDown(self):
        load_settings()  # restaura el módulo con el entorno normal

    def test_vercel_requires_secret_key(self):
        env = {"VERCEL": "1"}
        with mock.patch.dict(os.environ, env, clear=False):
            os.environ.pop("DJANGO_SECRET_KEY", None)
            import config.settings as module

            with self.assertRaises(ImproperlyConfigured):
                importlib.reload(module)

    def test_api_base_url_trailing_slash_is_removed(self):
        module = load_settings(API_BASE_URL="https://api.example.com/")
        self.assertEqual(module.API_BASE_URL, "https://api.example.com")

    def test_vercel_domains_are_allowed(self):
        module = load_settings(DJANGO_SECRET_KEY="x")
        self.assertIn(".vercel.app", module.ALLOWED_HOSTS)

    def test_extra_hosts_from_env(self):
        module = load_settings(DJANGO_ALLOWED_HOSTS="mi-dominio.com, otro.com")
        self.assertIn("mi-dominio.com", module.ALLOWED_HOSTS)
        self.assertIn("otro.com", module.ALLOWED_HOSTS)

    def test_no_database_configured(self):
        self.assertEqual(load_settings().DATABASES, {})

    def test_wsgi_exposes_app_for_vercel(self):
        from config import wsgi

        self.assertTrue(callable(wsgi.app))
        self.assertIs(wsgi.app, wsgi.application)