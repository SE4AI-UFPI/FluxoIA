"""Apoio comum aos testes do módulo de Orientações."""

from django.utils import timezone

from core.models import (
    DecisaoGovernanca,
    EtapaGovernanca,
    PapelUsuario,
    Processo,
    RevisaoGovernanca,
    StatusProcesso,
    User,
    VersaoFluxoBPMN,
)

ESTRUTURA_PROTOCOLO = {
    'resumo_modelo': 'Recebe a solicitação, confere a documentação e analisa o mérito do pedido.',
    'ficha_tecnica': {
        'legenda': 'Fluxo de protocolo geral.',
        'observacoes_prazo': 'Prazo de 30 dias corridos contados do protocolo.',
        'informacoes_gerais': 'Atendimento presencial no protocolo geral da secretaria.',
        'sistemas': ['Protocolo Web'],
        'documentacao': ['Documento de identidade com foto', 'Comprovante de residência'],
        'taxas': [],
    },
    'raias': [
        {'id': 'raia_atendimento', 'nome': 'SDU: Protocolo'},
        {'id': 'raia_analise', 'nome': 'SDU: Análise Técnica'},
    ],
    'elementos': [
        {'id': 'start', 'tipo': 'startEvent', 'nome': 'Início', 'raia_id': 'raia_atendimento'},
        {
            'id': 't1',
            'tipo': 'task',
            'nome': 'Receber solicitação do cidadão',
            'raia_id': 'raia_atendimento',
            'origem_entrevista': 'quem_recebe',
        },
        {
            'id': 't2',
            'tipo': 'task',
            'nome': 'Conferir documentação',
            'raia_id': 'raia_atendimento',
            'origem_entrevista': 'documentos',
        },
        {
            'id': 'gw',
            'tipo': 'exclusiveGateway',
            'nome': 'Documentação completa?',
            'raia_id': 'raia_analise',
        },
        {
            'id': 't3',
            'tipo': 'task',
            'nome': 'Analisar mérito do pedido',
            'raia_id': 'raia_analise',
            'origem_entrevista': 'analise',
        },
        {
            'id': 't4',
            'tipo': 'task',
            'nome': 'Solicitar complementação documental',
            'raia_id': 'raia_atendimento',
        },
        {'id': 'fim', 'tipo': 'endEvent', 'nome': 'Fim', 'raia_id': 'raia_analise'},
    ],
    'fluxos': [
        {'id': 'f1', 'origem': 'start', 'destino': 't1'},
        {'id': 'f2', 'origem': 't1', 'destino': 't2'},
        {'id': 'f3', 'origem': 't2', 'destino': 'gw'},
        {'id': 'f4', 'origem': 'gw', 'destino': 't3', 'condicao': 'Documentação completa'},
        {'id': 'f5', 'origem': 'gw', 'destino': 't4', 'condicao': 'Documentação incompleta'},
        {'id': 'f6', 'origem': 't3', 'destino': 'fim'},
        {'id': 'f7', 'origem': 't4', 'destino': 't2'},
    ],
}


def criar_usuario(email: str, nome: str, papel: str = PapelUsuario.COORDENADOR) -> User:
    return User.objects.create_user(
        email=email,
        nome=nome,
        password='Password@123',
        papel=papel,
        secretaria='SDU',
        setor='SDU: Protocolo',
    )


def criar_processo(
    *,
    criado_por: User,
    nome: str = 'Abertura de protocolo geral',
    codigo: str = 'BPMN-SDU-2026-90001',
    setor: str = 'SDU: Protocolo',
    objetivo: str = 'Registrar e analisar solicitações protocoladas pelo cidadão.',
    estrutura: dict | None = None,
    numero_versao: str = '1.0',
) -> tuple[Processo, VersaoFluxoBPMN]:
    processo = Processo.objects.create(
        codigo=codigo,
        nome=nome,
        secretaria='SDU',
        setor=setor,
        objetivo=objetivo,
        criado_por=criado_por,
    )
    versao = VersaoFluxoBPMN.objects.create(
        processo=processo,
        numero_versao=numero_versao,
        bpmn_xml='<?xml version="1.0" encoding="UTF-8"?><definitions/>',
        estrutura_json=estrutura if estrutura is not None else ESTRUTURA_PROTOCOLO,
    )
    return processo, versao


def publicar(processo: Processo, versao: VersaoFluxoBPMN, revisor: User) -> Processo:
    RevisaoGovernanca.objects.create(
        processo=processo,
        versao_bpmn=versao,
        revisor=revisor,
        etapa=EtapaGovernanca.COORDENACAO,
        decisao=DecisaoGovernanca.APROVADO,
        parecer='Aval final concedido.',
    )
    processo.status = StatusProcesso.PUBLICADO
    processo.publicado_por = revisor
    processo.publicado_em = timezone.now()
    processo.versao_atual = versao.numero_versao
    processo.save(update_fields=['status', 'publicado_por', 'publicado_em', 'versao_atual', 'atualizado_em'])
    return processo
