"""
Navegação determinística pelo grafo BPMN publicado.

Todo o conhecimento de etapas, raias, decisões, documentos e prazos vem de
``estrutura_json`` — nenhuma inferência é feita pelo LLM. Quando um dado não
existe na fonte oficial, o campo fica vazio e a resposta informa que o item não
consta na base.
"""

from __future__ import annotations

from typing import Any

from .normalizacao import tokenizar

TIPOS_TAREFA = {'task', 'serviceTask', 'userTask', 'manualTask', 'businessRuleTask'}


def _por_id(estrutura: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        elemento['id']: elemento
        for elemento in estrutura.get('elementos') or []
        if isinstance(elemento, dict) and elemento.get('id')
    }


def _raias(estrutura: dict[str, Any]) -> dict[str, str]:
    return {
        raia['id']: raia.get('nome', '')
        for raia in estrutura.get('raias') or []
        if isinstance(raia, dict) and raia.get('id')
    }


def passos_na_ordem(estrutura: dict[str, Any]) -> list[dict[str, Any]]:
    """Percorre o grafo a partir do evento de início e devolve as tarefas em ordem."""
    elementos = estrutura.get('elementos') or []
    if not elementos:
        return []

    por_id = _por_id(estrutura)
    raias = _raias(estrutura)

    saidas: dict[str, list[dict[str, Any]]] = {}
    for fluxo in estrutura.get('fluxos') or []:
        if not isinstance(fluxo, dict):
            continue
        origem = fluxo.get('origem')
        if origem:
            saidas.setdefault(origem, []).append(fluxo)

    inicio = next(
        (elemento for elemento in elementos if isinstance(elemento, dict) and elemento.get('tipo') == 'startEvent'),
        None,
    )
    if inicio is None:
        inicio = next((elemento for elemento in elementos if isinstance(elemento, dict)), None)

    passos: list[dict[str, Any]] = []
    visitados: set[str] = set()

    def visitar(elemento_id: str | None, profundidade: int = 0) -> None:
        if not elemento_id or elemento_id in visitados or profundidade > 80:
            return
        visitados.add(elemento_id)
        elemento = por_id.get(elemento_id)
        if not elemento:
            return

        if elemento.get('tipo') in TIPOS_TAREFA:
            passos.append(
                {
                    'ordem': len(passos) + 1,
                    'elemento_id': elemento_id,
                    'nome': elemento.get('nome') or '',
                    'raia': raias.get(elemento.get('raia_id'), ''),
                    'tipo': elemento.get('tipo'),
                    'origem_entrevista': elemento.get('origem_entrevista') or '',
                }
            )

        for fluxo in saidas.get(elemento_id, []):
            visitar(fluxo.get('destino'), profundidade + 1)

    if inicio and inicio.get('id'):
        visitar(inicio['id'])

    # Estruturas parciais (versões antigas) podem ter tarefas desconectadas.
    for elemento in elementos:
        if not isinstance(elemento, dict):
            continue
        if elemento.get('tipo') in TIPOS_TAREFA and elemento.get('id') not in visitados:
            passos.append(
                {
                    'ordem': len(passos) + 1,
                    'elemento_id': elemento.get('id'),
                    'nome': elemento.get('nome') or '',
                    'raia': raias.get(elemento.get('raia_id'), ''),
                    'tipo': elemento.get('tipo'),
                    'origem_entrevista': elemento.get('origem_entrevista') or '',
                }
            )

    return passos


def sugerir_etapa_atual(estrutura: dict[str, Any], pergunta: str) -> str:
    """
    Sugere em qual etapa o colaborador está, para o painel "Você está aqui".

    Heurística determinística: a etapa cujo nome melhor casa com os termos da
    pergunta. Sem correspondência, devolve string vazia — nesse caso a interface
    mostra o fluxo sem destaque, em vez de destacar a etapa 1 (o que daria a
    entender, erradamente, que o colaborador está no início).
    """
    passos = passos_na_ordem(estrutura)
    if not passos:
        return ''

    tokens_pergunta = set(tokenizar(pergunta))
    if not tokens_pergunta:
        return ''

    melhor_nome = ''
    melhor_score = 0.0
    for passo in passos:
        tokens_etapa = set(tokenizar(passo.get('nome') or ''))
        if not tokens_etapa:
            continue
        interseccao = tokens_pergunta & tokens_etapa
        if not interseccao:
            continue
        score = len(interseccao) / len(tokens_etapa)
        if score > melhor_score:
            melhor_nome, melhor_score = passo['nome'], score

    return melhor_nome if melhor_score >= 0.34 else ''


def listar(valor: Any) -> list[str]:
    """Converte listas/strings da ficha técnica em lista de textos limpos."""
    if not valor:
        return []
    if isinstance(valor, (list, tuple)):
        return [str(item).strip() for item in valor if str(item).strip()]
    texto = str(valor).strip()
    return [texto] if texto else []


def montar_evidencias(estrutura: dict[str, Any], pergunta: str = '') -> dict[str, Any]:
    """Pacote fechado de fatos oficiais que o redator pode usar."""
    ficha = estrutura.get('ficha_tecnica') or {}
    passos = passos_na_ordem(estrutura)

    condicoes: list[str] = []
    for fluxo in estrutura.get('fluxos') or []:
        if isinstance(fluxo, dict) and fluxo.get('condicao'):
            texto = str(fluxo['condicao']).strip()
            if texto and texto not in condicoes:
                condicoes.append(texto)

    return {
        'pergunta': pergunta,
        'resumo': (estrutura.get('resumo_modelo') or '').strip(),
        'passos': passos,
        'etapa_atual': sugerir_etapa_atual(estrutura, pergunta),
        'raias': [nome for nome in (_raias(estrutura).values()) if nome],
        'documentos': listar(ficha.get('documentacao')),
        'prazo': ' '.join(listar(ficha.get('observacoes_prazo'))),
        'informacoes_gerais': ' '.join(listar(ficha.get('informacoes_gerais'))),
        'legenda': ' '.join(listar(ficha.get('legenda'))),
        'sistemas': listar(ficha.get('sistemas')),
        'taxas': listar(ficha.get('taxas')),
        'condicoes': condicoes,
    }
