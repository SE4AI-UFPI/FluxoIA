import { ArrowRight, Eye } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { PrioridadeDemanda, ProcessoSupervisao, ProcessoStatusApi } from '@/features/supervisor/types/supervisor.types'
import { classificarPrazo, descreverPrazo, type SituacaoPrazo } from '../metrics/demandMetrics'

type VarianteBadge = 'default' | 'secondary' | 'success' | 'warning' | 'outline'

const STATUS_LABEL: Record<ProcessoStatusApi, string> = {
  rascunho: 'Aguardando início',
  em_entrevista: 'Em Entrevista',
  em_modelagem: 'Em Execução',
  em_avaliacao: 'Em Avaliação',
  ajustes_solicitados: 'Correção Solicitada',
  aguardando_validacao: 'Aguardando Homologação',
  aprovado: 'Homologado pelo Supervisor',
  publicado: 'Validado',
  excluido: 'Excluído',
}

const STATUS_VARIANTE: Record<ProcessoStatusApi, VarianteBadge> = {
  rascunho: 'secondary',
  em_entrevista: 'secondary',
  em_modelagem: 'default',
  em_avaliacao: 'default',
  ajustes_solicitados: 'warning',
  aguardando_validacao: 'success',
  aprovado: 'success',
  publicado: 'success',
  excluido: 'outline',
}

const PRIORIDADE_VARIANTE: Record<PrioridadeDemanda, VarianteBadge> = {
  urgente: 'warning',
  alta: 'default',
  media: 'secondary',
  baixa: 'outline',
}

const PRIORIDADE_LABEL: Record<PrioridadeDemanda, string> = {
  urgente: 'Urgente',
  alta: 'Alta',
  media: 'Média',
  baixa: 'Baixa',
}

const COR_PRAZO: Record<SituacaoPrazo, string> = {
  vencido: 'text-fx-alerta font-semibold',
  proximo: 'text-fx-alerta',
  no_prazo: 'text-fx-grafite',
  sem_prazo: 'text-fx-cinza',
}

interface DemandsTableProps {
  demandas: ProcessoSupervisao[]
  carregando: boolean
  onAbrir: (processo: ProcessoSupervisao) => void
}

export function DemandsTable({ demandas, carregando, onAbrir }: DemandsTableProps) {
  if (carregando) {
    return <p className="py-8 text-sm text-fx-cinza">Carregando demandas...</p>
  }

  if (demandas.length === 0) {
    return (
      <div className="space-y-2 py-8 text-center">
        <p className="text-sm text-fx-cinza">Nenhuma demanda atribuída pelo supervisor.</p>
        <p className="text-xs text-fx-cinza">
          Quando o supervisor atribuir um mapeamento, ele aparecerá aqui e você será notificado.
        </p>
      </div>
    )
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-fx-linha text-xs font-semibold uppercase tracking-wider text-fx-cinza">
            <th scope="col" className="py-2.5 pr-4">Processo</th>
            <th scope="col" className="px-4 py-2.5">Supervisor</th>
            <th scope="col" className="px-4 py-2.5">Prioridade</th>
            <th scope="col" className="px-4 py-2.5">Prazo</th>
            <th scope="col" className="px-4 py-2.5">Status</th>
            <th scope="col" className="py-2.5 pl-4 text-right">Ações</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-fx-linha/70">
          {demandas.map((demanda) => {
            const situacao = classificarPrazo(demanda.prazo)
            const prazo = descreverPrazo(demanda.prazo)
            const destaquePrazo =
              situacao === 'vencido' || situacao === 'proximo'
                ? 'bg-fx-alerta/5'
                : demanda.status === 'ajustes_solicitados'
                  ? 'bg-fx-azul/5'
                  : ''

            return (
              <tr key={demanda.id} className={`hover:bg-fx-nevoa/20 ${destaquePrazo}`}>
                <td className="py-3 pr-4">
                  <p className="font-semibold text-fx-marinho">{demanda.nome}</p>
                  <p className="text-[11px] text-fx-cinza">
                    {demanda.codigo ?? 'S/C'} · {demanda.setor}
                  </p>
                </td>
                <td className="px-4 py-3 text-xs text-fx-grafite">
                  {demanda.criado_por_nome || '—'}
                </td>
                <td className="px-4 py-3">
                  <Badge variant={PRIORIDADE_VARIANTE[demanda.prioridade]}>
                    {PRIORIDADE_LABEL[demanda.prioridade]}
                  </Badge>
                </td>
                <td className={`px-4 py-3 text-xs ${COR_PRAZO[situacao]}`}>{prazo.texto}</td>
                <td className="px-4 py-3">
                  <Badge variant={STATUS_VARIANTE[demanda.status]}>{STATUS_LABEL[demanda.status]}</Badge>
                </td>
                <td className="py-3 pl-4 text-right">
                  <div className="inline-flex items-center gap-1.5">
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8"
                      aria-label={`Visualizar ${demanda.nome}`}
                      title="Visualizar processo"
                      onClick={() => onAbrir(demanda)}
                    >
                      <Eye className="h-4 w-4" />
                    </Button>
                    <Button type="button" size="sm" onClick={() => onAbrir(demanda)}>
                      {demanda.status === 'ajustes_solicitados' ? 'Corrigir' : 'Continuar'}
                      <ArrowRight className="h-3 w-3" />
                    </Button>
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
