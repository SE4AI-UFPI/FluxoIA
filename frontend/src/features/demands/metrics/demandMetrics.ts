import type {
  PrioridadeDemanda,
  ProcessoSupervisao,
  ProcessoStatusApi,
} from '@/features/supervisor/types/supervisor.types'

export type SituacaoPrazo = 'vencido' | 'proximo' | 'no_prazo' | 'sem_prazo'

export const DIAS_ALERTA_PRAZO = 2

/** Demandas concluídas saem da fila de execução do responsável. */
export const STATUS_ENCERRADOS: ProcessoStatusApi[] = [
  'aguardando_validacao',
  'aprovado',
  'publicado',
  'excluido',
]

export interface IndicadoresDemandas {
  pendentes: number
  emExecucao: number
  correcoesSolicitadas: number
  aguardandoHomologacao: number
}

const ORDEM_PRIORIDADE: Record<PrioridadeDemanda, number> = {
  urgente: 0,
  alta: 1,
  media: 2,
  baixa: 3,
}

/** Converte a data (ISO) em dias restantes a partir de hoje. */
function diasRestantes(prazo: string, hoje: Date): number {
  const dataPrazo = new Date(`${prazo}T00:00:00`)
  const referencia = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate())
  return Math.round((dataPrazo.getTime() - referencia.getTime()) / 86_400_000)
}

export function classificarPrazo(prazo: string | null, hoje = new Date()): SituacaoPrazo {
  if (!prazo) return 'sem_prazo'

  const dias = diasRestantes(prazo, hoje)
  if (dias < 0) return 'vencido'
  if (dias <= DIAS_ALERTA_PRAZO) return 'proximo'
  return 'no_prazo'
}

/** Demandas atribuídas ao usuário pelo supervisor (responsável diferente do criador). */
export function filtrarDemandasAtribuidas(
  processos: ProcessoSupervisao[],
  usuarioId: string,
): ProcessoSupervisao[] {
  return processos.filter(
    (processo) => processo.responsavel === usuarioId && processo.criado_por !== usuarioId,
  )
}

/** Processos que o próprio usuário criou (recurso secundário do painel). */
export function filtrarProcessosCriados(
  processos: ProcessoSupervisao[],
  usuarioId: string,
): ProcessoSupervisao[] {
  return processos.filter((processo) => processo.criado_por === usuarioId)
}

export function calcularIndicadoresDemandas(demandas: ProcessoSupervisao[]): IndicadoresDemandas {
  const abertas = demandas.filter((demanda) => !STATUS_ENCERRADOS.includes(demanda.status))

  return {
    pendentes: abertas.filter((demanda) =>
      ['rascunho', 'em_entrevista'].includes(demanda.status),
    ).length,
    emExecucao: abertas.filter((demanda) =>
      ['em_modelagem', 'em_avaliacao'].includes(demanda.status),
    ).length,
    correcoesSolicitadas: demandas.filter(
      (demanda) => demanda.status === 'ajustes_solicitados',
    ).length,
    aguardandoHomologacao: demandas.filter(
      (demanda) => demanda.status === 'aguardando_validacao',
    ).length,
  }
}

/** Ordena por urgência: prazo mais próximo primeiro e, no empate, maior prioridade. */
export function ordenarDemandas(demandas: ProcessoSupervisao[], hoje = new Date()): ProcessoSupervisao[] {
  return [...demandas].sort((a, b) => {
    if (a.prazo && !b.prazo) return -1
    if (!a.prazo && b.prazo) return 1
    if (a.prazo && b.prazo) {
      const diferenca = diasRestantes(a.prazo, hoje) - diasRestantes(b.prazo, hoje)
      if (diferenca !== 0) return diferenca
    }
    return ORDEM_PRIORIDADE[a.prioridade] - ORDEM_PRIORIDADE[b.prioridade]
  })
}

export interface RotuloPrazo {
  texto: string
  destaque: 'vencido' | 'proximo' | 'normal'
}

export interface AlertasDemandas {
  vencidas: ProcessoSupervisao[]
  proximas: ProcessoSupervisao[]
  correcoes: ProcessoSupervisao[]
}

/** Agrupa as demandas que exigem atenção imediata do responsável. */
export function agruparAlertas(demandas: ProcessoSupervisao[], hoje = new Date()): AlertasDemandas {
  const porPrazo = (situacao: SituacaoPrazo) =>
    demandas.filter((demanda) => classificarPrazo(demanda.prazo, hoje) === situacao)

  return {
    vencidas: porPrazo('vencido'),
    proximas: porPrazo('proximo'),
    correcoes: demandas.filter((demanda) => demanda.status === 'ajustes_solicitados'),
  }
}

export function descreverPrazo(prazo: string | null, hoje = new Date()): RotuloPrazo {
  const situacao = classificarPrazo(prazo, hoje)

  if (situacao === 'sem_prazo') return { texto: 'Sem prazo', destaque: 'normal' }

  const dataFormatada = new Date(`${prazo}T00:00:00`).toLocaleDateString('pt-BR')
  const dias = diasRestantes(prazo as string, hoje)

  if (situacao === 'vencido') {
    return { texto: `${dataFormatada} · ${Math.abs(dias)}d em atraso`, destaque: 'vencido' }
  }
  if (situacao === 'proximo') {
    return {
      texto: `${dataFormatada} · ${dias === 0 ? 'vence hoje' : `faltam ${dias}d`}`,
      destaque: 'proximo',
    }
  }
  return { texto: dataFormatada, destaque: 'normal' }
}
