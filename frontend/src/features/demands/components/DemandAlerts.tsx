import { AlertTriangle, CalendarClock, RotateCcw } from 'lucide-react'
import type { AlertasDemandas } from '../metrics/demandMetrics'

interface DemandAlertsProps {
  alertas: AlertasDemandas
}

export function DemandAlerts({ alertas }: DemandAlertsProps) {
  const itens = [
    {
      total: alertas.vencidas.length,
      titulo: 'Demanda(s) com prazo vencido',
      descricao: 'Priorize a conclusão ou alinhe um novo prazo com o supervisor.',
      Icone: AlertTriangle,
      classe: 'border-fx-alerta/40 bg-fx-alerta/10 text-fx-alerta',
    },
    {
      total: alertas.proximas.length,
      titulo: 'Demanda(s) próximas do vencimento',
      descricao: 'Prazo em até dois dias — finalize o mapeamento.',
      Icone: CalendarClock,
      classe: 'border-fx-alerta/30 bg-fx-alerta/5 text-fx-alerta',
    },
    {
      total: alertas.correcoes.length,
      titulo: 'Correção(ões) solicitada(s)',
      descricao: 'O supervisor devolveu o processo para ajustes.',
      Icone: RotateCcw,
      classe: 'border-fx-azul/30 bg-fx-azul/5 text-fx-marinho',
    },
  ].filter((item) => item.total > 0)

  if (itens.length === 0) return null

  return (
    <section aria-label="Alertas das demandas" className="space-y-2">
      {itens.map(({ total, titulo, descricao, Icone, classe }) => (
        <div
          key={titulo}
          role="status"
          className={`flex items-start gap-2 rounded-sm border px-3.5 py-2.5 text-sm ${classe}`}
        >
          <Icone className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            <strong className="font-semibold">{total} · {titulo}</strong>
            <span className="ml-1 text-xs opacity-90">{descricao}</span>
          </span>
        </div>
      ))}
    </section>
  )
}
