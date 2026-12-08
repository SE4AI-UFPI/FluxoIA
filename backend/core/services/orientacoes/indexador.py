"""
Indexação do corpus oficial de Orientações.

Regra de negócio (Fase 1):

* Só entram processos que **já foram publicados** (``publicado_em`` preenchido)
  e não estão excluídos.
* A versão usada é sempre a **publicada** — a referenciada pela revisão de
  coordenação que concedeu o aval final ou, na ausência dela, a última versão
  criada até ``publicado_em``.
* Se o processo voltou para modelagem/correção (ou existe versão mais nova), o
  índice é marcado com ``em_revisao=True`` e a resposta sinaliza isso ao
  colaborador, sem trocar a fonte oficial.
"""
from __future__ import annotations

from typing import Any

from django.db import transaction
from django.utils import timezone

from ...models import (
    DecisaoGovernanca,
    EtapaGovernanca,
    IndiceOrientacao,
    Processo,
    StatusProcesso,
    VersaoFluxoBPMN,
)
from .normalizacao import normalizar, tokens_unicos

LIMITE_TERMOS = 600


def processos_do_corpus():
    """Processos elegíveis para o corpus público."""
    return (
        Processo.objects.filter(publicado_em__isnull=False)
        .exclude(status=StatusProcesso.EXCLUIDO)
        .select_related('publicado_por')
    )


def versao_publicada(processo: Processo) -> VersaoFluxoBPMN | None:
    """Versão que efetivamente recebeu o aval final do coordenador."""
    revisao = (
        processo.revisoes_governanca.filter(
            etapa=EtapaGovernanca.COORDENACAO,
            decisao=DecisaoGovernanca.APROVADO,
            versao_bpmn__isnull=False,
        )
        .select_related('versao_bpmn')
        .order_by('-criado_em')
        .first()
    )
    if revisao and revisao.versao_bpmn_id:
        return revisao.versao_bpmn

    versoes = processo.versoes_bpmn.all()
    if processo.publicado_em:
        candidata = versoes.filter(criado_em__lte=processo.publicado_em).order_by('-criado_em').first()
        if candidata:
            return candidata
    return versoes.order_by('-criado_em').first()


def esta_em_revisao(processo: Processo, versao: VersaoFluxoBPMN | None) -> bool:
    """Há trabalho novo em andamento depois da versão publicada?"""
    if processo.status != StatusProcesso.PUBLICADO:
        return True
    if versao is None:
        return False
    return processo.versoes_bpmn.filter(criado_em__gt=versao.criado_em).exists()


def _snapshot_estrutura(estrutura: dict[str, Any]) -> dict[str, Any]:
    """Recorte de ``estrutura_json`` necessário para responder sem consultar rascunhos."""
    if not isinstance(estrutura, dict):
        return {}
    return {
        'resumo_modelo': estrutura.get('resumo_modelo') or '',
        'ficha_tecnica': estrutura.get('ficha_tecnica') or {},
        'raias': estrutura.get('raias') or [],
        'elementos': estrutura.get('elementos') or [],
        'fluxos': estrutura.get('fluxos') or [],
    }


def _linhas_ficha(ficha: dict[str, Any]) -> list[str]:
    linhas: list[str] = []

    def _juntar(valor: Any) -> str:
        if isinstance(valor, (list, tuple)):
            return '; '.join(str(item) for item in valor if item)
        return str(valor or '')

    if ficha.get('legenda'):
        linhas.append(f'Legenda: {_juntar(ficha["legenda"])}')
    if ficha.get('informacoes_gerais'):
        linhas.append(f'Informações gerais: {_juntar(ficha["informacoes_gerais"])}')
    if ficha.get('observacoes_prazo'):
        linhas.append(f'Prazo: {_juntar(ficha["observacoes_prazo"])}')
    if ficha.get('documentacao'):
        linhas.append(f'Documentos: {_juntar(ficha["documentacao"])}')
    if ficha.get('sistemas'):
        linhas.append(f'Sistemas: {_juntar(ficha["sistemas"])}')
    if ficha.get('taxas'):
        linhas.append(f'Taxas: {_juntar(ficha["taxas"])}')
    return linhas


def texto_indexado(processo: Processo, estrutura: dict[str, Any]) -> str:
    """Texto plano que alimenta a busca textual/por termos."""
    ficha = estrutura.get('ficha_tecnica') or {}
    partes: list[str] = [
        processo.nome,
        processo.codigo or '',
        processo.secretaria,
        processo.setor,
        processo.objetivo,
        processo.descricao,
        processo.legislacao,
        estrutura.get('resumo_modelo') or '',
    ]

    partes.extend(f'Raia: {raia.get("nome", "")}' for raia in estrutura.get('raias') or [])
    partes.extend(f'Etapa: {elemento.get("nome", "")}' for elemento in estrutura.get('elementos') or [])
    partes.extend(
        f'Condição: {fluxo.get("condicao")}' for fluxo in estrutura.get('fluxos') or [] if fluxo.get('condicao')
    )
    partes.extend(_linhas_ficha(ficha))

    return '\n'.join(parte for parte in partes if parte)


@transaction.atomic
def indexar_processo(processo: Processo) -> IndiceOrientacao | None:
    """Cria/atualiza o índice de um processo publicado."""
    if processo.publicado_em is None or processo.status == StatusProcesso.EXCLUIDO:
        IndiceOrientacao.objects.filter(processo=processo).delete()
        return None

    versao = versao_publicada(processo)
    estrutura = _snapshot_estrutura(versao.estrutura_json if versao else {})
    texto = texto_indexado(processo, estrutura)
    termos = tokens_unicos(texto)[:LIMITE_TERMOS]

    indice, _ = IndiceOrientacao.objects.update_or_create(
        processo=processo,
        defaults={
            'versao': versao,
            'versao_numero': versao.numero_versao if versao else '',
            'em_revisao': esta_em_revisao(processo, versao),
            'texto_indexado': texto,
            'texto_busca': normalizar(texto),
            'termos': termos,
            'estrutura': estrutura,
        },
    )
    return indice


@transaction.atomic
def reindexar(*, processos=None) -> dict[str, int]:
    """Reconstrói o índice inteiro (ou apenas os processos indicados)."""
    if processos is None:
        elegiveis = list(processos_do_corpus())
        # Índices órfãos: processos que deixaram de ser elegíveis.
        removidos, _ = IndiceOrientacao.objects.exclude(processo__in=elegiveis).delete()
    else:
        elegiveis = list(processos)
        removidos = 0

    criados = atualizados = ignorados = 0
    em_revisao = 0

    for processo in elegiveis:
        if processo.publicado_em is None or processo.status == StatusProcesso.EXCLUIDO:
            ignorados += 1
            continue
        existia = IndiceOrientacao.objects.filter(processo=processo).exists()
        indice = indexar_processo(processo)
        if indice is None:
            ignorados += 1
            continue
        if indice.em_revisao:
            em_revisao += 1
        if existia:
            atualizados += 1
        else:
            criados += 1

    return {
        'indexados': criados + atualizados,
        'criados': criados,
        'atualizados': atualizados,
        'ignorados': ignorados,
        'em_revisao': em_revisao,
        'removidos': removidos,
        'executado_em': timezone.now().isoformat(),
    }
