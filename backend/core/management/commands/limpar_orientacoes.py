from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import OrientacaoConsulta, OrientacaoNaoEncontrada


class Command(BaseCommand):
    """Aplica a política de retenção das consultas públicas de Orientações."""

    help = 'Remove consultas, mensagens e registros de não encontrados acima do prazo de retenção.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dias',
            type=int,
            default=None,
            help='Dias de retenção (padrão: ORIENTACOES_RETENCAO_DIAS).',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Apenas informa quantos registros seriam removidos.',
        )

    def handle(self, *args, **options):
        dias = options.get('dias') or int(getattr(settings, 'ORIENTACOES_RETENCAO_DIAS', 365))
        limite = timezone.now() - timedelta(days=dias)

        consultas = OrientacaoConsulta.objects.filter(criado_em__lt=limite)
        nao_encontradas = OrientacaoNaoEncontrada.objects.filter(
            atualizado_em__lt=limite,
            resolvido_em__isnull=False,
        )

        total_consultas = consultas.count()
        total_nao_encontradas = nao_encontradas.count()

        if options.get('dry_run'):
            self.stdout.write(
                f'[dry-run] {total_consultas} consulta(s) e {total_nao_encontradas} '
                f'registro(s) de não encontrados seriam removidos (retenção de {dias} dias).'
            )
            return

        consultas.delete()
        nao_encontradas.delete()

        self.stdout.write(
            self.style.SUCCESS(
                f'Retenção aplicada ({dias} dias): {total_consultas} consulta(s) de orientação '
                f'e {total_nao_encontradas} registro(s) de não encontrados removidos.'
            )
        )
