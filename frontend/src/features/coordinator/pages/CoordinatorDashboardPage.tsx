import { useNavigate } from 'react-router-dom'
import { AlertCircle, ListChecks } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useAuth } from '@/contexts/AuthContext'
import { FilaBadge, ValidationQueue } from '@/features/coordinator/components/ValidationQueue'
import { GovernanceIndicators } from '@/features/coordinator/components/GovernanceIndicators'
import { useCoordinatorDashboard } from '@/features/coordinator/hooks/useCoordinatorDashboard'
import { NotificationBell } from '@/features/notifications/NotificationBell'
import { PAPEL_LABEL } from '@/types/auth'

export function CoordinatorDashboardPage() {
  const navigate = useNavigate()
  const { user, logout } = useAuth()
  const { fila, indicadores, carregando, erro, recarregar } = useCoordinatorDashboard(user?.nome ?? '')

  if (!user) return null

  function abrirDecisao(processoId: string, acao: 'validar' | 'ajustes') {
    navigate(`/publicacao?processo=${processoId}&acao=${acao}`)
  }

  return (
    <div className="min-h-screen bg-fx-fundo text-fx-grafite">
      <header className="border-b border-fx-linha bg-fx-papel">
        <div className="mx-auto flex min-h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          <img src="/logo/fluxoia-horizontal-cor.svg" alt="FluxoIA" className="h-8 w-auto select-none" />
          <div className="flex items-center gap-3">
            <div className="hidden flex-col items-end sm:flex">
              <span className="text-sm font-semibold text-fx-marinho">{user.nome}</span>
              <span className="text-xs text-fx-cinza">{user.email}</span>
            </div>
            <Badge variant="secondary">{PAPEL_LABEL[user.papel]}</Badge>
            <NotificationBell />
            <Button variant="outline" size="sm" onClick={logout}>
              Sair
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl space-y-6 px-4 py-7 sm:px-6 sm:py-9">
        <div className="space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-fx-cinza">
            Coordenação
          </p>
          <h1 className="font-serif text-3xl font-semibold leading-tight text-fx-marinho sm:text-4xl">
            Painel de Governança e Validação
          </h1>
          <p className="max-w-2xl text-sm leading-relaxed text-fx-cinza">
            Acompanhe os processos homologados pelos supervisores e realize a validação institucional.
          </p>
        </div>

        {erro && (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-3.5 py-3 text-sm text-fx-alerta"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{erro}</span>
          </div>
        )}

        <GovernanceIndicators indicadores={indicadores} />

        <Card>
          <CardHeader className="gap-3">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
              <div className="space-y-1">
                <CardTitle className="flex items-center gap-2 text-xl">
                  <ListChecks className="h-5 w-5 text-fx-azul" />
                  Fila de Validação
                  <FilaBadge total={fila.length} />
                </CardTitle>
                <CardDescription>
                  Processos homologados pela supervisão aguardando a decisão institucional. A ordem
                  segue a data de homologação.
                </CardDescription>
              </div>
              <Button type="button" variant="outline" size="sm" onClick={recarregar}>
                Atualizar fila
              </Button>
            </div>
          </CardHeader>

          <CardContent>
            <ValidationQueue
              fila={fila}
              carregando={carregando}
              onVisualizar={(processo) => navigate(`/bpmn?processo=${processo.id}`)}
              onValidar={(processo) => abrirDecisao(processo.id, 'validar')}
              onSolicitarAjustes={(processo) => abrirDecisao(processo.id, 'ajustes')}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Como funciona a validação institucional</CardTitle>
            <CardDescription>
              O coordenador não executa mapeamentos: atua apenas na decisão final sobre os processos
              homologados pelos supervisores.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 text-xs text-fx-grafite sm:grid-cols-2">
            <p>
              <strong className="text-fx-marinho">Validar</strong> — conclui a validação, registra
              autor e data, atualiza o status para <em>Validado</em> e grava o evento na trilha de
              auditoria.
            </p>
            <p>
              <strong className="text-fx-marinho">Solicitar Ajustes</strong> — exige justificativa,
              devolve o processo à supervisão e notifica supervisor e responsável pelo mapeamento.
            </p>
          </CardContent>
        </Card>
      </main>
    </div>
  )
}
