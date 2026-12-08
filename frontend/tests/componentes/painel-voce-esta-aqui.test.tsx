import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { PainelVoceEstaAqui } from '@/features/orientacoes/components/PainelVoceEstaAqui'
import type { PassoOrientacao } from '@/types/orientacao'

const PASSOS: PassoOrientacao[] = [
  { ordem: 1, elemento_id: 'e1', nome: 'Receber solicitação', raia: 'SDU: Protocolo' },
  { ordem: 2, elemento_id: 'e2', nome: 'Conferir documentação', raia: 'SDU: Protocolo' },
  { ordem: 3, elemento_id: 'e3', nome: 'Analisar mérito', raia: 'SDU: Análise Técnica' },
]

describe('Painel "Você está aqui"', () => {
  it('destaca a etapa atual com aria-current="step"', () => {
    const { container } = render(
      <PainelVoceEstaAqui passos={PASSOS} etapaAtual="Conferir documentação" />,
    )

    const destacada = container.querySelector('[aria-current="step"]')
    expect(destacada).toBeTruthy()
    expect(destacada?.textContent).toContain('Conferir documentação')
    expect(destacada?.getAttribute('data-etapa-atual')).toBe('true')
    expect(screen.getByText(/etapa atual/i)).toBeTruthy()
  })

  it('destaca apenas uma etapa', () => {
    const { container } = render(
      <PainelVoceEstaAqui passos={PASSOS} etapaAtual="Analisar mérito" />,
    )

    expect(container.querySelectorAll('[aria-current="step"]')).toHaveLength(1)
  })

  it('lista todas as etapas na ordem publicada', () => {
    const { container } = render(
      <PainelVoceEstaAqui passos={PASSOS} etapaAtual="Receber solicitação" />,
    )

    const itens = container.querySelectorAll('li')
    expect(itens).toHaveLength(3)
    expect(itens[0].textContent).toContain('Receber solicitação')
    expect(itens[2].textContent).toContain('Analisar mérito')
  })

  it('mostra o fluxo sem destaque quando não identifica a etapa', () => {
    const { container } = render(<PainelVoceEstaAqui passos={PASSOS} />)

    expect(container.querySelectorAll('[aria-current="step"]')).toHaveLength(0)
    expect(screen.queryByText(/etapa atual/i)).toBeNull()
    expect(screen.getByText(/não consegui identificar em que etapa você está/i)).toBeTruthy()
  })
})
