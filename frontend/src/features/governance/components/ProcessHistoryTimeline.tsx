import * as React from 'react'
import { AlertCircle, CheckCircle2, Clock, FileText, RotateCcw, Send, UserCheck } from 'lucide-react'
import { historicoService } from '@/services/historicoService'
import type { EventoHistorico, TipoEventoProcesso } from '@/types/historico'

const ICONES: Record<TipoEventoProcesso, typeof FileText> = {
  criacao: FileText,
  atribuicao: UserCheck,
  alteracao: FileText,
  envio: Send,
  correcao: RotateCcw,
  homologacao: CheckCircle2,
  validacao: CheckCircle2,
  exclusao: AlertCircle,
}

const CORES: Record<TipoEventoProcesso, string> = {
  criacao: 'text-fx-cinza',
  atribuicao: 'text-fx-azul',
  alteracao: 'text-fx-cinza',
  envio: 'text-fx-azul',
  correcao: 'text-fx-alerta',
  homologacao: 'text-fx-sucesso',
  validacao: 'text-fx-sucesso',
  exclusao: 'text-fx-alerta',
}

interface ProcessHistoryTimelineProps {
  processoId: string
}

/** Trilha de auditoria do processo: criação, atribuição, correções, homologações e validações. */
export function ProcessHistoryTimeline({ processoId }: ProcessHistoryTimelineProps) {
  const [eventos, setEventos] = React.useState<EventoHistorico[]>([])
  const [carregando, setCarregando] = React.useState(true)
  const [erro, setErro] = React.useState<string | null>(null)

  React.useEffect(() => {
    let ativo = true
    setCarregando(true)

    historicoService
      .listar(processoId)
      .then((dados) => {
        if (!ativo) return
        setEventos(dados)
        setErro(null)
      })
      .catch((falha: unknown) => {
        if (!ativo) return
        setErro(falha instanceof Error ? falha.message : 'Não foi possível carregar o histórico.')
      })
      .finally(() => {
        if (ativo) setCarregando(false)
      })

    return () => {
      ativo = false
    }
  }, [processoId])

  if (carregando) {
    return <p className="text-xs text-fx-cinza">Carregando histórico...</p>
  }

  if (erro) {
    return <p className="text-xs text-fx-alerta">{erro}</p>
  }

  if (eventos.length === 0) {
    return <p className="text-xs text-fx-cinza">Nenhum evento registrado para este processo.</p>
  }

  return (
    <ol className="space-y-3">
      {eventos.map((evento) => {
        const Icone = ICONES[evento.tipo] ?? FileText
        return (
          <li key={evento.id} className="flex gap-3">
            <span className="mt-0.5">
              <Icone className={`h-4 w-4 ${CORES[evento.tipo] ?? 'text-fx-cinza'}`} aria-hidden="true" />
            </span>
            <div className="min-w-0 space-y-0.5">
              <p className="text-xs font-semibold text-fx-marinho">{evento.tipo_label}</p>
              <p className="whitespace-pre-line text-xs text-fx-grafite">{evento.descricao}</p>
              <p className="flex flex-wrap items-center gap-2 text-[11px] text-fx-cinza">
                <span>{evento.autor_nome || 'Sistema'}</span>
                {evento.autor_papel_label && <span>· {evento.autor_papel_label}</span>}
                <span className="flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  {new Date(evento.criado_em).toLocaleString('pt-BR')}
                </span>
              </p>
            </div>
          </li>
        )
      })}
    </ol>
  )
}
