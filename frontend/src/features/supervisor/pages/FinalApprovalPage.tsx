import * as React from 'react'
import { AlertCircle, ArrowLeft, CheckCircle2, Loader2, Stamp, Undo2 } from 'lucide-react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { useAuth } from '@/contexts/AuthContext'
import { ProcessHistoryTimeline } from '@/features/governance/components/ProcessHistoryTimeline'
import { PAPEL_LABEL } from '@/types/auth'
import { BPMNReviewPanel } from '../components/BPMNReviewPanel'
import { RevisionTimeline } from '../components/RevisionTimeline'
import { useSupervisorDashboard } from '../hooks/useSupervisorDashboard'
import {
  devolverParaSupervisao,
  PARECER_MINIMO_DEVOLUCAO,
  publicarProcesso,
} from '../services/final-approval.service'
import { PendingProcessesPage } from './PendingProcessesPage'
import type { ProcessoSupervisao } from '../types/supervisor.types'

type Aba = 'aguardando' | 'publicados'

function formatarData(valor: string | null): string {
  return valor ? new Date(valor).toLocaleString('pt-BR') : '—'
}

/**
 * Etapa final da governança: o coordenador confere o que o supervisor homologou
 * e dá o aval que publica o mapeamento, ou o devolve à supervisão.
 */
export function FinalApprovalPage() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const { user, logout } = useAuth()
  const { processos, carregando, erro, recarregar } = useSupervisorDashboard()

  const [aba, setAba] = React.useState<Aba>('aguardando')
  const [aviso, setAviso] = React.useState<string | null>(null)

  const aguardando = React.useMemo(
    () => processos.filter((item) => item.status === 'aprovado'),
    [processos],
  )
  const publicados = React.useMemo(
    () => processos.filter((item) => item.status === 'publicado'),
    [processos],
  )

  const processoId = searchParams.get('processo')
  const selecionado = React.useMemo(
    () => processos.find((item) => item.id === processoId) ?? null,
    [processos, processoId],
  )

  // Ao abrir um processo (pela lista ou vindo do painel inicial), leva direto ao diagrama e à decisão.
  const detalheRef = React.useRef<HTMLDivElement>(null)
  const selecionadoId = selecionado?.id
  React.useEffect(() => {
    if (selecionadoId) detalheRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [selecionadoId])

  function selecionar(processo: ProcessoSupervisao) {
    setAviso(null)
    setAba(processo.status === 'publicado' ? 'publicados' : 'aguardando')
    setSearchParams({ processo: processo.id })
  }

  function concluir(mensagem: string) {
    setSearchParams({})
    recarregar()
    setAviso(mensagem)
  }

  return (
    <div className="min-h-screen bg-fx-fundo text-fx-grafite">
      <header className="border-b border-fx-linha bg-fx-papel">
        <div className="mx-auto flex min-h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-9 w-9"
              aria-label="Voltar ao painel"
              onClick={() => navigate('/')}
            >
              <ArrowLeft className="h-4 w-4" />
            </Button>
            <img src="/logo/fluxoia-horizontal-cor.svg" alt="FluxoIA" className="h-8 w-auto select-none" />
          </div>
          <div className="flex items-center gap-3">
            <div className="hidden flex-col items-end sm:flex">
              <span className="text-sm font-semibold text-fx-marinho">{user?.nome}</span>
              <span className="text-xs text-fx-cinza">{user?.email}</span>
            </div>
            {user && <Badge variant="secondary">{PAPEL_LABEL[user.papel]}</Badge>}
            <Button variant="outline" size="sm" onClick={logout}>
              Sair
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl space-y-5 px-4 py-6 sm:px-6 sm:py-8">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="space-y-1.5">
            <p className="text-xs font-semibold uppercase tracking-wider text-fx-cinza">
              Coordenação
            </p>
            <h1 className="font-serif text-3xl font-semibold leading-tight text-fx-marinho">
              Validação Institucional
            </h1>
            <p className="max-w-2xl text-sm text-fx-cinza">
              Processos homologados pelos supervisores do seu escopo. Valide a conformidade
              institucional ou solicite ajustes com justificativa obrigatória.
            </p>
          </div>
          <div className="flex gap-1.5" role="tablist" aria-label="Filtro de processos">
            <Button
              type="button"
              size="sm"
              variant={aba === 'aguardando' ? 'default' : 'outline'}
              role="tab"
              aria-selected={aba === 'aguardando'}
              onClick={() => setAba('aguardando')}
            >
              Aguardando validação ({aguardando.length})
            </Button>
            <Button
              type="button"
              size="sm"
              variant={aba === 'publicados' ? 'default' : 'outline'}
              role="tab"
              aria-selected={aba === 'publicados'}
              onClick={() => setAba('publicados')}
            >
              Validados ({publicados.length})
            </Button>
          </div>
        </div>

        {erro && (
          <div role="alert" className="rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-4 py-3 text-sm text-fx-alerta">
            {erro}
          </div>
        )}
        {aviso && (
          <div role="status" className="flex items-start gap-2 rounded-sm border border-fx-sucesso/40 bg-fx-sucesso/10 px-3.5 py-3 text-sm text-fx-sucesso">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            {aviso}
          </div>
        )}

        <PendingProcessesPage
          processos={aba === 'aguardando' ? aguardando : publicados}
          onAnalisar={selecionar}
          statusAcionavel="aprovado"
          carregando={carregando}
              titulo={aba === 'aguardando' ? 'Aguardando sua validação' : 'Processos validados'}
          descricao={
            aba === 'aguardando'
              ? 'Homologados pela supervisão nos setores que você coordena.'
              : 'Mapeamentos validados, com PDF oficial disponível.'
          }
        />

        {!selecionado && (
          <Card>
            <CardContent className="flex items-center gap-2 py-8 text-sm text-fx-cinza">
              <AlertCircle className="h-4 w-4" />
              Selecione um processo na lista para conferir o diagrama e dar o aval final.
            </CardContent>
          </Card>
        )}

        {selecionado && (
          <div ref={detalheRef} className="scroll-mt-4 space-y-5">
            <BPMNReviewPanel processo={selecionado} onFechar={() => setSearchParams({})} />

            {selecionado.status === 'aprovado' ? (
              <DecisaoFinal
                key={selecionado.id}
                processo={selecionado}
                focoAjustes={searchParams.get('acao') === 'ajustes'}
                onConcluido={concluir}
              />
            ) : (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">
                    {selecionado.status === 'publicado' ? 'Processo publicado' : 'Sem decisão pendente'}
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-0 text-sm text-fx-cinza">
                  {selecionado.status === 'publicado' ? (
                    <p>
                      Publicado por <strong>{selecionado.publicado_por_nome || '—'}</strong> em{' '}
                      {formatarData(selecionado.publicado_em)}. Homologado por{' '}
                      <strong>{selecionado.aprovado_por_nome || '—'}</strong>.
                    </p>
                  ) : (
                    <p>
                      Este processo não está homologado pela supervisão e não aguarda o seu aval.
                    </p>
                  )}
                </CardContent>
              </Card>
            )}

            <RevisionTimeline processo={selecionado} />
          </div>
        )}
      </main>
    </div>
  )
}

function DecisaoFinal({
  processo,
  focoAjustes = false,
  onConcluido,
}: {
  processo: ProcessoSupervisao
  focoAjustes?: boolean
  onConcluido: (mensagem: string) => void
}) {
  const [parecer, setParecer] = React.useState('')
  const [confirmandoPublicacao, setConfirmandoPublicacao] = React.useState(false)
  const [enviando, setEnviando] = React.useState<'publicar' | 'devolver' | null>(null)
  const [erro, setErro] = React.useState<string | null>(null)

  const homologacao = (processo.revisoes_governanca ?? []).find(
    (revisao) => revisao.etapa === 'supervisao' && revisao.decisao === 'aprovado',
  )

  async function executar(acao: 'publicar' | 'devolver') {
    const texto = parecer.trim()
    if (acao === 'devolver' && texto.length < PARECER_MINIMO_DEVOLUCAO) {
      setErro(
        `Explique ao supervisor o motivo da devolução (mínimo de ${PARECER_MINIMO_DEVOLUCAO} caracteres).`,
      )
      return
    }

    setEnviando(acao)
    setErro(null)
    try {
      if (acao === 'publicar') {
        await publicarProcesso(processo.id, texto)
        onConcluido(`"${processo.nome}" foi validado e publicado. O PDF oficial já pode ser gerado.`)
      } else {
        await devolverParaSupervisao(processo.id, texto)
        onConcluido(`"${processo.nome}" voltou para a fila de homologação da supervisão.`)
      }
    } catch (causa) {
      setErro(causa instanceof Error ? causa.message : 'Não foi possível registrar a decisão.')
      setConfirmandoPublicacao(false)
    } finally {
      setEnviando(null)
    }
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">Validação final</CardTitle>
        <p className="text-xs text-fx-cinza">
          Homologado por <strong>{processo.aprovado_por_nome || '—'}</strong> em{' '}
          {formatarData(processo.aprovado_em)}. Sua decisão fica registrada na auditoria.
        </p>
      </CardHeader>
      <CardContent className="space-y-3 pt-0">
        {homologacao?.parecer && (
          <blockquote className="rounded-sm border-l-2 border-fx-sucesso bg-fx-sucesso/5 px-3 py-2 text-sm text-fx-grafite">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-fx-cinza">
              Parecer da supervisão
            </p>
            <p className="mt-1 whitespace-pre-line">{homologacao.parecer}</p>
          </blockquote>
        )}

        <details className="rounded-sm border border-fx-linha bg-white px-3 py-2">
          <summary className="cursor-pointer text-xs font-semibold text-fx-marinho">
            Histórico do fluxo de aprovação
          </summary>
          <div className="pt-3">
            <ProcessHistoryTimeline processoId={processo.id} />
          </div>
        </details>

        <div className="space-y-1.5">
          <Label htmlFor="parecer-coordenador">Parecer do coordenador</Label>
          <textarea
            id="parecer-coordenador"
            value={parecer}
            autoFocus={focoAjustes}
            onChange={(event) => {
              setParecer(event.target.value)
              setErro(null)
            }}
            rows={4}
            placeholder="Opcional para publicar. Obrigatório para devolver: diga ao supervisor o que precisa ser revisto."
            className="w-full resize-y rounded-sm border border-fx-linha bg-white px-3 py-2 text-sm text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul"
          />
        </div>

        {erro && (
          <p role="alert" className="flex items-start gap-2 rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-3 py-2 text-xs text-fx-alerta">
            <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            {erro}
          </p>
        )}

        {confirmandoPublicacao ? (
          <div className="space-y-2 rounded-sm border border-fx-marinho/30 bg-fx-nevoa px-3 py-3">
            <p className="text-sm text-fx-marinho">
              Depois de publicado, o mapeamento fica imutável e passa a valer como versão oficial.
              Confirma a publicação?
            </p>
            <div className="flex flex-col gap-2 sm:flex-row">
              <Button type="button" disabled={enviando !== null} onClick={() => void executar('publicar')}>
                {enviando === 'publicar' ? (
                  <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
                ) : (
                  <Stamp className="mr-1.5 h-4 w-4" />
                )}
                Confirmar validação
              </Button>
              <Button
                type="button"
                variant="outline"
                disabled={enviando !== null}
                onClick={() => setConfirmandoPublicacao(false)}
              >
                Cancelar
              </Button>
            </div>
          </div>
        ) : (
          <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
            <Button type="button" disabled={enviando !== null} onClick={() => setConfirmandoPublicacao(true)}>
              <Stamp className="mr-1.5 h-4 w-4" />
              Validar Processo
            </Button>
            <Button
              type="button"
              variant="outline"
              disabled={enviando !== null}
              onClick={() => void executar('devolver')}
            >
              {enviando === 'devolver' ? (
                <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
              ) : (
                <Undo2 className="mr-1.5 h-4 w-4" />
              )}
              Solicitar Ajustes
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
