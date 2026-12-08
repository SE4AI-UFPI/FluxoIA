"""
Avaliação do assistente de Orientações.

Dois modos de corpus:

* **fixtures** (padrão): cria/publica os processos do arquivo de casos **dentro
  de uma transação descartada** — nada é persistido no banco configurado. O
  arquivo é editável: substitua o array ``perguntas`` pelas perguntas reais
  coletadas com a equipe.
* **banco real** (``--corpus-db``): não cria processos; usa os que já estão
  publicados no banco. A leitura é somente leitura e uma eventual reindexação
  (``--reindexar``) também acontece em transação descartada. As perguntas
  continuam vindo do arquivo de casos e devem apontar para o ``codigo`` real de
  cada processo.

Separação calibração × teste
----------------------------
Cada pergunta tem ``conjunto: "calibracao" | "teste"``. Limiares
(``ORIENTACOES_LIMIAR_CONFIANCA`` / ``ORIENTACOES_LIMIAR_CONFIRMACAO``) só podem
ser ajustados olhando o conjunto de **calibração**; o relatório mostra as
métricas dos três recortes (calibração, teste e total) para deixar a diferença
visível.

Uso típico (PostgreSQL do docker-compose):

    docker compose up -d db
    set POSTGRES_DB=fluxoia
    set POSTGRES_USER=fluxoia
    set POSTGRES_PASSWORD=<senha>
    set POSTGRES_HOST=127.0.0.1
    python backend/scripts/eval_orientacoes.py --verboso

Contra o corpus real já publicado no banco:

    python backend/scripts/eval_orientacoes.py --corpus-db --reindexar
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.db import connection, transaction  # noqa: E402
from django.utils import timezone  # noqa: E402

from core.models import (  # noqa: E402
    DecisaoGovernanca,
    EntrevistaProcesso,
    EtapaGovernanca,
    IndiceOrientacao,
    PapelUsuario,
    Processo,
    RevisaoGovernanca,
    StatusConsultaOrientacao,
    StatusProcesso,
    VersaoFluxoBPMN,
)
from core.services.orientacoes import identificador, indexador, service  # noqa: E402

CAMINHO_PADRAO = BASE_DIR / 'tests' / 'fixtures' / 'orientacoes_casos.json'
EMAIL_AVALIADOR = 'avaliacao.orientacoes@fluxoia.local'
SESSAO = 'avaliacao-orientacoes'
#: Marcadores de banco de desenvolvimento/teste (nome do arquivo ou da base).
MARCADORES_BANCO_SEGURO = ('test', 'dev', 'eval', 'sqlite', 'local')
OVERRIDE_PRODUCAO = 'ORIENTACOES_EVAL_PERMITIR_PRODUCAO'


def carregar_casos(caminho: Path) -> dict:
    with caminho.open(encoding='utf-8') as arquivo:
        return json.load(arquivo)


def _usuario_avaliador():
    from core.models import User

    usuario, _ = User.objects.get_or_create(
        email=EMAIL_AVALIADOR,
        defaults={
            'nome': 'Avaliação Orientações',
            'papel': PapelUsuario.ADMIN,
            'secretaria': 'SDU',
            'setor': 'SDU: Protocolo',
        },
    )
    return usuario


def preparar_corpus(casos: dict) -> list[Processo]:
    """
    Cria/publica os processos de avaliação.

    Deve ser chamado **dentro** da transação descartada do `main()`: nada disso
    pode sobreviver no banco configurado.
    """
    avaliador = _usuario_avaliador()
    codigos = [processo['codigo'] for processo in casos['processos']]

    IndiceOrientacao.objects.filter(processo__codigo__in=codigos).delete()
    Processo.objects.filter(codigo__in=codigos).delete()

    criados: list[Processo] = []
    for definicao in casos['processos']:
        processo, _ = Processo.objects.update_or_create(
            codigo=definicao['codigo'],
            defaults={
                'nome': definicao['nome'],
                'secretaria': definicao.get('secretaria', ''),
                'setor': definicao.get('setor', ''),
                'objetivo': definicao.get('objetivo', ''),
                'descricao': definicao.get('descricao', ''),
                'legislacao': definicao.get('legislacao', ''),
                'criado_por': avaliador,
            },
        )

        versao, _ = VersaoFluxoBPMN.objects.update_or_create(
            processo=processo,
            numero_versao='1.0',
            defaults={
                'bpmn_xml': '<?xml version="1.0" encoding="UTF-8"?><definitions/>',
                'estrutura_json': definicao.get('estrutura_json') or {},
                'motivo_alteracao': 'Corpus de avaliação do assistente de Orientações',
            },
        )

        RevisaoGovernanca.objects.get_or_create(
            processo=processo,
            versao_bpmn=versao,
            etapa=EtapaGovernanca.COORDENACAO,
            decisao=DecisaoGovernanca.APROVADO,
            defaults={
                'revisor': avaliador,
                'parecer': 'Publicação fictícia usada apenas na avaliação.',
            },
        )

        EntrevistaProcesso.objects.get_or_create(processo=processo)

        processo.status = StatusProcesso.PUBLICADO
        processo.publicado_por = avaliador
        processo.publicado_em = processo.publicado_em or timezone.now()
        processo.versao_atual = versao.numero_versao
        processo.save(update_fields=['status', 'publicado_por', 'publicado_em', 'versao_atual', 'atualizado_em'])

        indexador.indexar_processo(processo)
        criados.append(processo)

    return criados


def _codigos_avaliacao(casos: dict) -> set[str]:
    return {processo['codigo'] for processo in casos['processos']}


def _nome_do_banco() -> str:
    nome = connection.settings_dict.get('NAME') or ''
    return Path(str(nome)).name.lower()


def _banco_parece_seguro() -> bool:
    nome = _nome_do_banco()
    return any(marcador in nome for marcador in MARCADORES_BANCO_SEGURO)


def _bloqueio_por_ambiente() -> str:
    """
    Impede que o corpus sintético seja criado num banco de produção.

    Mesmo com rollback, recusar cedo evita surpresa (por exemplo, se o rollback
    falhar por causa de um DDL implícito) e deixa a intenção explícita.
    """
    if getattr(settings, 'DEBUG', False):
        return ''
    if _banco_parece_seguro():
        return ''
    if os.getenv(OVERRIDE_PRODUCAO, '').strip() == '1':
        return ''

    return (
        'Recusado: o modo com fixtures sintéticas criaria processos no banco '
        f'"{_nome_do_banco()}" com DEBUG=False. Use --corpus-db (somente leitura), '
        f'rode com DEBUG=True, use um banco de dev/teste ou defina {OVERRIDE_PRODUCAO}=1 '
        'se realmente for um ambiente descartável.'
    )


def _avaliar_conjunto(resultados: list[dict]) -> dict:
    respondiveis = [item for item in resultados if item['esperado']]
    sem_processo = [item for item in resultados if not item['esperado']]

    def percentual(parte: int, total: int) -> float:
        return round(100 * parte / total, 1) if total else 0.0

    acertos_top1 = [item for item in respondiveis if item['top1_correto']]

    return {
        'total_perguntas': len(resultados),
        'perguntas_respondiveis': len(respondiveis),
        'perguntas_sem_processo': len(sem_processo),
        'top1': percentual(len(acertos_top1), len(respondiveis)),
        'top3': percentual(sum(1 for item in respondiveis if item['top3_correto']), len(respondiveis)),
        'etapa': percentual(sum(1 for item in acertos_top1 if item['etapa_encontrada']), len(acertos_top1)),
        'resposta_final': percentual(sum(1 for item in respondiveis if item['resposta_correta']), len(respondiveis)),
        'confirmacoes': sum(1 for item in resultados if item['confirmado']),
        'falso_nao_encontrado': percentual(
            sum(1 for item in respondiveis if item['falso_nao_encontrado']), len(respondiveis)
        ),
        'abstencao': {
            'nao_encontrada': sum(1 for item in sem_processo if item['abstencao_tipo'] == 'nao_encontrada'),
            'confirmacao': sum(1 for item in sem_processo if item['abstencao_tipo'] == 'confirmacao'),
            'respondeu_processo': sum(1 for item in sem_processo if item['abstencao_tipo'] == 'respondeu_processo'),
            'confirmacoes_que_viraram_resposta': sum(
                1 for item in sem_processo if item['aceite_indevido_respondido']
            ),
            'confirmacoes_com_nenhum': sum(
                1 for item in sem_processo if item['recusa_manteve_abstencao']
            ),
        },
    }


def _simular_escolha(pergunta: str, escolha: str) -> dict:
    """
    Reencena a conversa escolhendo uma das opções apresentadas.

    ``escolha`` aceita o número da opção (``'1'``) ou ``'nenhum'``. Para as
    perguntas sem processo esperado, qualquer resposta obtida ao escolher um
    processo é, por definição, uma resposta errada.
    """
    dados = service.consultar(sessao_id=f'{SESSAO}-escolha', texto=pergunta)
    opcoes = dados.get('opcoes') or []
    if not opcoes:
        return {'status': dados.get('status'), 'codigo': None, 'respondeu': False}

    consulta = service.obter_consulta(dados['consulta_id'])
    if consulta is None:
        return {'status': dados.get('status'), 'codigo': None, 'respondeu': False}

    segunda = service.continuar(consulta=consulta, texto=escolha)
    processo = segunda.get('processo') or {}
    return {
        'status': segunda.get('status'),
        'codigo': processo.get('codigo'),
        'respondeu': segunda.get('status') == StatusConsultaOrientacao.RESPONDIDA.value,
    }


def executar(
    casos: dict,
    *,
    top: int,
    isolado: bool,
    verboso: bool,
    confirmar: bool = True,
    simular_aceite: bool = True,
) -> dict:
    codigos_eval = _codigos_avaliacao(casos)
    mapa_codigo_id = {
        processo.codigo: str(processo.id)
        for processo in Processo.objects.filter(codigo__in=codigos_eval)
    }
    resultados: list[dict] = []
    ignoradas: list[str] = []

    for caso in casos['perguntas']:
        pergunta = caso['pergunta']
        esperado = caso.get('processo_esperado')

        if esperado and esperado not in mapa_codigo_id:
            ignoradas.append(f'{caso["id"]} (processo esperado {esperado} não existe no banco)')
            continue

        candidatos = identificador.buscar(pergunta, limite=max(top, 5))
        if isolado:
            candidatos = [c for c in candidatos if c.processo.codigo in codigos_eval]
        ranking = [c.processo.codigo for c in candidatos]

        dados = service.consultar(sessao_id=SESSAO, texto=pergunta)
        confirmado = False
        aceite = {'respondeu': False, 'codigo': None}
        recusa = {'status': None, 'codigo': None, 'respondeu': False}

        if dados.get('status') == StatusConsultaOrientacao.ESCLARECIMENTO.value:
            if confirmar and esperado:
                opcoes = dados.get('opcoes') or []
                indice_esperado = next(
                    (
                        indice
                        for indice, opcao in enumerate(opcoes, start=1)
                        if opcao.get('processo_id') == mapa_codigo_id.get(esperado)
                    ),
                    None,
                )
                if indice_esperado is not None:
                    consulta = service.obter_consulta(dados['consulta_id'])
                    dados = service.continuar(consulta=consulta, texto=str(indice_esperado))
                    confirmado = True
            elif not esperado:
                # Pergunta sem processo equivalente: mede os dois caminhos.
                if simular_aceite:
                    aceite = _simular_escolha(pergunta, '1')
                recusa = _simular_escolha(pergunta, 'nenhum')

        passos = [passo.get('nome') for passo in (dados.get('evidencias') or {}).get('passos') or []]
        etapa_esperada = caso.get('etapa_esperada')
        status = dados.get('status')
        processo_final = (dados.get('processo') or {}).get('codigo')

        respondida = status == StatusConsultaOrientacao.RESPONDIDA.value
        if respondida:
            abstencao_tipo = 'respondeu_processo'
        elif status == StatusConsultaOrientacao.ESCLARECIMENTO.value:
            abstencao_tipo = 'confirmacao'
        else:
            abstencao_tipo = 'nao_encontrada'

        item = {
            'id': caso['id'],
            'conjunto': caso.get('conjunto', 'calibracao'),
            'pergunta': pergunta,
            'esperado': esperado,
            'top1': ranking[0] if ranking else None,
            'top': ranking[:top],
            'status': status,
            'processo_final': processo_final,
            'etapa_esperada': etapa_esperada,
            'confirmado': confirmado,
            'abstencao_tipo': abstencao_tipo,
            'aceite_indevido_respondido': bool(aceite['respondeu']),
            'aceite_indevido_processo': aceite['codigo'],
            'recusa_status': recusa['status'],
            'recusa_manteve_abstencao': (not esperado) and recusa['status'] is not None and not recusa['respondeu'],
            'top1_correto': bool(esperado) and bool(ranking) and ranking[0] == esperado,
            'top3_correto': bool(esperado) and esperado in ranking[:3],
            'etapa_encontrada': bool(etapa_esperada) and etapa_esperada in passos,
            'respondida': respondida,
            'nao_encontrada': status == StatusConsultaOrientacao.NAO_ENCONTRADA.value,
            'absteve': not respondida,
        }
        item['resposta_correta'] = bool(esperado) and respondida and processo_final == esperado
        item['abstencao_correta'] = (not esperado) and not respondida
        item['falso_nao_encontrado'] = bool(esperado) and item['nao_encontrada']

        resultados.append(item)

        if verboso:
            marca = 'OK ' if (item['top1_correto'] or item['abstencao_correta']) else '!! '
            extra = ''
            if confirmado:
                extra = ' (confirmado)'
            elif aceite['respondeu']:
                extra = f' (aceite indevido -> {aceite["codigo"]})'
            print(
                f'{marca}{item["id"]:<4} [{item["conjunto"]:<10}] status={status:<14} '
                f'esperado={esperado or "-":<8} top1={item["top1"] or "-":<8} '
                f'etapa={"ok" if item["etapa_encontrada"] else "-"}{extra}'
            )

    conjuntos: dict[str, list[dict]] = {}
    for item in resultados:
        conjuntos.setdefault(item['conjunto'], []).append(item)

    return {
        'configuracao': {
            'banco': connection.vendor,
            'nome_banco': _nome_do_banco(),
            'llm_habilitado': bool(getattr(settings, 'ORIENTACOES_USAR_LLM', False)),
            'limiar_confianca': getattr(settings, 'ORIENTACOES_LIMIAR_CONFIANCA', None),
            'limiar_confirmacao': getattr(settings, 'ORIENTACOES_LIMIAR_CONFIRMACAO', None),
            'isolado': isolado,
            'confirmar': confirmar,
            'simular_aceite_indevido': simular_aceite,
        },
        'metricas': _avaliar_conjunto(resultados),
        'por_conjunto': {nome: _avaliar_conjunto(itens) for nome, itens in sorted(conjuntos.items())},
        'perguntas_ignoradas': ignoradas,
        'resultados': resultados,
    }


def _imprimir_bloco(titulo: str, metricas: dict, *, top: int) -> None:
    abstencao = metricas['abstencao']
    print()
    print(f'--- {titulo} ---')
    print(
        f'perguntas: {metricas["total_perguntas"]} '
        f'({metricas["perguntas_respondiveis"]} com processo, '
        f'{metricas["perguntas_sem_processo"]} sem processo)'
    )
    print(f'top-1 ....................... {metricas["top1"]:>6}%')
    print(f'top-{top} ....................... {metricas["top3"]:>6}%')
    print(f'etapa correta (entre top-1) .. {metricas["etapa"]:>6}%')
    print(f'resposta final correta ....... {metricas["resposta_final"]:>6}%')
    print(f'confirmações simuladas ....... {metricas["confirmacoes"]:>6}')
    print(f'falsos "não encontrado" ...... {metricas["falso_nao_encontrado"]:>6}%')

    if metricas['perguntas_sem_processo']:
        print('abstenção nas perguntas sem processo:')
        print(f'  (a) respondeu "não encontrado" ....... {abstencao["nao_encontrada"]}')
        print(f'  (b) pediu confirmação "é sobre X?" ... {abstencao["confirmacao"]}')
        print(f'  (c) respondeu com um processo ........ {abstencao["respondeu_processo"]}')
        print(
            '  (b) aceitando a sugestão indevida, viraram resposta errada: '
            f'{abstencao["confirmacoes_que_viraram_resposta"]} de {abstencao["confirmacao"]}'
        )
        print(
            '  (b) escolhendo "Nenhum destes", mantiveram a abstenção: '
            f'{abstencao["confirmacoes_com_nenhum"]} de {abstencao["confirmacao"]}'
        )


def _processos_sem_escopo(codigos: set[str]) -> list[str]:
    """Processos cuja opção cai no fallback nome + setor (sem objetivo cadastrado)."""
    return sorted(
        processo.codigo or processo.nome
        for processo in Processo.objects.filter(codigo__in=codigos)
        if not (processo.objetivo or '').strip()
    )


def imprimir_relatorio(saida: dict, *, top: int, origem_corpus: str) -> None:
    configuracao = saida['configuracao']

    print()
    print('=' * 74)
    print('Avaliação do assistente de Orientações')
    print('=' * 74)
    print(f'banco: {configuracao["banco"]} ({configuracao["nome_banco"]})')
    print(f'corpus: {origem_corpus}')
    print('persistência: execução em transação descartada (nada foi gravado)')
    print(f'LLM habilitado: {configuracao["llm_habilitado"]}')
    print(
        f'limiares: confiança={configuracao["limiar_confianca"]} '
        f'confirmação={configuracao["limiar_confirmacao"]}'
    )

    for nome, metricas in saida['por_conjunto'].items():
        _imprimir_bloco(nome, metricas, top=top)

    _imprimir_bloco('TOTAL', saida['metricas'], top=top)

    if saida['perguntas_ignoradas']:
        print()
        print('Perguntas ignoradas (processo esperado ausente no banco):')
        for item in saida['perguntas_ignoradas']:
            print(f'  - {item}')

    sem_escopo = saida.get('processos_sem_escopo') or []
    if sem_escopo:
        print()
        print(
            'Processos sem texto de escopo cadastrado (opção mostrará nome + setor): '
            f'{len(sem_escopo)}'
        )
        for codigo in sem_escopo:
            print(f'  - {codigo}')
    else:
        print()
        print('Todos os processos avaliados têm texto de escopo cadastrado.')

    falhas = [
        item
        for item in saida['resultados']
        if not (item['top1_correto'] or item['abstencao_correta'])
    ]
    print()
    if falhas:
        print('Casos fora do esperado:')
        for item in falhas:
            print(
                f'  - {item["id"]} [{item["conjunto"]}]: status={item["status"]} '
                f'esperado={item["esperado"] or "abstenção"} top1={item["top1"] or "-"}'
            )
    else:
        print('Todos os casos dentro do esperado.')

    print('=' * 74)
    print(
        'Atenção: os limiares atuais foram ajustados observando o conjunto completo '
        '(antes desta divisão). Por isso as métricas do conjunto "teste" ainda estão '
        'otimistas — trate-as como limite superior até substituir as perguntas por '
        'coletas reais.'
    )


def _executar_avaliacao(argumentos, casos: dict) -> tuple[dict, str] | str:
    """
    Executa tudo que escreve no banco. Sempre chamado dentro da transação
    descartada. Devolve ``(saida, origem_corpus)`` ou uma mensagem de erro.
    """
    if not argumentos.sem_sinonimos:
        # O vocabulário de sinônimos faz parte do produto: a avaliação deve rodar
        # com ele carregado, igual à instalação real.
        from django.core.management import call_command

        call_command('seed_sinonimos_orientacoes', stdout=open(os.devnull, 'w'))

    if argumentos.reindexar:
        resumo = indexador.reindexar()
        print(f'[índice reconstruído na transação descartada] {resumo["indexados"]} processo(s).')

    if argumentos.corpus_db:
        total_indices = IndiceOrientacao.objects.count()
        if total_indices == 0:
            return (
                '[erro] Nenhum processo indexado. Rode `python backend/manage.py reindexar_orientacoes` '
                'ou repita com --reindexar.'
            )
        origem_corpus = f'banco ({total_indices} processo(s) publicado(s) indexado(s))'
        isolado = False
    else:
        preparar_corpus(casos)
        origem_corpus = f'sintético ({len(casos["processos"])} processo(s) do arquivo de casos)'
        isolado = not argumentos.corpus_real

    saida = executar(
        casos,
        top=argumentos.top,
        isolado=isolado,
        verboso=argumentos.verboso,
        confirmar=not argumentos.sem_confirmar,
        simular_aceite=not argumentos.sem_aceite_indevido,
    )
    saida['processos_sem_escopo'] = _processos_sem_escopo(_codigos_avaliacao(casos))
    return saida, origem_corpus


def main() -> int:
    parser = argparse.ArgumentParser(description='Avalia o assistente de Orientações.')
    parser.add_argument('--fixtures', type=Path, default=CAMINHO_PADRAO, help='Arquivo JSON de casos.')
    parser.add_argument('--json', type=Path, default=None, help='Salva o relatório completo em JSON.')
    parser.add_argument('--top', type=int, default=3, help='Tamanho do ranking considerado (padrão: 3).')
    parser.add_argument(
        '--corpus-db',
        action='store_true',
        help='Usa os processos já publicados no banco em vez de criar o corpus sintético.',
    )
    parser.add_argument(
        '--reindexar',
        action='store_true',
        help='Reconstrói o índice antes de avaliar (descartado ao final; útil com --corpus-db).',
    )
    parser.add_argument(
        '--corpus-real',
        action='store_true',
        help='Não restringe os candidatos ao corpus de avaliação (usa todos os publicados).',
    )
    parser.add_argument(
        '--sem-sinonimos',
        action='store_true',
        help='Não carrega o vocabulário inicial de sinônimos antes de avaliar.',
    )
    parser.add_argument('--usar-llm', action='store_true', help='Mantém o LLM ligado durante a avaliação.')
    parser.add_argument('--verboso', action='store_true', help='Mostra o resultado de cada pergunta.')
    parser.add_argument(
        '--sem-confirmar',
        action='store_true',
        help='Não simula o segundo turno quando o assistente pede confirmação.',
    )
    parser.add_argument(
        '--sem-aceite-indevido',
        action='store_true',
        help='Não simula o colaborador aceitando a sugestão em perguntas sem processo esperado.',
    )
    parser.add_argument(
        '--falhar-abaixo',
        type=float,
        default=None,
        help='Sai com código 1 se a acurácia top-1 do conjunto de teste ficar abaixo deste percentual.',
    )
    argumentos = parser.parse_args()

    if not argumentos.usar_llm:
        settings.ORIENTACOES_USAR_LLM = False
    settings.ORIENTACOES_ENABLED = True

    if connection.vendor != 'postgresql':
        print(
            '[aviso] Banco atual é SQLite. A busca textual nativa (config portuguese) só é '
            'exercitada em PostgreSQL — defina POSTGRES_* e rode com o Postgres do docker-compose.',
            file=sys.stderr,
        )

    if not argumentos.corpus_db:
        bloqueio = _bloqueio_por_ambiente()
        if bloqueio:
            print(bloqueio, file=sys.stderr)
            return 2

    casos = carregar_casos(argumentos.fixtures)

    # Tudo que escreve no banco acontece nesta transação e é descartado no final.
    with transaction.atomic():
        resultado = _executar_avaliacao(argumentos, casos)
        transaction.set_rollback(True)

    if isinstance(resultado, str):
        print(resultado, file=sys.stderr)
        return 2

    saida, origem_corpus = resultado

    imprimir_relatorio(saida, top=argumentos.top, origem_corpus=origem_corpus)

    if argumentos.json:
        argumentos.json.parent.mkdir(parents=True, exist_ok=True)
        argumentos.json.write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'Relatório salvo em {argumentos.json}')

    if argumentos.falhar_abaixo is not None:
        teste = saida['por_conjunto'].get('teste')
        if teste is None:
            print('[falha] Não há perguntas no conjunto "teste".', file=sys.stderr)
            return 1
        if teste['top1'] < argumentos.falhar_abaixo:
            print(
                f'[falha] top-1 do conjunto de teste {teste["top1"]}% abaixo do mínimo '
                f'{argumentos.falhar_abaixo}%',
                file=sys.stderr,
            )
            return 1

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
