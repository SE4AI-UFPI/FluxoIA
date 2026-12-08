from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import SinonimoOrientacao

#: Vocabulário inicial observado no atendimento presencial. Pode (e deve) ser
#: ampliado pelo admin sem alterar código.
SINONIMOS_INICIAIS = [
    {
        'termo': 'interdição de via',
        'sinonimos': ['bloqueio de rua', 'fechar rua', 'fechamento de via', 'bloqueio de via'],
        'observacao': 'Obras e eventos que interditam logradouro.',
    },
    {
        'termo': 'licença de demolição',
        'sinonimos': ['demolir casa', 'demolicao', 'derrubar imovel', 'autorizacao para demolir'],
        'observacao': 'Alvará para demolição de edificação.',
    },
    {
        'termo': 'certidão de uso do solo',
        'sinonimos': ['uso e ocupacao do solo', 'certidao de uso', 'zoneamento', 'consulta de uso do solo'],
        'observacao': 'Consulta prévia de compatibilidade urbanística.',
    },
    {
        'termo': 'diretrizes municipais',
        'sinonimos': ['certidao diretrizes', 'diretrizes urbanisticas', 'diretriz de loteamento'],
        'observacao': 'Diretrizes para parcelamento ou construção.',
    },
    {
        'termo': 'demandas administrativas construa facil',
        'sinonimos': ['construa facil', 'construir facil', 'demandas administrativas'],
        'observacao': 'Programa Construa Fácil.',
    },
    {
        'termo': 'manifestacao na ouvidoria',
        'sinonimos': [
            'reclamacao',
            'reclamar',
            'queixa',
            'denuncia',
            'sugestao',
            'elogio',
            'ouvidoria',
        ],
        'observacao': 'Vocabulário usado pelo cidadão para falar de manifestações.',
    },
    {
        'termo': 'protocolo',
        'sinonimos': ['abrir protocolo', 'numero de protocolo', 'registrar pedido'],
        'observacao': 'Abertura e acompanhamento de processo administrativo.',
    },
    {
        'termo': 'alvara de construcao',
        'sinonimos': ['licenca para construir', 'autorizacao de obra', 'alvara de obra'],
        'observacao': 'Licenciamento de edificação nova ou reforma.',
    },
]


class Command(BaseCommand):
    """Popula a tabela de sinônimos usada pelo assistente de Orientações."""

    help = 'Cadastra (de forma idempotente) o vocabulário inicial de sinônimos das Orientações.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--sobrescrever',
            action='store_true',
            help='Atualiza registros existentes com a lista padrão.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        criados = atualizados = mantidos = 0

        for registro in SINONIMOS_INICIAIS:
            existente = SinonimoOrientacao.objects.filter(termo=registro['termo']).first()
            if existente is None:
                SinonimoOrientacao.objects.create(**registro)
                criados += 1
                continue
            if options.get('sobrescrever'):
                existente.sinonimos = registro['sinonimos']
                existente.observacao = registro.get('observacao', '')
                existente.ativo = True
                existente.save(update_fields=['sinonimos', 'observacao', 'ativo', 'atualizado_em'])
                atualizados += 1
            else:
                mantidos += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Sinônimos: {criados} criado(s), {atualizados} atualizado(s), {mantidos} mantido(s).'
            )
        )
