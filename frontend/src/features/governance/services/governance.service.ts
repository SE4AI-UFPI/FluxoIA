import { apiClient } from '@/services/apiClient'

import type { PrioridadeDemanda } from '@/features/supervisor/types/supervisor.types'

export interface ResponsavelDisponivel {
  id: string
  nome: string
  email: string
  setor: string
}

export interface NovaDemandaPayload {
  nome: string
  setor: string
  objetivo: string
  descricao?: string
  responsavel: string
  prioridade: PrioridadeDemanda
  prazo: string
}

export const governanceService = {
  listarResponsaveis(): Promise<ResponsavelDisponivel[]> {
    return apiClient.get<ResponsavelDisponivel[]>('/api/processos/responsaveis-disponiveis/')
  },

  criarDemanda(payload: NovaDemandaPayload): Promise<{ id: string; codigo: string | null }> {
    return apiClient.post<{ id: string; codigo: string | null }>('/api/processos/', payload)
  },
}
