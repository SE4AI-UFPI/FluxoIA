import { apiClient } from '@/services/apiClient'
import type { Notificacao } from '@/types/notificacao'

export const notificacaoService = {
  listar(): Promise<Notificacao[]> {
    return apiClient.get<Notificacao[]>('/api/notificacoes/')
  },

  async contarNaoLidas(): Promise<number> {
    const resposta = await apiClient.get<{ total: number }>('/api/notificacoes/nao-lidas/')
    return resposta.total
  },

  marcarLida(id: string): Promise<Notificacao> {
    return apiClient.post<Notificacao>(`/api/notificacoes/${id}/marcar-lida/`)
  },

  async marcarTodasLidas(): Promise<void> {
    await apiClient.post('/api/notificacoes/marcar-todas-lidas/')
  },
}
