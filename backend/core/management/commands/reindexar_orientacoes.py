from django.core.management.base import BaseCommand

from core.models import Processo
from core.services.orientacoes import indexador


class Command(BaseCommand):
    """Reconstrói o índice do corpus oficial de Orientações.

    Deve ser executado após publicar um processo e periodicamente (cron/timer),
    para refletir mudanças de status como "em revisão".
    """

    help = 'Indexa os processos publicados usados pelo assistente de Orientações.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--processo',
            dest='processo',
            help='Código do processo a reindexar (padrão: todos os publicados).',
        )

    def handle(self, *args, **options):
        codigo = options.get('processo')

        if codigo:
            processo = Processo.objects.filter(codigo=codigo).first()
            if processo is None:
                self.stderr.write(self.style.ERROR(f'Processo {codigo} não encontrado.'))
                return
            processos = [processo]
        else:
            processos = None

        resumo = indexador.reindexar(processos=processos)

        self.stdout.write(
            self.style.SUCCESS(
                'Indexação concluída: {indexados} processo(s) — {criados} novo(s), '
                '{atualizados} atualizado(s), {em_revisao} em revisão, '
                '{ignorados} ignorado(s), {removidos} registro(s) removido(s).'.format(**resumo)
            )
        )
