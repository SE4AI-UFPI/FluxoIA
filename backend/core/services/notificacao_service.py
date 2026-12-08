"""Notificações internas e por e-mail do fluxo hierárquico de aprovação."""

from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import send_mail

from core.models import CategoriaNotificacao, ConfiguracaoSistema, Notificacao, Processo, User

logger = logging.getLogger(__name__)


def _email_habilitado() -> bool:
    return ConfiguracaoSistema.carregar().notificacoes_email


def _enviar_email(*, destinatario: User, titulo: str, mensagem: str, processo: Processo | None) -> None:
    if not _email_habilitado() or not destinatario.email:
        return

    configuracao = ConfiguracaoSistema.carregar()
    base = getattr(settings, 'FRONTEND_BASE_URL', 'http://localhost:5173').rstrip('/')
    link = f'{base}/governanca?processo={processo.id}' if processo else base
    corpo = f'Olá, {destinatario.nome}.\n\n{mensagem}\n\nAcesse: {link}\n'

    try:
        send_mail(
            subject=f'[FluxoIA] {titulo}',
            message=corpo,
            from_email=configuracao.email_remetente or settings.DEFAULT_FROM_EMAIL,
            recipient_list=[destinatario.email],
            fail_silently=False,
        )
    except Exception:  # noqa: BLE001 - falha de e-mail não deve interromper o fluxo
        logger.exception('Falha ao enviar e-mail de notificação para %s', destinatario.email)


def notificar(
    *,
    destinatario: User,
    titulo: str,
    mensagem: str,
    processo: Processo | None = None,
    categoria: str = CategoriaNotificacao.FLUXO,
) -> Notificacao:
    """Cria a notificação interna e replica por e-mail conforme configuração."""
    notificacao = Notificacao.objects.create(
        destinatario=destinatario,
        categoria=categoria,
        titulo=titulo[:150],
        mensagem=mensagem,
        processo=processo,
    )
    _enviar_email(destinatario=destinatario, titulo=titulo, mensagem=mensagem, processo=processo)
    return notificacao


def notificar_varios(
    *,
    destinatarios,
    titulo: str,
    mensagem: str,
    processo: Processo | None = None,
) -> list[Notificacao]:
    """Notifica cada destinatário, ignorando duplicados."""
    vistos: set = set()
    criadas: list[Notificacao] = []

    for destinatario in destinatarios:
        if destinatario.pk in vistos:
            continue
        vistos.add(destinatario.pk)
        criadas.append(
            notificar(
                destinatario=destinatario,
                titulo=titulo,
                mensagem=mensagem,
                processo=processo,
            )
        )

    return criadas
