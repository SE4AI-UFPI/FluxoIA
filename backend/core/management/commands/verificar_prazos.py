from django.core.management.base import BaseCommand

from core.services import prazo_service


class Command(BaseCommand):
    """Notifica responsáveis sobre demandas com prazo próximo ou vencido.

    Deve ser agendado (cron/systemd timer) uma vez por dia.
    """

    help = 'Cria notificações de prazos próximos do vencimento e vencidos.'

    def handle(self, *args, **options):
        criadas = prazo_service.notificar_alertas_de_prazo()
        self.stdout.write(self.style.SUCCESS(f'{criadas} notificação(ões) de prazo criada(s).'))
