import { ArrowRight, Eye, RotateCcw, ShieldCheck } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { ProcessoSupervisao } from '@/features/supervisor/types/supervisor.types'

interface ValidationQueueProps {
  fila: ProcessoSupervisao[]
  carregando: boolean
  onVisualizar: (processo: ProcessoSupervisao) => void
  onValidar: (processo: ProcessoSupervisao) => void
  onSolicitarAjustes: (processo: ProcessoSupervisao) => void
}

function formatarData(valor: string | null): string {
  if (!valor) return '—'
  return new Date(valor).toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function ValidationQueue({
  fila,
  carregando,
  onVisualizar,
  onValidar,
  onSolicitarAjustes,
}: ValidationQueueProps) {
  if (carregando) {
    return <p className="py-8 text-sm text-fx-cinza">Carregando fila de validação...</p>
  }

  if (fila.length === 0) {
    return (
      <div className="space-y-2 py-8 text-center">
        <p className="text-sm text-fx-cinza">
          Nenhum processo homologado aguardando validação no seu escopo.
        </p>
        <p className="text-xs text-fx-cinza">
          Processos homologados pelos supervisores aparecem aqui automaticamente.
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
            <th scope="col" className="px-4 py-2.5">Setor</th>
            <th scope="col" className="px-4 py-2.5">Responsável</th>
            <th scope="col" className="px-4 py-2.5">Homologado por</th>
            <th scope="col" className="py-2.5 pl-4 text-right">Ações</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-fx-linha/70">
          {fila.map((processo) => (
            <tr key={processo.id} className="hover:bg-fx-nevoa/20">
              <td className="py-3 pr-4">
                <p className="font-semibold text-fx-marinho">{processo.nome}</p>
                <p className="text-[11px] text-fx-cinza">
                  {processo.codigo ?? 'S/C'} · v{processo.versao_atual}
                </p>
              </td>
              <td className="px-4 py-3 text-xs text-fx-grafite">{processo.setor}</td>
              <td className="px-4 py-3 text-xs text-fx-grafite">
                {processo.responsavel_nome || processo.criado_por_nome || '—'}
              </td>
              <td className="px-4 py-3 text-xs text-fx-grafite">
                <p className="font-medium">{processo.aprovado_por_nome || '—'}</p>
                <p className="text-[11px] text-fx-cinza">{formatarData(processo.aprovado_em)}</p>
              </td>
              <td className="py-3 pl-4 text-right">
                <div className="inline-flex flex-wrap items-center justify-end gap-1.5">
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8"
                    aria-label={`Visualizar ${processo.nome}`}
                    title="Visualizar processo"
                    onClick={() => onVisualizar(processo)}
                  >
                    <Eye className="h-4 w-4" />
                  </Button>
                  <Button type="button" size="sm" onClick={() => onValidar(processo)}>
                    <ShieldCheck className="h-3.5 w-3.5" />
                    Validar
                    <ArrowRight className="h-3 w-3" />
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => onSolicitarAjustes(processo)}
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    Solicitar Ajustes
                  </Button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function FilaBadge({ total }: { total: number }) {
  return <Badge variant={total > 0 ? 'warning' : 'secondary'}>{total} na fila</Badge>
}
