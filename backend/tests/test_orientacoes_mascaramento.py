"""Testes de mascaramento de dados pessoais (LGPD) — incluindo falsos positivos."""

import pytest

from core.services.orientacoes import mascaramento


class TestMascaramentoDocumentos:
    @pytest.mark.parametrize(
        'texto',
        [
            'meu cpf é 123.456.789-01',
            'cpf 12345678901',
            'CNPJ 12.345.678/0001-90',
            'cnpj 12345678000190',
            'envie para maria.silva@example.com',
            'telefone (86) 99999-1234',
            'ligar para 86999991234',
            'CEP 64000-000',
        ],
    )
    def test_documentos_sao_mascarados(self, texto):
        resultado = mascaramento.mascarar(texto)
        for digito in ['12345678901', '123.456.789-01', '12.345.678/0001-90', 'maria.silva', '99999-1234', '64000-000']:
            assert digito not in resultado
        assert mascaramento.contem_dado_pessoal(texto) is True

    def test_numero_de_endereco_e_mascarado(self):
        resultado = mascaramento.mascarar('Moro na Rua das Flores, 120, centro.')
        assert '120' not in resultado
        assert '[NÚMERO]' in resultado
        # O nome do logradouro deve sobreviver: a busca depende dele.
        assert 'Rua das Flores' in resultado


class TestMascaramentoNomes:
    @pytest.mark.parametrize(
        'texto',
        [
            'O requerente João da Silva pediu o alvará.',
            'Nome: Maria Aparecida de Souza',
            'A sra. Ana Paula compareceu ao protocolo.',
        ],
    )
    def test_nomes_apos_marcadores_sao_mascarados(self, texto):
        resultado = mascaramento.mascarar(texto)
        assert '[NOME]' in resultado
        for nome in ['João da Silva', 'Maria Aparecida', 'Ana Paula']:
            assert nome not in resultado

    @pytest.mark.parametrize(
        'texto',
        [
            'Preciso de orientação sobre o Setor SDU Leste.',
            'O atendimento fica no Bairro Dirceu Arcoverde.',
            'A obra fica na Avenida Frei Serafim.',
            'Procuro a Certidão de Uso do Solo em Teresina.',
            'Processo BPMN-SDU-2026-00003 em análise.',
            'Protocolo 00001/2026 aguardando análise.',
            'Quero abrir um protocolo na Secretaria de Urbanismo.',
        ],
    )
    def test_falsos_positivos_nao_sao_mascarados(self, texto):
        """Nomes de setores, bairros, logradouros e códigos não são dados pessoais."""
        assert mascaramento.mascarar(texto) == texto
        assert mascaramento.contem_dado_pessoal(texto) is False

    def test_expressao_sem_marcador_fica_intacta(self):
        texto = 'João da Silva quer informações'
        assert mascaramento.mascarar(texto) == texto


class TestRelatorio:
    def test_relatorio_conta_por_tipo(self):
        texto = 'cpf 123.456.789-01, email teste@example.com'
        mascarado, contagem = mascaramento.mascarar_com_relatorio(texto)
        assert contagem.get('cpf') == 1
        assert contagem.get('email') == 1
        assert '123.456.789-01' not in mascarado

    def test_texto_vazio(self):
        assert mascaramento.mascarar('') == ''
        assert mascaramento.mascarar_com_relatorio('') == ('', {})

    def test_hash_de_ip_nao_revela_o_endereco(self):
        resultado = mascaramento.hash_ip('192.168.0.10')
        assert resultado != '192.168.0.10'
        assert len(resultado) == 64
        assert mascaramento.hash_ip(None) == ''
