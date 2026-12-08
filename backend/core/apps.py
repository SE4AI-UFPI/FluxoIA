from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = 'core'

    def ready(self):
        # Registra os system checks do projeto (ver core/checks.py).
        from . import checks  # noqa: F401
