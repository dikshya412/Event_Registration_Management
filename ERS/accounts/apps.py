from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ERS.accounts'

    def ready(self):
        import ERS.accounts.signals
        