export type CategoriaNotificacao = 'fluxo' | 'convite' | 'sistema'

export interface Notificacao {
  id: string
  categoria: CategoriaNotificacao
  titulo: string
  mensagem: string
  processo_id: string | null
  processo_nome: string
  lida: boolean
  criado_em: string
}
