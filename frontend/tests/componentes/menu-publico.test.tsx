import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { MenuPublico } from '@/features/navigation/public-menu'

function renderizar() {
  return render(
    <MemoryRouter initialEntries={['/orientacoes']}>
      <MenuPublico />
    </MemoryRouter>,
  )
}

describe('Menu do modo sem login', () => {
  it('exibe a área de Orientações', () => {
    renderizar()

    expect(screen.getByRole('link', { name: /orientações/i })).toBeTruthy()
  })

  it('não exibe nenhum item restrito a usuários autenticados', () => {
    renderizar()

    const rotulosRestritos = [
      /mapear processo/i,
      /visualizador bpmn/i,
      /governança/i,
      /validação institucional/i,
      /relatórios/i,
      /gestão de usuários/i,
      /perfis e permissões/i,
      /setores/i,
      /auditoria/i,
      /configurações do sistema/i,
      /perguntas da entrevista/i,
      /nova demanda/i,
    ]

    for (const rotulo of rotulosRestritos) {
      expect(screen.queryByRole('link', { name: rotulo })).toBeNull()
    }
  })

  it('oferece o caminho de volta ao acesso institucional', () => {
    renderizar()

    expect(screen.getByRole('link', { name: /acesso institucional/i })).toBeTruthy()
  })
})
