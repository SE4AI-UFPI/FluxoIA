import { ClipboardList, Loader2, RotateCcw, ShieldCheck } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import type { IndicadoresDemandas } from '../metrics/demandMetrics'

interface DemandIndicatorsProps {
  indicadores: IndicadoresDemandas
}

export function DemandIndicators({ indicadores }: DemandIndicatorsProps) {
  const cartoes = [
    {
      titulo: 'Demandas Pendentes',
      valor: indicadores.pendentes,
      descricao: 'Aguardando início do mapeamento',
      Icone: ClipboardList,
      cor: 'text-fx-azul',
    },
    {
      titulo: 'Em Execução',
      valor: indicadores.emExecucao,
      descricao: 'Em modelagem ou avaliação',
      Icone: Loader2,
      cor: 'text-fx-azul',
    },
    {
      titulo: 'Correções Solicitadas',
      valor: indicadores.correcoesSolicitadas,
      descricao: 'Requerem ajuste do responsável',
      Icone: RotateCcw,
      cor: 'text-fx-alerta',
    },
    {
      titulo: 'Aguardando Homologação',
      valor: indicadores.aguardandoHomologacao,
      descricao: 'Em análise da supervisão',
      Icone: ShieldCheck,
      cor: 'text-fx-sucesso',
    },
  ]

  return (
    <section aria-label="Indicadores de demandas" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {cartoes.map(({ titulo, valor, descricao, Icone, cor }) => (
        <Card key={titulo}>
          <CardContent className="flex items-start justify-between gap-3 pt-5">
            <div className="min-w-0">
              <p className="text-xs font-semibold uppercase tracking-wide text-fx-cinza">{titulo}</p>
              <p className="mt-2 text-3xl font-semibold text-fx-marinho">{valor}</p>
              <p className="mt-1 truncate text-[11px] text-fx-cinza">{descricao}</p>
            </div>
            <Icone className={`h-5 w-5 shrink-0 ${cor}`} aria-hidden="true" />
          </CardContent>
        </Card>
      ))}
    </section>
  )
}
