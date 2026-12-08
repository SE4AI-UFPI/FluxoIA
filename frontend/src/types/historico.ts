export type TipoEventoProcesso =
  | 'criacao'
  | 'atribuicao'
  | 'alteracao'
  | 'envio'
  | 'correcao'
  | 'homologacao'
  | 'validacao'
  | 'exclusao'

export interface EventoHistorico {
  id: string
  tipo: TipoEventoProcesso
  tipo_label: string
  descricao: string
  autor: string | null
  autor_nome: string
  autor_papel: string
  autor_papel_label: string
  metadados: Record<string, unknown>
  criado_em: string
}
