"""Histórico imutável de auditoria do processo ao longo do fluxo de aprovação."""

from __future__ import annotations

from core.models import HistoricoProcesso, Processo, TipoEventoProcesso, User


def registrar(
    *,
    processo: Processo,
    tipo: str,
    descricao: str,
    autor: User | None = None,
    metadados: dict | None = None,
) -> HistoricoProcesso:
    """Acrescenta um evento ao histórico do processo, preservando autor e perfil."""
    return HistoricoProcesso.objects.create(
        processo=processo,
        tipo=tipo,
        descricao=descricao,
        autor=autor if autor and autor.pk else None,
        autor_nome=getattr(autor, 'nome', '') or '',
        autor_papel=getattr(autor, 'papel', '') or '',
        metadados=metadados or {},
    )


def registrar_criacao(*, processo: Processo, autor: User, atribuido: User | None) -> None:
    registrar(
        processo=processo,
        tipo=TipoEventoProcesso.CRIACAO,
        descricao=f'Demanda "{processo.nome}" criada por {autor.nome}.',
        autor=autor,
        metadados={'setor': processo.setor},
    )
    if atribuido is not None:
        registrar_atribuicao(processo=processo, autor=autor, atribuido=atribuido)


def registrar_atribuicao(*, processo: Processo, autor: User, atribuido: User) -> None:
    registrar(
        processo=processo,
        tipo=TipoEventoProcesso.ATRIBUICAO,
        descricao=f'{atribuido.nome} ({atribuido.email}) designado como responsável.',
        autor=autor,
        metadados={'responsavel_id': str(atribuido.pk), 'responsavel_email': atribuido.email},
    )
