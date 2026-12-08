import * as React from 'react'
import { fetchProcessosSupervisao } from '@/features/supervisor/services/supervisor.service'
import type { ProcessoSupervisao } from '@/features/supervisor/types/supervisor.types'
import {
  agruparAlertas,
  calcularIndicadoresDemandas,
  filtrarDemandasAtribuidas,
  filtrarProcessosCriados,
  ordenarDemandas,
  type AlertasDemandas,
  type IndicadoresDemandas,
} from '../metrics/demandMetrics'

interface UseDemandsResult {
  demandas: ProcessoSupervisao[]
  processosCriados: ProcessoSupervisao[]
  indicadores: IndicadoresDemandas
  alertas: AlertasDemandas
  carregando: boolean
  erro: string | null
  recarregar: () => void
}

const INDICADORES_VAZIOS: IndicadoresDemandas = {
  pendentes: 0,
  emExecucao: 0,
  correcoesSolicitadas: 0,
  aguardandoHomologacao: 0,
}

export function useDemands(usuarioId: string): UseDemandsResult {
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
          causa instanceof Error ? causa.message : 'Não foi possível carregar suas demandas.',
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

  const demandas = React.useMemo(
    () => ordenarDemandas(filtrarDemandasAtribuidas(processos, usuarioId)),
    [processos, usuarioId],
  )
  const processosCriados = React.useMemo(
    () => filtrarProcessosCriados(processos, usuarioId),
    [processos, usuarioId],
  )
  const indicadores = React.useMemo(
    () => (demandas.length === 0 ? INDICADORES_VAZIOS : calcularIndicadoresDemandas(demandas)),
    [demandas],
  )
  const alertas = React.useMemo(() => agruparAlertas(demandas), [demandas])

  return {
    demandas,
    processosCriados,
    indicadores,
    alertas,
    carregando,
    erro,
    recarregar: () => setVersao((atual) => atual + 1),
  }
}
