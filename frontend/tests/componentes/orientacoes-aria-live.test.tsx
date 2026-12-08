import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { OrientacoesPage } from '@/features/orientacoes/pages/OrientacoesPage'
import { orientacoesService } from '@/services/orientacoesService'
import type { RespostaOrientacao } from '@/types/orientacao'

vi.mock('@/services/orientacoesService', () => ({
  orientacoesService: {
    obterStatus: vi.fn(),
    consultar: vi.fn(),
    continuar: vi.fn(),
    avaliar: vi.fn(),
  },
}))

const servico = vi.mocked(orientacoesService)

const RESPOSTA: RespostaOrientacao = {
  consulta_id: 'c1',
  status: 'respondida',
  confianca: 0.9,
  resposta: 'O processo começa no protocolo geral.',
  fontes: [
    {
      processo_id: 'p1',
      processo: 'Abertura de protocolo',
      codigo: 'BPMN-SDU-2026-00001',
      setor: 'SDU: Protocolo',
      versao: '1.0',
      validada_em: '01/12/2026',
      em_revisao: false,
    },
  ],
  evidencias: {
    passos: [
      { ordem: 1, elemento_id: 'e1', nome: 'Receber solicitação', raia: 'SDU: Protocolo' },
      { ordem: 2, elemento_id: 'e2', nome: 'Conferir documentação', raia: 'SDU: Protocolo' },
    ],
    etapa_atual: 'Conferir documentação',
    documentos: [],
    prazo: '',
    condicoes: [],
  },
  opcoes: [],
  em_revisao: false,
  processo: {
    processo_id: 'p1',
    nome: 'Abertura de protocolo',
    codigo: 'BPMN-SDU-2026-00001',
    setor: 'SDU: Protocolo',
    versao: '1.0',
  },
  aviso: '',
  mensagens_restantes: 7,
  consultado_em: '2026-12-08T10:00:00Z',
}

function renderizarPagina() {
  return render(
    <MemoryRouter initialEntries={['/orientacoes']}>
      <OrientacoesPage />
    </MemoryRouter>,
  )
}

describe('Orientações — acessibilidade das mensagens', () => {
  beforeEach(() => {
    servico.obterStatus.mockReset()
    servico.consultar.mockReset()
    servico.continuar.mockReset()
    servico.avaliar.mockReset()
    servico.obterStatus.mockResolvedValue({ habilitado: true, retencao_dias: 365, max_mensagens: 8 })
  })

  it('mantém a lista de mensagens como região viva (aria-live)', async () => {
    servico.consultar.mockResolvedValue(RESPOSTA)

    const { container } = renderizarPagina()

    const campo = await screen.findByLabelText(/descreva sua dúvida/i)
    fireEvent.change(campo, { target: { value: 'como abrir protocolo?' } })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /enviar/i }))
    })

    const regiao = await waitFor(() => {
      const encontrada = container.querySelector('[role="log"]')
      expect(encontrada).toBeTruthy()
      return encontrada as HTMLElement
    })

    expect(regiao.getAttribute('aria-live')).toBe('polite')
    expect(regiao.getAttribute('aria-relevant')).toBe('additions')
    await waitFor(() => {
      expect(regiao.textContent).toContain('O processo começa no protocolo geral.')
    })
  })

  it('destaca a etapa atual dentro da resposta', async () => {
    servico.consultar.mockResolvedValue(RESPOSTA)

    const { container } = renderizarPagina()

    const campo = await screen.findByLabelText(/descreva sua dúvida/i)
    fireEvent.change(campo, { target: { value: 'ja conferi a documentacao' } })

    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: /enviar/i }))
    })

    await waitFor(() => {
      const destacada = container.querySelector('[aria-current="step"]')
      expect(destacada?.textContent).toContain('Conferir documentação')
    })
  })

  it('mostra a tela de indisponível quando o status falha', async () => {
    servico.obterStatus.mockRejectedValue(new Error('offline'))

    renderizarPagina()

    expect(await screen.findByText(/orientações indisponível/i)).toBeTruthy()
  })
})
