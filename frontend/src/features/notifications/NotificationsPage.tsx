import * as React from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowLeft, Bell, CheckCheck, Clock } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useAuth } from '@/contexts/AuthContext'
import { notificacaoService } from '@/services/notificacaoService'
import type { Notificacao } from '@/types/notificacao'

export function NotificationsPage() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [notificacoes, setNotificacoes] = React.useState<Notificacao[]>([])
  const [carregando, setCarregando] = React.useState(true)
  const [erro, setErro] = React.useState<string | null>(null)

  const carregar = React.useCallback(async () => {
    setCarregando(true)
    try {
      setNotificacoes(await notificacaoService.listar())
      setErro(null)
    } catch (falha) {
      setErro(falha instanceof Error ? falha.message : 'Não foi possível carregar as notificações.')
    } finally {
      setCarregando(false)
    }
  }, [])

  React.useEffect(() => {
    void carregar()
  }, [carregar])

  async function marcarTodas() {
    try {
      await notificacaoService.marcarTodasLidas()
      await carregar()
    } catch (falha) {
      setErro(falha instanceof Error ? falha.message : 'Não foi possível atualizar as notificações.')
    }
  }

  const naoLidas = notificacoes.filter((item) => !item.lida).length

  return (
    <div className="min-h-screen bg-fx-fundo text-fx-grafite">
      <header className="border-b border-fx-linha bg-fx-papel">
        <div className="mx-auto flex min-h-16 max-w-4xl items-center justify-between gap-4 px-4 sm:px-6">
          <img src="/logo/fluxoia-horizontal-cor.svg" alt="FluxoIA" className="h-8 w-auto select-none" />
          <div className="flex items-center gap-3">
            <span className="hidden text-sm font-semibold text-fx-marinho sm:inline">{user?.nome}</span>
            <Button variant="outline" size="sm" onClick={() => navigate('/')}>
              Voltar ao painel
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-4xl space-y-5 px-4 py-7 sm:px-6 sm:py-9">
        <Button type="button" variant="ghost" size="sm" onClick={() => navigate('/')}>
          <ArrowLeft className="h-4 w-4" />
          Voltar
        </Button>

        {erro && (
          <div
            role="alert"
            className="rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-3.5 py-3 text-sm text-fx-alerta"
          >
            {erro}
          </div>
        )}

        <Card>
          <CardHeader className="gap-3">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <CardTitle className="flex items-center gap-2 text-xl">
                  <Bell className="h-5 w-5 text-fx-azul" />
                  Notificações ({naoLidas} não lida{naoLidas === 1 ? '' : 's'})
                </CardTitle>
                <CardDescription>
                  Avisos do fluxo de aprovação: atribuições, correções, homologações e validações.
                </CardDescription>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => void marcarTodas()}
                disabled={naoLidas === 0}
              >
                <CheckCheck className="h-4 w-4" />
                Marcar todas como lidas
              </Button>
            </div>
          </CardHeader>

          <CardContent>
            {carregando ? (
              <p className="py-6 text-sm text-fx-cinza">Carregando notificações...</p>
            ) : notificacoes.length === 0 ? (
              <p className="py-6 text-sm text-fx-cinza">Você não possui notificações.</p>
            ) : (
              <ul className="divide-y divide-fx-linha/70">
                {notificacoes.map((notificacao) => (
                  <li key={notificacao.id} className="flex items-start justify-between gap-4 py-3">
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="text-sm font-semibold text-fx-marinho">{notificacao.titulo}</p>
                        {!notificacao.lida && <Badge variant="warning">Nova</Badge>}
                        {notificacao.processo_nome && (
                          <Badge variant="secondary">{notificacao.processo_nome}</Badge>
                        )}
                      </div>
                      <p className="whitespace-pre-line text-xs text-fx-grafite">
                        {notificacao.mensagem}
                      </p>
                      <p className="flex items-center gap-1 text-[11px] text-fx-cinza">
                        <Clock className="h-3 w-3" />
                        {new Date(notificacao.criado_em).toLocaleString('pt-BR')}
                      </p>
                    </div>
                    {notificacao.processo_id && (
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => navigate(`/governanca?processo=${notificacao.processo_id}`)}
                      >
                        Abrir processo
                      </Button>
                    )}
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
