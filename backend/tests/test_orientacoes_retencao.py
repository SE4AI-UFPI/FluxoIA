"""Testes do comando de retenção de dados das Orientações."""

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from core.models import OrientacaoConsulta, OrientacaoFeedback, OrientacaoMensagem, OrientacaoNaoEncontrada


def _consulta(sessao: str = 'sessao1') -> OrientacaoConsulta:
    return OrientacaoConsulta.objects.create(
        sessao_id=sessao,
        texto_consulta='como abrir protocolo',
    )


def _envelhecer(consulta: OrientacaoConsulta, dias: int) -> None:
    antigo = timezone.now() - timedelta(days=dias)
    OrientacaoConsulta.objects.filter(pk=consulta.pk).update(criado_em=antigo)


@pytest.mark.django_db
class TestRetencao:
    def test_remove_registros_acima_do_prazo(self):
        antiga = _consulta()
        _envelhecer(antiga, 400)
        OrientacaoMensagem.objects.create(
            consulta=antiga,
            papel='usuario',
            conteudo='como abrir protocolo',
        )
        OrientacaoFeedback.objects.create(consulta=antiga, util=True)
        nao_encontrada = OrientacaoNaoEncontrada.objects.create(
            termo='licenca inexistente',
            termo_normalizado='licenca inexistente',
            resolvido_em=timezone.now() - timedelta(days=400),
        )
        # ``atualizado_em`` é auto_now: envelhecemos explicitamente o registro.
        OrientacaoNaoEncontrada.objects.filter(pk=nao_encontrada.pk).update(
            criado_em=timezone.now() - timedelta(days=400),
            atualizado_em=timezone.now() - timedelta(days=400),
        )
        recente = _consulta('sessao2')

        call_command('limpar_orientacoes', dias=365, stdout=StringIO())

        assert not OrientacaoConsulta.objects.filter(pk=antiga.pk).exists()
        assert OrientacaoConsulta.objects.filter(pk=recente.pk).exists()
        assert OrientacaoMensagem.objects.filter(consulta_id=antiga.pk).count() == 0
        assert OrientacaoNaoEncontrada.objects.count() == 0

    def test_dry_run_nao_remove(self):
        antiga = _consulta()
        _envelhecer(antiga, 400)
        saida = StringIO()

        call_command('limpar_orientacoes', dias=365, dry_run=True, stdout=saida)

        assert OrientacaoConsulta.objects.filter(pk=antiga.pk).exists()
        assert 'dry-run' in saida.getvalue()

    def test_usa_prazo_padrao_das_configuracoes(self, settings):
        settings.ORIENTACOES_RETENCAO_DIAS = 10
        antiga = _consulta()
        _envelhecer(antiga, 30)

        call_command('limpar_orientacoes', stdout=StringIO())

        assert not OrientacaoConsulta.objects.filter(pk=antiga.pk).exists()
