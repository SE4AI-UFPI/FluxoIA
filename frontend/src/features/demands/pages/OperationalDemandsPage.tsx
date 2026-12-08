import { useNavigate } from 'react-router-dom'
import { AlertCircle, ArrowRight, ClipboardList, FilePlus2, History } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useAuth } from '@/contexts/AuthContext'
import { DemandAlerts } from '@/features/demands/components/DemandAlerts'
import { DemandIndicators } from '@/features/demands/components/DemandIndicators'
import { DemandsTable } from '@/features/demands/components/DemandsTable'
import { useDemands } from '@/features/demands/hooks/useDemands'
import { NotificationBell } from '@/features/notifications/NotificationBell'
import { PAPEL_LABEL } from '@/types/auth'

export function OperationalDemandsPage() {
  const navigate = useNavigate()
  const { user, logout } = useAuth()
  const { demandas, processosCriados, indicadores, alertas, carregando, erro } = useDemands(
    user?.id ?? '',
  )

  if (!user) return null

  function abrirProcesso(processoId: string) {
    navigate(`/mapear-processo?processo=${processoId}`)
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
            Execução de mapeamentos
          </p>
          <h1 className="font-serif text-3xl font-semibold leading-tight text-fx-marinho sm:text-4xl">
            Minhas Demandas de Mapeamento
          </h1>
          <p className="max-w-2xl text-sm leading-relaxed text-fx-cinza">
            Visualize as atividades atribuídas pelo seu supervisor e acompanhe seus prazos e status.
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

        <DemandAlerts alertas={alertas} />
        <DemandIndicators indicadores={indicadores} />

        <Card>
          <CardHeader className="gap-3">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
              <div className="space-y-1">
                <CardTitle className="flex items-center gap-2 text-xl">
                  <ClipboardList className="h-5 w-5 text-fx-azul" />
                  Demandas Recebidas
                </CardTitle>
                <CardDescription>
                  Atribuídas pelo seu supervisor, ordenadas por prazo e prioridade. Linhas
                  destacadas exigem atenção imediata.
                </CardDescription>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => navigate('/notificacoes')}
              >
                <History className="h-3.5 w-3.5" />
                Notificações
              </Button>
            </div>
          </CardHeader>

          <CardContent>
            <DemandsTable
              demandas={demandas}
              carregando={carregando}
              onAbrir={(processo) => abrirProcesso(processo.id)}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
              <div className="space-y-1">
                <CardTitle className="text-base">Processos criados por você</CardTitle>
                <CardDescription>
                  Recurso secundário para iniciar um mapeamento por conta própria.
                </CardDescription>
              </div>
              <Button type="button" size="sm" onClick={() => navigate('/mapear-processo?novo=1')}>
                <FilePlus2 className="h-4 w-4" />
                Iniciar Novo Processo
              </Button>
            </div>
          </CardHeader>

          <CardContent>
            {carregando ? (
              <p className="text-sm text-fx-cinza">Carregando processos...</p>
            ) : processosCriados.length === 0 ? (
              <p className="text-sm text-fx-cinza">
                Você ainda não criou processos por iniciativa própria.
              </p>
            ) : (
              <ul className="divide-y divide-fx-linha/70">
                {processosCriados.map((processo) => (
                  <li key={processo.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-fx-marinho">{processo.nome}</p>
                      <p className="text-[11px] text-fx-cinza">
                        {processo.codigo ?? 'S/C'} · {processo.setor}
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => abrirProcesso(processo.id)}
                    >
                      Abrir
                      <ArrowRight className="h-3 w-3" />
                    </Button>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  )
}
