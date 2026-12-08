import { apiClient } from '@/services/apiClient'
import type {
  AceitarConvitePayload,
  AtualizarConfiguracaoPayload,
  ConfiguracaoSistema,
  ConvitePublico,
  ConviteUsuario,
  EventoAuditoria,
  NovoConvitePayload,
  PerfilAcesso,
  ResumoAdministrativo,
  SetorAgregado,
} from '@/types/admin'
import type { AuthTokensResponse } from '@/types/auth'

export const adminService = {
  resumo(): Promise<ResumoAdministrativo> {
    return apiClient.get<ResumoAdministrativo>('/api/admin/resumo/')
  },

  perfis(): Promise<PerfilAcesso[]> {
    return apiClient.get<PerfilAcesso[]>('/api/admin/perfis/')
  },

  setores(): Promise<SetorAgregado[]> {
    return apiClient.get<SetorAgregado[]>('/api/admin/setores/')
  },

  auditoria(params: { categoria?: string; q?: string } = {}): Promise<EventoAuditoria[]> {
    const search = new URLSearchParams()
    if (params.categoria) search.set('categoria', params.categoria)
    if (params.q) search.set('q', params.q)
    const query = search.toString()
    return apiClient.get<EventoAuditoria[]>(`/api/admin/auditoria/${query ? `?${query}` : ''}`)
  },

  configuracoes(): Promise<ConfiguracaoSistema> {
    return apiClient.get<ConfiguracaoSistema>('/api/admin/configuracoes/')
  },

  atualizarConfiguracoes(payload: AtualizarConfiguracaoPayload): Promise<ConfiguracaoSistema> {
    return apiClient.patch<ConfiguracaoSistema>('/api/admin/configuracoes/', payload)
  },

  listarConvites(): Promise<ConviteUsuario[]> {
    return apiClient.get<ConviteUsuario[]>('/api/convites/')
  },

  criarConvite(payload: NovoConvitePayload): Promise<ConviteUsuario> {
    return apiClient.post<ConviteUsuario>('/api/convites/', payload)
  },

  reenviarConvite(id: string): Promise<ConviteUsuario> {
    return apiClient.post<ConviteUsuario>(`/api/convites/${id}/reenviar/`)
  },

  cancelarConvite(id: string): Promise<ConviteUsuario> {
    return apiClient.post<ConviteUsuario>(`/api/convites/${id}/cancelar/`)
  },

  consultarConvitePublico(token: string): Promise<ConvitePublico> {
    return apiClient.get<ConvitePublico>(`/api/convites/publico/${encodeURIComponent(token)}/`)
  },

  aceitarConvite(payload: AceitarConvitePayload): Promise<AuthTokensResponse> {
    return apiClient.post<AuthTokensResponse>('/api/convites/aceitar/', payload)
  },
}
