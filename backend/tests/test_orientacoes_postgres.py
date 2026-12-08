"""
Testes que só rodam no PostgreSQL (busca textual nativa).

Em desenvolvimento a suíte usa SQLite; estes casos ficam explicitamente
"skipped". Para exercitá-los:

    docker compose up -d db
    set USE_POSTGRES_TESTS=1
    set POSTGRES_DB=fluxoia
    set POSTGRES_USER=fluxoia
    set POSTGRES_PASSWORD=<senha>
    set POSTGRES_HOST=127.0.0.1
    pytest backend -q

O job ``test-backend-postgres`` do GitHub Actions roda exatamente essa combinação.
"""

import pytest
from django.db import connection

from core.services.orientacoes import identificador, indexador
from tests.orientacoes_suporte import criar_processo, criar_usuario, publicar

MOTIVO_SKIP = (
    'Requer PostgreSQL. Rode com USE_POSTGRES_TESTS=1 apontando para o Postgres do docker-compose.'
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(connection.vendor != 'postgresql', reason=MOTIVO_SKIP),
]


@pytest.fixture
def corpus_postgres():
    revisor = criar_usuario('coordenador.pg@example.test', 'Carla Coordenadora')

    protocolo, versao = criar_processo(
        criado_por=revisor,
        codigo='BPMN-SDU-2026-95001',
        nome='Abertura de protocolo geral',
        objetivo='Registrar e analisar solicitações protocoladas pelo cidadão no protocolo geral.',
    )
    publicar(protocolo, versao, revisor)

    alvara, versao_alvara = criar_processo(
        criado_por=revisor,
        codigo='BPMN-SDU-2026-95002',
        nome='Emissão de alvará de construção',
        objetivo='Analisar pedidos de alvará de construção e emitir o documento.',
    )
    publicar(alvara, versao_alvara, revisor)

    indexador.reindexar()
    return {'protocolo': protocolo, 'alvara': alvara}


class TestBuscaTextualPostgres:
    def test_backend_de_busca_detecta_postgres(self):
        assert connection.vendor == 'postgresql'
        assert identificador._banco_e_postgres() is True

    def test_busca_textual_encontra_processo(self, corpus_postgres):
        candidatos = identificador.buscar('abertura de protocolo geral')

        assert candidatos
        assert candidatos[0].processo.codigo == 'BPMN-SDU-2026-95001'
        assert 0.0 < candidatos[0].score <= 1.0

    def test_busca_textual_exige_todos_os_termos(self, corpus_postgres):
        """``websearch`` combina os termos com AND: ruído não deve virar resultado."""
        assert identificador.buscar('fogos de artifício pirotécnico') == []

    def test_resultados_vem_ordenados_por_relevancia(self, corpus_postgres):
        candidatos = identificador.buscar('alvará de construção')

        assert candidatos[0].processo.codigo == 'BPMN-SDU-2026-95002'
        scores = [candidato.score for candidato in candidatos]
        assert scores == sorted(scores, reverse=True)
