import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { FontesOficiais } from '@/features/orientacoes/components/FontesOficiais'
import type { FonteOrientacao } from '@/types/orientacao'

const FONTES: FonteOrientacao[] = [
  {
    processo_id: 'p1',
    processo: 'Autorização de uso de via pública para eventos',
    codigo: 'BPMN-SDU-2026-00010',
    setor: 'SDU: Licenciamento',
    versao: '1.0',
    validada_em: '01/12/2026',
    em_revisao: false,
  },
]

describe('FontesOficiais', () => {
  it('exibe processo, versão e data de validação', () => {
    render(<FontesOficiais fontes={FONTES} />)

    expect(screen.getByText(/autorização de uso de via pública para eventos/i)).toBeTruthy()
    expect(screen.getByText(/versão/i)).toBeTruthy()
    expect(screen.getByText(/01\/12\/2026/)).toBeTruthy()
  })

  it('avisa quando o processo está em revisão', () => {
    render(<FontesOficiais fontes={FONTES} emRevisao />)

    expect(screen.getByText(/está em revisão interna/i)).toBeTruthy()
  })

  it('não expõe o vínculo com o trecho da entrevista para visitantes anônimos', () => {
    render(<FontesOficiais fontes={FONTES} />)

    expect(screen.queryByText(/trecho da entrevista/i)).toBeNull()
    expect(screen.queryByRole('link', { name: /entrevista/i })).toBeNull()
  })
})
