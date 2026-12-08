import type {
  RespostaOrientacao,
  StatusOrientacoes,
} from '@/types/orientacao'

/**
 * Cliente da API pública de Orientações.
 *
 * Não usa o `apiClient` porque essas rotas são anônimas: nenhum token é enviado
 * e o identificador de sessão vai no cabeçalho `X-Sessao-Orientacao` (o backend
 * usa esse valor no rate limit por sessão).
 */
const BASE = '/api/orientacoes/'
const CHAVE_SESSAO = 'fluxoia.orientacoes.sessao'
export const HEADER_SESSAO = 'X-Sessao-Orientacao'

function sessaoAnonima(): string {
  if (typeof window === 'undefined') return 'servidor'

  const existente = window.localStorage.getItem(CHAVE_SESSAO)
  if (existente) return existente

  const identificador =
    typeof crypto !== 'undefined' && 'randomUUID' in crypto
      ? crypto.randomUUID()
      : `s-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`

  window.localStorage.setItem(CHAVE_SESSAO, identificador)
  return identificador
}

async function requisitar<T>(caminho: string, init: RequestInit = {}): Promise<T> {
  const resposta = await fetch(`${BASE}${caminho}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      [HEADER_SESSAO]: sessaoAnonima(),
      ...(init.headers as Record<string, string> | undefined),
    },
  })

  const dados = await resposta.json().catch(() => null)
  if (!resposta.ok) {
    const detalhe =
      dados && typeof dados === 'object' && 'detail' in dados && typeof dados.detail === 'string'
        ? dados.detail
        : `Erro HTTP ${resposta.status}`
    throw new Error(detalhe)
  }

  return dados as T
}

export const orientacoesService = {
  /** Lança em caso de falha — o chamador decide esconder o acesso. */
  obterStatus: (): Promise<StatusOrientacoes> => requisitar<StatusOrientacoes>('status/'),

  consultar: (pergunta: string): Promise<RespostaOrientacao> =>
    requisitar<RespostaOrientacao>('consultas/', {
      method: 'POST',
      body: JSON.stringify({ pergunta, sessao_id: sessaoAnonima() }),
    }),

  continuar: (consultaId: string, mensagem: string): Promise<RespostaOrientacao> =>
    requisitar<RespostaOrientacao>(`consultas/${consultaId}/mensagens/`, {
      method: 'POST',
      body: JSON.stringify({ mensagem }),
    }),

  avaliar: (consultaId: string, util: boolean, motivo = ''): Promise<{ registrado: boolean }> =>
    requisitar<{ registrado: boolean }>(`consultas/${consultaId}/feedback/`, {
      method: 'POST',
      body: JSON.stringify({ util, motivo }),
    }),
}
