import * as React from 'react'
import { fetchProcessosSupervisao } from '@/features/supervisor/services/supervisor.service'
import type { ProcessoSupervisao } from '@/features/supervisor/types/supervisor.types'
import {
  calcularIndicadoresGovernanca,
  montarFilaValidacao,
  type IndicadoresGovernanca,
} from '../metrics/coordinatorMetrics'

interface EstadoCoordenador {
  processos: ProcessoSupervisao[]
  fila: ProcessoSupervisao[]
  indicadores: IndicadoresGovernanca
  carregando: boolean
  erro: string | null
  recarregar: () => void
}

const INDICADORES_VAZIOS: IndicadoresGovernanca = {
  aguardandoValidacao: 0,
  validados: 0,
  ajustesSolicitados: 0,
  publicados: 0,
}

export function useCoordinatorDashboard(coordenadorNome: string): EstadoCoordenador {
  const [processos, setProcessos] = React.useState<ProcessoSupervisao[]>([])
  const [carregando, setCarregando] = React.useState(true)
  const [erro, setErro] = React.useState<string | null>(null)
  const [versao, setVersao] = React.useState(0)

  React.useEffect(() => {
    let ativo = true
    setCarregando(true)
    setErro(null)

    fetchProcessosSupervisao()
      .then((dados) => {
        if (ativo) setProcessos(dados)
      })
      .catch((causa: unknown) => {
        if (!ativo) return
        setErro(
          causa instanceof Error
            ? causa.message
            : 'Não foi possível carregar os processos do seu escopo.',
        )
        setProcessos([])
      })
      .finally(() => {
        if (ativo) setCarregando(false)
      })

    return () => {
      ativo = false
    }
  }, [versao])

  const fila = React.useMemo(() => montarFilaValidacao(processos), [processos])
  const indicadores = React.useMemo(
    () =>
      processos.length === 0
        ? INDICADORES_VAZIOS
        : calcularIndicadoresGovernanca(processos, coordenadorNome),
    [processos, coordenadorNome],
  )

  return {
    processos,
    fila,
    indicadores,
    carregando,
    erro,
    recarregar: () => setVersao((atual) => atual + 1),
  }
}
