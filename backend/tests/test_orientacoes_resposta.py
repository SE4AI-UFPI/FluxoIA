"""Testes da navegação no grafo e do lastro das respostas (anti-alucinação)."""

import pytest

from core.services.orientacoes import navegador_fluxo, redator, validador
from core.services.orientacoes.navegador_fluxo import montar_evidencias
from tests.orientacoes_suporte import ESTRUTURA_PROTOCOLO


class TestNavegadorFluxo:
    def test_etapas_na_ordem_do_grafo(self):
        passos = navegador_fluxo.passos_na_ordem(ESTRUTURA_PROTOCOLO)

        nomes = [passo['nome'] for passo in passos]
        assert nomes == [
            'Receber solicitação do cidadão',
            'Conferir documentação',
            'Analisar mérito do pedido',
            'Solicitar complementação documental',
        ]
        assert passos[0]['ordem'] == 1
        assert passos[2]['raia'] == 'SDU: Análise Técnica'
        assert passos[0]['origem_entrevista'] == 'quem_recebe'

    def test_estrutura_vazia_nao_quebra(self):
        assert navegador_fluxo.passos_na_ordem({}) == []
        evidencias = montar_evidencias({})
        assert evidencias['passos'] == []
        assert evidencias['documentos'] == []
        assert evidencias['prazo'] == ''

    def test_evidencias_trazem_documentos_prazo_e_condicoes(self):
        evidencias = montar_evidencias(ESTRUTURA_PROTOCOLO)

        assert 'Comprovante de residência' in evidencias['documentos']
        assert '30 dias' in evidencias['prazo']
        assert 'Documentação incompleta' in evidencias['condicoes']
        assert 'Protocolo Web' in evidencias['sistemas']

    def test_etapa_atual_e_sugerida_pelo_texto_da_pergunta(self):
        evidencias = montar_evidencias(
            ESTRUTURA_PROTOCOLO,
            'ja conferi a documentacao, e agora?',
        )

        assert evidencias['etapa_atual'] == 'Conferir documentação'

    def test_etapa_atual_fica_vazia_sem_correspondencia(self):
        evidencias = montar_evidencias(ESTRUTURA_PROTOCOLO, 'bom dia, preciso de ajuda')

        # Sem correspondência a interface mostra o fluxo sem destaque — nunca a etapa 1.
        assert evidencias['etapa_atual'] == ''

    def test_tarefas_desconectadas_ainda_aparecem(self):
        estrutura = {            'elementos': [
                {'id': 'start', 'tipo': 'startEvent', 'nome': 'Início', 'raia_id': 'r'},
                {'id': 'solto', 'tipo': 'task', 'nome': 'Etapa avulsa', 'raia_id': 'r'},
            ],
            'fluxos': [],
            'raias': [{'id': 'r', 'nome': 'Setor'}],
        }

        passos = navegador_fluxo.passos_na_ordem(estrutura)

        assert [passo['nome'] for passo in passos] == ['Etapa avulsa']


class TestRedatorTemplate:
    def _processo(self):
        class ProcessoFake:
            nome = 'Abertura de protocolo geral'
            codigo = 'BPMN-SDU-2026-90001'
            setor = 'SDU: Protocolo'

        return ProcessoFake()

    def test_template_lista_etapas_documentos_e_prazo(self):
        evidencias = montar_evidencias(ESTRUTURA_PROTOCOLO)
        fontes = [{'processo': 'Abertura de protocolo geral', 'versao': '1.0', 'validada_em': '01/12/2026'}]

        texto = redator.redigir_template(processo=self._processo(), evidencias=evidencias, fontes=fontes)

        assert 'Etapas, na ordem' in texto
        assert '1. Receber solicitação do cidadão (SDU: Protocolo)' in texto
        assert 'Comprovante de residência' in texto
        assert '30 dias corridos' in texto
        assert 'Base oficial:' in texto
        assert 'versão 1.0' in texto

    def test_template_sem_prazo_informa_ausencia_na_fonte(self):
        evidencias = montar_evidencias({})
        texto = redator.redigir_template(processo=self._processo(), evidencias=evidencias, fontes=[])

        assert 'Não consta na base oficial.' in texto

    def test_aviso_de_revisao_aparece_na_resposta(self):
        evidencias = montar_evidencias(ESTRUTURA_PROTOCOLO)
        fontes = [{'processo': 'X', 'versao': '1.0', 'validada_em': '01/12/2026', 'em_revisao': True}]

        texto = redator.redigir_template(processo=self._processo(), evidencias=evidencias, fontes=fontes)

        assert 'em revisão interna' in texto


class TestValidadorLastro:
    @pytest.mark.parametrize(
        'resposta',
        [
            'O prazo total é de 45 dias úteis.',
            'A análise leva 10 dias.',
            'Você receberá resposta em 3 meses.',
        ],
    )
    def test_prazo_inventado_e_rejeitado(self, resposta):
        evidencias = montar_evidencias({})  # sem prazo na fonte

        aprovada, problemas = validador.validar(resposta, evidencias=evidencias, fontes=[])

        assert aprovada is False
        assert 'prazo_sem_lastro' in problemas

    def test_prazo_real_da_fonte_e_aceito(self):
        evidencias = montar_evidencias(ESTRUTURA_PROTOCOLO)
        resposta = 'O prazo de 30 dias corridos contados do protocolo.'

        aprovada, problemas = validador.validar(resposta, evidencias=evidencias, fontes=[])

        assert aprovada is True, problemas

    def test_template_deterministico_passa_no_validador(self):
        class ProcessoFake:
            nome = 'Abertura de protocolo geral'
            codigo = 'BPMN-SDU-2026-90001'
            setor = 'SDU: Protocolo'

        evidencias = montar_evidencias(ESTRUTURA_PROTOCOLO)
        fontes = [{'processo': 'Abertura de protocolo geral', 'versao': '1.0', 'validada_em': '01/12/2026'}]
        texto = redator.redigir_template(processo=ProcessoFake(), evidencias=evidencias, fontes=fontes)

        aprovada, problemas = validador.validar(texto, evidencias=evidencias, fontes=fontes)

        assert aprovada is True, problemas

    def test_resposta_vazia_e_rejeitada(self):
        aprovada, problemas = validador.validar('', evidencias={}, fontes=[])
        assert aprovada is False
        assert problemas == ['resposta_vazia']
