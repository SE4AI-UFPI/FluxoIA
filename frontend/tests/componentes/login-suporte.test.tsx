import { act, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { orientacoesService } from '@/services/orientacoesService'
import { LoginPage } from '@/pages/LoginPage'

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ login: vi.fn(), isAuthenticated: false, isLoading: false, logout: vi.fn(), user: null }),
}))

vi.mock('@/services/orientacoesService', () => ({
  orientacoesService: { obterStatus: vi.fn() },
}))

const obterStatus = vi.mocked(orientacoesService.obterStatus)

function renderizarLogin() {
  return render(
    <MemoryRouter>
      <LoginPage />
    </MemoryRouter>,
  )
}

describe('Login — atalho de Suporte operacional', () => {
  beforeEach(() => {
    obterStatus.mockReset()
  })

  it('mostra o botão quando o serviço está habilitado', async () => {
    obterStatus.mockResolvedValue({ habilitado: true, retencao_dias: 365, max_mensagens: 8 })

    renderizarLogin()

    expect(await screen.findByRole('button', { name: /suporte operacional/i })).toBeTruthy()
  })

  it('não mostra o botão quando a flag está desligada', async () => {
    obterStatus.mockResolvedValue({ habilitado: false, retencao_dias: 365, max_mensagens: 8 })

    renderizarLogin()

    await waitFor(() => expect(obterStatus).toHaveBeenCalled())
    await act(async () => {
      await Promise.resolve()
    })

    expect(screen.queryByRole('button', { name: /suporte operacional/i })).toBeNull()
  })

  it('não mostra o botão quando a consulta de status falha (timeout/erro de rede)', async () => {
    obterStatus.mockRejectedValue(new Error('timeout'))

    renderizarLogin()

    await waitFor(() => expect(obterStatus).toHaveBeenCalled())
    await act(async () => {
      await Promise.resolve()
    })

    expect(screen.queryByRole('button', { name: /suporte operacional/i })).toBeNull()
  })
})
