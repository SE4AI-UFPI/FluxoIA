import type { ProcessoSupervisao } from '@/features/supervisor/types/supervisor.types'

export interface IndicadoresGovernanca {
  aguardandoValidacao: number
  validados: number
  ajustesSolicitados: number
  publicados: number
}

/**
 * Indicadores do painel do coordenador.
 *
 * No domínio atual, "validado" é o estado final do processo (publicado) após a
 * decisão do coordenador. Por isso:
 * - validados: processos que este coordenador concluiu;
 * - publicados: total oficial do escopo, incluindo validações de outros coordenadores.
 */
export function calcularIndicadoresGovernanca(
  processos: ProcessoSupervisao[],
  coordenadorNome: string,
): IndicadoresGovernanca {
  const publicados = processos.filter((processo) => processo.status === 'publicado')

  return {
    aguardandoValidacao: processos.filter((processo) => processo.status === 'aprovado').length,
    validados: publicados.filter((processo) => processo.publicado_por_nome === coordenadorNome).length,
    ajustesSolicitados: processos.filter(
      (processo) => processo.status === 'ajustes_solicitados',
    ).length,
    publicados: publicados.length,
  }
}

/** Fila de validação: homologados pelo supervisor, do mais antigo para o mais recente. */
export function montarFilaValidacao(processos: ProcessoSupervisao[]): ProcessoSupervisao[] {
  return processos
    .filter((processo) => processo.status === 'aprovado')
    .sort((a, b) => {
      const dataA = new Date(a.aprovado_em ?? a.atualizado_em).getTime()
      const dataB = new Date(b.aprovado_em ?? b.atualizado_em).getTime()
      return dataA - dataB
    })
}
