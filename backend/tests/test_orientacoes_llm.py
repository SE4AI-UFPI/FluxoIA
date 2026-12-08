"""Testes do pipeline com cliente de LLM falso (sem rede)."""

import pytest

from core.services.llm_client import LLMCompletionResult, LLMServiceError
from core.services.orientacoes import identificador, service
from core.services.orientacoes.redator import redigir_template
from tests.orientacoes_suporte import criar_processo, criar_usuario, publicar

PERGUNTA = 'Como funciona a abertura de protocolo geral?'
RESPOSTA_FIEL = (
    'O processo começa na raia SDU: Protocolo e o prazo é de 30 dias corridos.'
)
RESPOSTA_SETOR_INVENTADO = (
    'O setor responsável é a Secretaria de Meio Ambiente e o prazo é de 30 dias corridos.'
)
RESPOSTA_DOCUMENTO_INVENTADO = (
    'Você precisa apresentar o Comprovante de Vacinação atualizado.'
)


def _resultado(conteudo: str) -> LLMCompletionResult:
    return LLMCompletionResult(content=conteudo, model='modelo-falso', provider='falso')


@pytest.fixture
def corpus(settings):
    settings.ORIENTACOES_ENABLED = True
    settings.ORIENTACOES_USAR_LLM = True

    revisor = criar_usuario('coordenador.llm@example.test', 'Carla Coordenadora')
    processo, versao = criar_processo(criado_por=revisor, codigo='BPMN-SDU-2026-93001')
    publicar(processo, versao, revisor)

    from core.services.orientacoes import indexador

    indexador.reindexar()
    return processo


@pytest.mark.django_db
class TestRedacaoComLLM:
    def test_resposta_fiel_do_modelo_e_utilizada(self, corpus, monkeypatch):
        from core.services.llm_client import LLMClient

        monkeypatch.setattr(
            LLMClient,
            'gerar_completacao',
            lambda self, **kwargs: _resultado(RESPOSTA_FIEL),
        )

        dados = service.consultar(sessao_id='sessao-llm', texto=PERGUNTA)

        assert dados['status'] == 'respondida'
        assert dados['resposta'] == RESPOSTA_FIEL

    def test_setor_inventado_cai_para_o_template_estruturado(self, corpus, monkeypatch):
        from core.services.llm_client import LLMClient

        monkeypatch.setattr(
            LLMClient,
            'gerar_completacao',
            lambda self, **kwargs: _resultado(RESPOSTA_SETOR_INVENTADO),
        )

        dados = service.consultar(sessao_id='sessao-llm', texto=PERGUNTA)

        assert dados['status'] == 'respondida'
        assert 'Meio Ambiente' not in dados['resposta']
        assert '**Etapas, na ordem**' in dados['resposta']

    def test_documento_inventado_cai_para_o_template_estruturado(self, corpus, monkeypatch):
        from core.services.llm_client import LLMClient

        monkeypatch.setattr(
            LLMClient,
            'gerar_completacao',
            lambda self, **kwargs: _resultado(RESPOSTA_DOCUMENTO_INVENTADO),
        )

        dados = service.consultar(sessao_id='sessao-llm', texto=PERGUNTA)

        assert 'Vacinação' not in dados['resposta']
        assert 'Comprovante de residência' in dados['resposta']

    def test_timeout_cai_para_o_template_estruturado(self, corpus, monkeypatch):
        from core.services.llm_client import LLMClient

        def _estourar(self, **kwargs):
            raise TimeoutError('tempo esgotado no provedor')

        monkeypatch.setattr(LLMClient, 'gerar_completacao', _estourar)

        dados = service.consultar(sessao_id='sessao-llm', texto=PERGUNTA)

        assert dados['status'] == 'respondida'
        assert '**Etapas, na ordem**' in dados['resposta']
        assert 'Base oficial:' in dados['resposta']

    def test_erro_do_provedor_cai_para_o_template_estruturado(self, corpus, monkeypatch):
        from core.services.llm_client import LLMClient

        def _falhar(self, **kwargs):
            raise LLMServiceError('credencial ausente')

        monkeypatch.setattr(LLMClient, 'gerar_completacao', _falhar)

        dados = service.consultar(sessao_id='sessao-llm', texto=PERGUNTA)

        assert '**Etapas, na ordem**' in dados['resposta']

    def test_flag_desligada_nao_chama_o_provedor(self, corpus, monkeypatch, settings):
        from core.services.llm_client import LLMClient

        settings.ORIENTACOES_USAR_LLM = False

        def _nao_deveria_ser_chamado(self, **kwargs):
            raise AssertionError('LLM não deveria ser chamado com a flag desligada')

        monkeypatch.setattr(LLMClient, 'gerar_completacao', _nao_deveria_ser_chamado)

        dados = service.consultar(sessao_id='sessao-llm', texto=PERGUNTA)

        assert dados['status'] == 'respondida'
        assert '**Etapas, na ordem**' in dados['resposta']


@pytest.mark.django_db
class TestReordenacaoComLLM:
    def _dois_candidatos(self, settings):
        settings.ORIENTACOES_USAR_LLM = True
        revisor = criar_usuario('coordenador.rank@example.test', 'Carla Coordenadora')

        primeiro, v1 = criar_processo(criado_por=revisor, codigo='BPMN-SDU-2026-94001')
        publicar(primeiro, v1, revisor)
        segundo, v2 = criar_processo(
            criado_por=revisor,
            nome='Protocolo de documentos digitalizados',
            codigo='BPMN-SDU-2026-94002',
            objetivo='Receber documentos digitalizados via protocolo.',
        )
        publicar(segundo, v2, revisor)

        from core.services.orientacoes import indexador

        indexador.reindexar()

        candidatos = identificador.buscar('protocolo documentação')
        assert len(candidatos) >= 2
        return candidatos

    def test_ordem_do_modelo_e_respeitada(self, settings, monkeypatch):
        from core.services.llm_client import LLMClient

        candidatos = self._dois_candidatos(settings)
        ultimo_id = str(candidatos[-1].indice.processo_id)

        monkeypatch.setattr(
            LLMClient,
            'gerar_json',
            lambda self, **kwargs: (
                {'ordem': [ultimo_id], 'confianca': 0.91},
                _resultado('{}'),
            ),
        )

        reordenados = identificador.reordenar_com_llm('protocolo documentação', candidatos)

        assert str(reordenados[0].indice.processo_id) == ultimo_id
        assert reordenados[0].score >= 0.91

    def test_falha_do_modelo_mantem_a_ordem_heuristica(self, settings, monkeypatch):
        from core.services.llm_client import LLMClient

        candidatos = self._dois_candidatos(settings)
        esperado = [str(candidato.indice.processo_id) for candidato in candidatos]

        def _falhar(self, **kwargs):
            raise TimeoutError('tempo esgotado')

        monkeypatch.setattr(LLMClient, 'gerar_json', _falhar)

        reordenados = identificador.reordenar_com_llm('protocolo documentação', candidatos)

        assert [str(candidato.indice.processo_id) for candidato in reordenados] == esperado

    def test_ids_inventados_sao_ignorados(self, settings, monkeypatch):
        from core.services.llm_client import LLMClient

        candidatos = self._dois_candidatos(settings)
        esperado = [str(candidato.indice.processo_id) for candidato in candidatos]

        monkeypatch.setattr(
            LLMClient,
            'gerar_json',
            lambda self, **kwargs: (
                {'ordem': ['00000000-0000-0000-0000-000000000000'], 'confianca': 0.9},
                _resultado('{}'),
            ),
        )

        reordenados = identificador.reordenar_com_llm('protocolo documentação', candidatos)

        assert [str(candidato.indice.processo_id) for candidato in reordenados] == esperado


class TestTemplateComoReferencia:
    def test_template_nao_e_afetado_pelo_validador_de_entidades(self):
        from core.services.orientacoes import navegador_fluxo, validador
        from tests.orientacoes_suporte import ESTRUTURA_PROTOCOLO

        class ProcessoFake:
            nome = 'Abertura de protocolo geral'
            codigo = 'BPMN-SDU-2026-90001'
            setor = 'SDU: Protocolo'

        evidencias = navegador_fluxo.montar_evidencias(ESTRUTURA_PROTOCOLO)
        fontes = [{'processo': 'Abertura de protocolo geral', 'versao': '1.0', 'validada_em': '01/12/2026'}]
        texto = redigir_template(processo=ProcessoFake(), evidencias=evidencias, fontes=fontes)

        aprovada, problemas = validador.validar(texto, evidencias=evidencias, fontes=fontes)

        assert aprovada is True, problemas
