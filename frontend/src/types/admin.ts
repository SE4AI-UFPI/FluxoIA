import type { PapelUsuario, Usuario } from '@/types/auth'

export interface ResumoAdministrativo {
  total_usuarios: number
  usuarios_ativos: number
  usuarios_inativos: number
  convites_pendentes: number
  perfis_acesso: number
}

export type CampoOrdenacaoUsuario =
  | 'nome'
  | 'cadastro'
  | 'ultimo_acesso'
  | 'status'
  | 'perfil'

export type FiltroPapel = 'todos' | PapelUsuario
export type FiltroStatus = 'todos' | 'ativo' | 'inativo'

export interface FiltrosUsuarios {
  busca: string
  unidade: string
  papel: FiltroPapel
  status: FiltroStatus
}

export interface ConsultaUsuarios extends FiltrosUsuarios {
  pagina: number
  tamanhoPagina: number
  ordenacao: string
}

export interface PaginaUsuarios {
  count: number
  total_paginas: number
  pagina: number
  tamanho_pagina: number
  totais_filtrados: {
    ativos: number
    inativos: number
  }
  next: string | null
  previous: string | null
  results: Usuario[]
}

export type TipoConvite = 'convite' | 'ativacao'
export type StatusConvite = 'pendente' | 'aceito' | 'expirado' | 'cancelado'

export interface ConviteUsuario {
  id: string
  tipo: TipoConvite
  nome: string
  email: string
  secretaria: string
  setor: string
  cargo: string
  papel: PapelUsuario
  status: StatusConvite
  status_efetivo: StatusConvite
  link_ativacao: string
  criado_por_nome: string
  criado_em: string
  expira_em: string
  reenviado_em: string | null
  aceito_em: string | null
}

export interface NovoConvitePayload {
  nome: string
  email: string
  secretaria: string
  setor: string
  papel: PapelUsuario
  cargo?: string
}

export interface PerfilAcesso {
  valor: PapelUsuario
  rotulo: string
  descricao: string
  permissoes: string[]
  total_usuarios: number
}

export interface SetorAgregado {
  secretaria: string
  setor: string
  total_usuarios: number
  usuarios_ativos: number
}

export type CategoriaEvento =
  | 'autenticacao'
  | 'usuarios'
  | 'convites'
  | 'governanca'
  | 'sistema'

export interface EventoAuditoria {
  id: string
  categoria: CategoriaEvento
  categoria_label: string
  acao: string
  descricao: string
  ator_email: string
  alvo_email: string
  ip: string | null
  metadados: Record<string, unknown>
  criado_em: string
}

export interface ConfiguracaoSistema {
  nome_instituicao: string
  sigla_orgao: string
  email_remetente: string
  dominio_institucional: string
  exigir_email_institucional: boolean
  permitir_autocadastro: boolean
  notificacoes_email: boolean
  dias_expiracao_convite: number
  atualizado_em: string
}

export type AtualizarConfiguracaoPayload = Partial<
  Omit<ConfiguracaoSistema, 'atualizado_em'>
>

export interface ConvitePublico {
  nome: string
  email: string
  secretaria: string
  setor: string
  cargo: string
  papel: PapelUsuario
  tipo: TipoConvite
  status_efetivo: StatusConvite
  expira_em: string
}

export interface AceitarConvitePayload {
  token: string
  password: string
  cpf?: string
  matricula?: string
  telefone?: string
  cargo?: string
  setor?: string
  secretaria?: string
}

export const STATUS_CONVITE_LABEL: Record<StatusConvite, string> = {
  pendente: 'Pendente',
  aceito: 'Aceito',
  expirado: 'Expirado',
  cancelado: 'Cancelado',
}
