"""
Mascaramento de dados pessoais (LGPD) aplicado antes de persistir ou logar.

Regras deliberadamente conservadoras:

* Números de documento (CPF, CNPJ), e-mail, telefone, CEP e número de endereço
  são sempre mascarados.
* Nomes próprios **não** são mascarados por capitalização, porque isso
  destruiria nomes de setores, bairros e logradouros dos quais a busca depende
  (ex.: ``SDU Leste``, ``Dirceu Arcoverde``, ``Rua das Flores``).
* Nomes só são mascarados quando aparecem logo após marcadores explícitos
  (``sr.``, ``sra.``, ``requerente``, ``cidadão``, ``nome:`` ...).
"""

import hashlib
import re

PLACEHOLDERS = {
    'cnpj': '[CNPJ]',
    'cpf': '[CPF]',
    'email': '[E-MAIL]',
    'telefone': '[TELEFONE]',
    'cep': '[CEP]',
    'endereco_numero': '[NÚMERO]',
    'nome': '[NOME]',
}

# CNPJ antes do CPF: o padrão do CPF casaria com parte de um CNPJ sem máscara.
_PADROES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        'cnpj',
        re.compile(r'(?<!\d)\d{2}\.?\d{3}\.?\d{3}\/?\d{4}-?\d{2}(?!\d)'),
    ),
    (
        'cpf',
        re.compile(r'(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)'),
    ),
    (
        'email',
        re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+', re.UNICODE),
    ),
    (
        'telefone',
        re.compile(
            r'(?<!\d)(?:\+?55[\s-]?)?\(?\d{2}\)?[\s-]?\d{4,5}[\s-]?\d{4}(?!\d)',
        ),
    ),
    (
        'cep',
        re.compile(r'(?<!\d)\d{5}-\d{3}(?!\d)'),
    ),
)

_MARCADORES_NOME = (
    r'sr|sra|srta|senhor|senhora|senhores|'
    r'requerente|cidad[aã]o|cidad[aã]|interessad[oa]|'
    r'colaborador|colaboradora|servidor|servidora|'
    r'nome|autuad[oa]|propriet[aá]ri[oa]|solicitante|respons[aá]vel'
)

# O grupo do marcador é case-insensitive (``(?i:...)``) sem afetar o grupo do
# nome, que continua exigindo inicial maiúscula — caso contrário qualquer artigo
# minúsculo passaria a ser tratado como nome.
_PADRAO_NOME = re.compile(
    rf'(?P<marcador>(?i:\b(?:{_MARCADORES_NOME})\.?(?=[\s:,;]|$)\s*:?\s*))'
    r'(?P<nome>'
    r'[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][\wÁÀÂÃÉÊÍÓÔÕÚÇáàâãéêíóôõúç\'’-]+'
    r'(?:\s+(?:(?:de|da|do|dos|das|e)\s+)?'
    r'[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][\wÁÀÂÃÉÊÍÓÔÕÚÇáàâãéêíóôõúç\'’-]+){0,5}'
    r')',
    re.UNICODE,
)

_LOGRADOUROS = (
    r'rua|r\.|avenida|av\.|travessa|tv\.|alameda|al\.|praça|praca|rodovia|'
    r'estrada|largo|beco|vila|quadra|qd\.|q\.|lote|lt\.'
)

_PADRAO_NUMERO_ENDERECO = re.compile(
    rf'(?P<via>\b(?:{_LOGRADOUROS})\b[^,;\n]{{2,60}}?)'
    r'(?P<separador>,?\s*(?:n[º°o]?\.?|número|numero|num\.?)?\s*)'
    r'(?P<numero>\d{1,6}[A-Za-z]?)',
    re.IGNORECASE,
)


def _aplicar_padroes(texto: str) -> tuple[str, dict[str, int]]:
    contagem: dict[str, int] = {}
    resultado = texto
    for chave, padrao in _PADROES:
        resultado, total = padrao.subn(PLACEHOLDERS[chave], resultado)
        if total:
            contagem[chave] = contagem.get(chave, 0) + total
    return resultado, contagem


def mascarar(texto: str) -> str:
    """Devolve o texto sem dados pessoais identificáveis."""
    return mascarar_com_relatorio(texto)[0]


def mascarar_com_relatorio(texto: str) -> tuple[str, dict[str, int]]:
    """
    Aplica todas as máscaras e devolve ``(texto, contagem_por_tipo)``.

    A contagem é útil para métricas internas (quantas consultas trouxeram CPF,
    por exemplo) sem guardar o dado bruto.
    """
    if not texto:
        return '', {}

    resultado, contagem = _aplicar_padroes(str(texto))

    def _trocar_numero(match: re.Match[str]) -> str:
        contagem['endereco_numero'] = contagem.get('endereco_numero', 0) + 1
        return f'{match.group("via")}{match.group("separador")}[NÚMERO]'

    resultado = _PADRAO_NUMERO_ENDERECO.sub(_trocar_numero, resultado)

    def _trocar_nome(match: re.Match[str]) -> str:
        contagem['nome'] = contagem.get('nome', 0) + 1
        return f'{match.group("marcador")}[NOME]'

    resultado = _PADRAO_NOME.sub(_trocar_nome, resultado)

    return resultado, contagem


def contem_dado_pessoal(texto: str) -> bool:
    """Indica se há algum padrão de dado pessoal no texto."""
    return bool(mascarar_com_relatorio(texto)[1])


def hash_ip(ip: str | None) -> str:
    """Hash estável do IP: permite auditar abuso sem armazenar o endereço."""
    if not ip:
        return ''
    return hashlib.sha256(f'fluxoia-orientacoes:{ip}'.encode('utf-8')).hexdigest()
