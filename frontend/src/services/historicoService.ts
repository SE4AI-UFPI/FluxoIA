import { apiClient } from '@/services/apiClient'
import type { EventoHistorico } from '@/types/historico'

export const historicoService = {
  listar(processoId: string): Promise<EventoHistorico[]> {
    return apiClient.get<EventoHistorico[]>(`/api/processos/${processoId}/historico/`)
  },
}
