import { afterEach } from 'vitest'
import { cleanup } from '@testing-library/react'

/**
 * Setup dos testes de componente.
 *
 * Com `globals: false`, o Vitest não registra o auto-cleanup do Testing Library:
 * sem isso, o DOM de um teste vaza para o seguinte e as consultas por papel
 * passam a encontrar elementos duplicados.
 */
afterEach(() => {
  cleanup()
})
