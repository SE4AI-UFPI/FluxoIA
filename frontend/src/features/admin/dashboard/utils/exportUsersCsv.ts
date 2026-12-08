import { PAPEL_LABEL, type Usuario } from '@/types/auth'

const SEPARADOR_CSV = ';'
const CABECALHO = [
  'Nome',
  'E-mail',
  'CPF',
  'Matrícula',
  'Cargo',
  'Órgão',
  'Unidade',
  'Perfil',
  'Status',
  'Último acesso',
]

function escaparCampo(valor: string): string {
  return `"${valor.replace(/"/g, '""')}"`
}

function formatarData(valor: string | null): string {
  if (!valor) return ''
  return new Date(valor).toLocaleString('pt-BR')
}

/**
 * Exporta no cliente apenas a página filtrada visível.
 * O BOM garante acentuação correta ao abrir no Excel.
 */
export function exportarUsuariosCsv(usuarios: Usuario[]): void {
  const linhas = usuarios.map((usuario) => [
    usuario.nome,
    usuario.email,
    usuario.cpf ?? '',
    usuario.matricula ?? '',
    usuario.cargo ?? '',
    usuario.secretaria ?? '',
    usuario.setor ?? '',
    PAPEL_LABEL[usuario.papel],
    usuario.is_active ? 'Ativo' : 'Inativo',
    formatarData(usuario.ultimo_acesso),
  ])

  const conteudo = [CABECALHO, ...linhas]
    .map((linha) => linha.map((campo) => escaparCampo(String(campo))).join(SEPARADOR_CSV))
    .join('\r\n')

  const blob = new Blob([`\uFEFF${conteudo}`], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = `usuarios-fluxoia-${new Date().toISOString().slice(0, 10)}.csv`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
