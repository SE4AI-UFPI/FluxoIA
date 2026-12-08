"""Testes do corpus oficial: só processos validados, sempre na versão publicada."""

import pytest
from django.utils import timezone

from core.models import IndiceOrientacao, Processo, StatusProcesso, VersaoFluxoBPMN
from core.services.orientacoes import indexador
from tests.orientacoes_suporte import ESTRUTURA_PROTOCOLO, criar_processo, criar_usuario, publicar


@pytest.mark.django_db
class TestCorpusOficial:
    def setup_method(self):
        self.revisor = criar_usuario('coordenador.corpus@example.test', 'Carla Coordenadora')

    def test_processo_publicado_entra_no_indice(self):
        processo, versao = criar_processo(criado_por=self.revisor)
        publicar(processo, versao, self.revisor)

        resumo = indexador.reindexar()

        assert resumo['indexados'] == 1
        indice = IndiceOrientacao.objects.get(processo=processo)
        assert indice.versao_id == versao.id
        assert indice.versao_numero == '1.0'
        assert indice.em_revisao is False
        assert 'Conferir documentação' in indice.texto_indexado
        assert 'protocolo' in indice.termos
        assert indice.estrutura['raias']

    def test_rascunho_nao_entra_no_indice(self):
        criar_processo(criado_por=self.revisor, codigo='BPMN-SDU-2026-90002')

        resumo = indexador.reindexar()

        assert resumo['indexados'] == 0
        assert IndiceOrientacao.objects.count() == 0

    def test_homologado_sem_aval_final_nao_entra(self):
        processo, versao = criar_processo(criado_por=self.revisor, codigo='BPMN-SDU-2026-90003')
        processo.status = StatusProcesso.APROVADO
        processo.aprovado_em = timezone.now()
        processo.save(update_fields=['status', 'aprovado_em'])

        resumo = indexador.reindexar()

        assert resumo['indexados'] == 0
        assert not IndiceOrientacao.objects.filter(processo=processo).exists()

    def test_versao_em_andamento_mantem_a_publicada(self):
        processo, versao_publicada = criar_processo(criado_por=self.revisor, codigo='BPMN-SDU-2026-90004')
        publicar(processo, versao_publicada, self.revisor)

        estrutura_nova = {
            **ESTRUTURA_PROTOCOLO,
            'elementos': [
                {'id': 'start', 'tipo': 'startEvent', 'nome': 'Início', 'raia_id': 'raia_atendimento'},
                {'id': 'novo', 'tipo': 'task', 'nome': 'Nova etapa em revisão', 'raia_id': 'raia_analise'},
                {'id': 'fim', 'tipo': 'endEvent', 'nome': 'Fim', 'raia_id': 'raia_analise'},
            ],
            'fluxos': [
                {'id': 'f1', 'origem': 'start', 'destino': 'novo'},
                {'id': 'f2', 'origem': 'novo', 'destino': 'fim'},
            ],
        }
        VersaoFluxoBPMN.objects.create(
            processo=processo,
            numero_versao='2.0',
            bpmn_xml='<definitions/>',
            estrutura_json=estrutura_nova,
        )
        processo.status = StatusProcesso.EM_MODELAGEM
        processo.save(update_fields=['status'])

        indice = indexador.indexar_processo(processo)

        assert indice is not None
        assert indice.em_revisao is True
        assert indice.versao_id == versao_publicada.id
        assert 'Nova etapa em revisão' not in indice.texto_indexado
        assert 'Conferir documentação' in indice.texto_indexado

    def test_versao_publicada_sem_revisao_registrada_usa_data_de_publicacao(self):
        processo, versao = criar_processo(criado_por=self.revisor, codigo='BPMN-SDU-2026-90005')
        processo.status = StatusProcesso.PUBLICADO
        processo.publicado_em = timezone.now()
        processo.save(update_fields=['status', 'publicado_em'])

        indice = indexador.indexar_processo(processo)

        assert indice is not None
        assert indice.versao_id == versao.id
        assert indice.em_revisao is False

    def test_reindexacao_remove_indice_de_processo_excluido(self):
        processo, versao = criar_processo(criado_por=self.revisor, codigo='BPMN-SDU-2026-90006')
        publicar(processo, versao, self.revisor)
        indexador.reindexar()
        assert IndiceOrientacao.objects.count() == 1

        processo.status = StatusProcesso.EXCLUIDO
        processo.save(update_fields=['status'])
        resumo = indexador.reindexar()

        assert resumo['removidos'] >= 1
        assert IndiceOrientacao.objects.count() == 0

    def test_processo_inexistente_nao_quebra_a_reindexacao(self):
        criar_processo(criado_por=self.revisor, codigo='BPMN-SDU-2026-90007')

        resumo = indexador.reindexar(processos=Processo.objects.all())

        assert resumo['ignorados'] == 1
        assert resumo['indexados'] == 0
