"""Regras de prazo das demandas atribuídas aos usuários operacionais."""

from __future__ import annotations

from datetime import date

from django.utils import timezone

from core.models import Notificacao, Processo, StatusProcesso
from core.services import notificacao_service

# Janela em dias para considerar uma demanda próxima do vencimento.
DIAS_ALERTA_PRAZO = 2

STATUS_ENCERRADOS = frozenset(
    {
        StatusProcesso.AGUARDANDO_VALIDACAO,
        StatusProcesso.APROVADO,
        StatusProcesso.PUBLICADO,
        StatusProcesso.EXCLUIDO,
    }
)

PRAZO_VENCIDO = 'vencido'
PRAZO_PROXIMO = 'proximo'
PRAZO_NO_PRAZO = 'no_prazo'
SEM_PRAZO = 'sem_prazo'


def classificar_prazo(prazo: date | None, hoje: date | None = None) -> str:
    """Classifica o prazo de uma demanda: vencido, próximo, no prazo ou sem prazo."""
    if prazo is None:
        return SEM_PRAZO

    referencia = hoje or timezone.localdate()
    dias_restantes = (prazo - referencia).days

    if dias_restantes < 0:
        return PRAZO_VENCIDO
    if dias_restantes <= DIAS_ALERTA_PRAZO:
        return PRAZO_PROXIMO
    return PRAZO_NO_PRAZO


def demandas_em_andamento(usuario) -> list[Processo]:
    """Demandas atribuídas ao usuário que ainda exigem execução."""
    return list(
        Processo.objects.filter(responsavel=usuario)
        .exclude(status__in=STATUS_ENCERRADOS)
        .order_by('prazo', '-prioridade')
    )


def _ja_notificado_hoje(*, usuario, processo: Processo, titulo: str) -> bool:
    return Notificacao.objects.filter(
        destinatario=usuario,
        processo=processo,
        titulo=titulo,
        criado_em__date=timezone.localdate(),
    ).exists()


def notificar_alertas_de_prazo(*, usuario=None) -> int:
    """Cria notificações de prazo para as demandas em andamento (idempotente por dia)."""
    processos = (
        Processo.objects.filter(responsavel=usuario)
        if usuario is not None
        else Processo.objects.filter(responsavel__isnull=False)
    ).exclude(status__in=STATUS_ENCERRADOS)

    criadas = 0
    for processo in processos.select_related('responsavel'):
        situacao = classificar_prazo(processo.prazo)
        if situacao not in (PRAZO_VENCIDO, PRAZO_PROXIMO):
            continue

        titulo = 'Prazo vencido' if situacao == PRAZO_VENCIDO else 'Prazo próximo do vencimento'
        if _ja_notificado_hoje(usuario=processo.responsavel, processo=processo, titulo=titulo):
            continue

        prazo_formatado = processo.prazo.strftime('%d/%m/%Y')
        notificacao_service.notificar(
            destinatario=processo.responsavel,
            titulo=titulo,
            mensagem=(
                f'A demanda "{processo.nome}" ({processo.setor}) tem prazo em {prazo_formatado}.'
            ),
            processo=processo,
        )
        criadas += 1

    return criadas
