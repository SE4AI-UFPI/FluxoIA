import { BadgeCheck, Clock3, RotateCcw, Stamp } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import type { IndicadoresGovernanca } from '../metrics/coordinatorMetrics'

interface GovernanceIndicatorsProps {
  indicadores: IndicadoresGovernanca
}

interface CartaoIndicador {
  titulo: string
  valor: number
  descricao: string
  Icone: typeof Stamp
  cor: string
}

export function GovernanceIndicators({ indicadores }: GovernanceIndicatorsProps) {
  const cartoes: CartaoIndicador[] = [
    {
      titulo: 'Aguardando Validação',
      valor: indicadores.aguardandoValidacao,
      descricao: 'Homologados pelo supervisor',
      Icone: Clock3,
      cor: 'text-fx-alerta',
    },
    {
      titulo: 'Validados',
      valor: indicadores.validados,
      descricao: 'Validações concluídas por você',
      Icone: BadgeCheck,
      cor: 'text-fx-sucesso',
    },
    {
      titulo: 'Ajustes Solicitados',
      valor: indicadores.ajustesSolicitados,
      descricao: 'Devolvidos para correção',
      Icone: RotateCcw,
      cor: 'text-fx-alerta',
    },
    {
      titulo: 'Publicados',
      valor: indicadores.publicados,
      descricao: 'Processos oficiais no seu escopo',
      Icone: Stamp,
      cor: 'text-fx-azul',
    },
  ]

  return (
    <section aria-label="Indicadores de governança" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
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
