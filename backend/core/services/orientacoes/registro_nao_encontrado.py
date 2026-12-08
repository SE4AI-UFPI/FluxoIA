"""Fila de lacunas: demandas que o corpus oficial ainda não cobre."""

from __future__ import annotations

from django.db.models import F

from ...models import OrientacaoConsulta, OrientacaoNaoEncontrada
from .normalizacao import normalizar

LIMITE_TERMO = 200


def registrar(*, termo: str, consulta: OrientacaoConsulta | None = None) -> OrientacaoNaoEncontrada | None:
    """
    Grava (ou incrementa) o termo não encontrado — sempre já mascarado.

    O mesmo termo volta a ocorrer com frequência quando falta processo publicado
    para aquela demanda; o contador serve de priorização para a gestão.
    """
    termo = (termo or '').strip()[:LIMITE_TERMO]
    normalizado = normalizar(termo)[:LIMITE_TERMO]
    if not normalizado:
        return None

    registro, criado = OrientacaoNaoEncontrada.objects.get_or_create(
        termo_normalizado=normalizado,
        defaults={'termo': termo, 'consulta': consulta, 'ocorrencias': 1},
    )
    if not criado:
        OrientacaoNaoEncontrada.objects.filter(pk=registro.pk).update(
            ocorrencias=F('ocorrencias') + 1,
            termo=termo,
            consulta=consulta or registro.consulta,
        )
        registro.refresh_from_db()

    return registro


def marcar_resolvido(*, termo: str, quando=None) -> int:
    """Marca o termo como atendido (ex.: processo recém-publicado)."""
    from django.utils import timezone

    normalizado = normalizar(termo)[:LIMITE_TERMO]
    if not normalizado:
        return 0
    return OrientacaoNaoEncontrada.objects.filter(
        termo_normalizado=normalizado,
        resolvido_em__isnull=True,
    ).update(resolvido_em=quando or timezone.now())
