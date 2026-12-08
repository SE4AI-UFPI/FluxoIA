"""Testes da API pública de Orientações (AllowAny + flag + throttles)."""

import pytest
from rest_framework.test import APIClient

from core.models import (
    OrientacaoConsulta,
    OrientacaoFeedback,
    OrientacaoMensagem,
    OrientacaoNaoEncontrada,
    PapelMensagemOrientacao,
    StatusConsultaOrientacao,
)
from core.services.orientacoes import indexador
from tests.orientacoes_suporte import ESTRUTURA_PROTOCOLO, criar_processo, criar_usuario, publicar

SESSAO = 'sessaoteste123'
CABECALHO = {'HTTP_X_SESSAO_ORIENTACAO': SESSAO}


def _estrutura_alvara():
    return {
        'resumo_modelo': 'Emissão de alvará provisório para evento em via pública.',
        'ficha_tecnica': {
            'observacoes_prazo': 'Prazo de 15 dias úteis.',
            'documentacao': ['Requerimento padrão'],
            'sistemas': [],
            'taxas': [],
            'informacoes_gerais': '',
            'legenda': '',
        },
        'raias': [{'id': 'r1', 'nome': 'SDU: Licenciamento'}],
        'elementos': [
            {'id': 'start', 'tipo': 'startEvent', 'nome': 'Início', 'raia_id': 'r1'},
            {'id': 't1', 'tipo': 'task', 'nome': 'Emitir alvará provisório', 'raia_id': 'r1'},
            {'id': 'fim', 'tipo': 'endEvent', 'nome': 'Fim', 'raia_id': 'r1'},
        ],
        'fluxos': [
            {'id': 'f1', 'origem': 'start', 'destino': 't1'},
            {'id': 'f2', 'origem': 't1', 'destino': 'fim'},
        ],
    }


@pytest.mark.django_db
class TestOrientacoesAPI:
    @pytest.fixture(autouse=True)
    def _habilitar(self, settings):
        settings.ORIENTACOES_ENABLED = True

    def setup_method(self):
        self.revisor = criar_usuario('coordenador.api@example.test', 'Carla Coordenadora')

        processo, versao = criar_processo(criado_por=self.revisor, codigo='BPMN-SDU-2026-91001')
        publicar(processo, versao, self.revisor)

        processo_alvara, versao_alvara = criar_processo(
            criado_por=self.revisor,
            nome='Alvará provisório para evento',
            codigo='BPMN-SDU-2026-91002',
            objetivo='Autorizar evento em via pública.',
            estrutura=_estrutura_alvara(),
        )
        publicar(processo_alvara, versao_alvara, self.revisor)

        indexador.reindexar()
        self.client = APIClient()

    def _consultar(self, pergunta: str, *, sessao: str = SESSAO):
        return self.client.post(
            '/api/orientacoes/consultas/',
            {'pergunta': pergunta},
            format='json',
            HTTP_X_SESSAO_ORIENTACAO=sessao,
        )

    # ------------------------------------------------------------------ status
    def test_status_publico_indica_habilitado(self):
        resposta = self.client.get('/api/orientacoes/status/')

        assert resposta.status_code == 200
        assert resposta.data['habilitado'] is True
        assert resposta.data['retencao_dias'] >= 1

    # ----------------------------------------------------------------- consulta
    def test_consulta_publica_responde_com_etapas_oficiais(self):
        resposta = self._consultar('Como funciona a abertura de protocolo geral?')

        assert resposta.status_code == 201, resposta.data
        assert resposta.data['status'] == StatusConsultaOrientacao.RESPONDIDA
        assert resposta.data['processo']['codigo'] == 'BPMN-SDU-2026-91001'
        assert 'Etapas, na ordem' in resposta.data['resposta']
        assert 'Conferir documentação' in resposta.data['resposta']
        assert resposta.data['fontes'][0]['versao'] == '1.0'

        consulta = OrientacaoConsulta.objects.get(pk=resposta.data['consulta_id'])
        assert consulta.sessao_id == SESSAO
        assert consulta.ip_hash != ''
        assert consulta.mensagens.count() == 2

    def test_consulta_persiste_apenas_texto_mascarado(self):
        resposta = self._consultar('meu cpf é 123.456.789-01, quero abrir um protocolo')

        assert resposta.status_code == 201
        consulta = OrientacaoConsulta.objects.get(pk=resposta.data['consulta_id'])

        assert '123.456.789-01' not in consulta.texto_consulta
        assert '[CPF]' in consulta.texto_consulta
        for mensagem in OrientacaoMensagem.objects.filter(consulta=consulta):
            assert '123.456.789-01' not in mensagem.conteudo

    def test_pergunta_sem_processo_oficial_retorna_nao_encontrada(self):
        resposta = self._consultar('Quero saber sobre licença para fogos de artifício em shows pirotécnicos')

        assert resposta.status_code == 201
        assert resposta.data['status'] == StatusConsultaOrientacao.NAO_ENCONTRADA
        assert resposta.data['processo'] is None
        assert resposta.data['opcoes'] == []

        registro = OrientacaoNaoEncontrada.objects.get()
        assert registro.ocorrencias == 1
        assert 'pirotecnic' in registro.termo_normalizado

    def test_pergunta_ambigua_pede_esclarecimento(self, settings):
        # Limiar alto força o caminho de desambiguação com dois candidatos parciais.
        settings.ORIENTACOES_LIMIAR_CONFIANCA = 0.99

        resposta = self._consultar('protocolo alvara')

        assert resposta.status_code == 201
        assert resposta.data['status'] == StatusConsultaOrientacao.ESCLARECIMENTO
        assert len(resposta.data['opcoes']) >= 2

        # Cada candidato traz a linha de escopo; a última opção é "Nenhum destes".
        candidatos = [opcao for opcao in resposta.data['opcoes'] if opcao['acao'] == 'processo']
        assert candidatos
        assert all(opcao['escopo'] for opcao in candidatos)
        assert resposta.data['opcoes'][-1]['acao'] == 'nenhum'
        assert resposta.data['opcoes'][-1]['nome'] == 'Nenhum destes'

    def test_escolher_nenhum_destes_registra_a_lacuna(self, settings):
        settings.ORIENTACOES_LIMIAR_CONFIANCA = 0.99

        primeira = self._consultar('protocolo alvara')
        assert primeira.data['status'] == StatusConsultaOrientacao.ESCLARECIMENTO

        resposta = self.client.post(
            f'/api/orientacoes/consultas/{primeira.data["consulta_id"]}/mensagens/',
            {'mensagem': 'nenhum destes'},
            format='json',
            HTTP_X_SESSAO_ORIENTACAO=SESSAO,
        )

        assert resposta.status_code == 200, resposta.data
        assert resposta.data['status'] == StatusConsultaOrientacao.NAO_ENCONTRADA
        assert resposta.data['processo'] is None
        assert 'Nenhum' in resposta.data['resposta'] or 'nenhum' in resposta.data['resposta']
        assert OrientacaoNaoEncontrada.objects.count() == 1

    def test_escolha_da_opcao_resolve_a_consulta(self, settings):
        settings.ORIENTACOES_LIMIAR_CONFIANCA = 0.99

        primeira = self._consultar('protocolo alvara')
        assert primeira.data['status'] == StatusConsultaOrientacao.ESCLARECIMENTO

        resposta = self.client.post(
            f'/api/orientacoes/consultas/{primeira.data["consulta_id"]}/mensagens/',
            {'mensagem': '1'},
            format='json',
            HTTP_X_SESSAO_ORIENTACAO=SESSAO,
        )

        assert resposta.status_code == 200, resposta.data
        assert resposta.data['status'] == StatusConsultaOrientacao.RESPONDIDA
        assert resposta.data['processo'] is not None

    def test_mensagem_com_sessao_divergente_nao_expoe_a_consulta(self):
        primeira = self._consultar('Como funciona a abertura de protocolo geral?')

        resposta = self.client.post(
            f'/api/orientacoes/consultas/{primeira.data["consulta_id"]}/mensagens/',
            {'mensagem': 'E se faltar documento?'},
            format='json',
            HTTP_X_SESSAO_ORIENTACAO='outra-sessao',
        )

        assert resposta.status_code == 404

    # ----------------------------------------------------------------- feedback
    def test_feedback_da_resposta(self):
        primeira = self._consultar('Como funciona a abertura de protocolo geral?')

        resposta = self.client.post(
            f'/api/orientacoes/consultas/{primeira.data["consulta_id"]}/feedback/',
            {'util': False, 'motivo': 'Não respondeu minha dúvida sobre prazo'},
            format='json',
            HTTP_X_SESSAO_ORIENTACAO=SESSAO,
        )

        assert resposta.status_code == 201
        feedback = OrientacaoFeedback.objects.get()
        assert feedback.util is False
        assert 'Não respondeu' in feedback.motivo

    # ----------------------------------------------------------------- throttle
    def test_limite_por_sessao_retorna_429(self):
        for _ in range(10):
            assert self._consultar('Como funciona a abertura de protocolo geral?').status_code == 201

        excedente = self._consultar('Como funciona a abertura de protocolo geral?')

        assert excedente.status_code == 429

    def test_sessao_diferente_tem_contador_proprio(self):
        for _ in range(10):
            self._consultar('Como funciona a abertura de protocolo geral?')

        outra = self._consultar(
            'Como funciona a abertura de protocolo geral?',
            sessao='outra-sessao-qualquer',
        )

        assert outra.status_code == 201


@pytest.mark.django_db
class TestOrientacoesDesabilitado:
    @pytest.fixture(autouse=True)
    def _desabilitar(self, settings):
        settings.ORIENTACOES_ENABLED = False

    def test_consulta_indisponivel_quando_flag_desligada(self):
        client = APIClient()

        resposta = client.post(
            '/api/orientacoes/consultas/',
            {'pergunta': 'Como abrir um protocolo?'},
            format='json',
        )

        assert resposta.status_code == 404
        assert OrientacaoConsulta.objects.count() == 0

    def test_status_informa_flag_desligada(self):
        resposta = APIClient().get('/api/orientacoes/status/')

        assert resposta.status_code == 200
        assert resposta.data['habilitado'] is False

    def test_payload_invalido_e_rejeitado(self, settings):
        settings.ORIENTACOES_ENABLED = True
        resposta = APIClient().post('/api/orientacoes/consultas/', {'pergunta': 'oi'}, format='json')

        assert resposta.status_code == 400
        assert OrientacaoConsulta.objects.count() == 0
