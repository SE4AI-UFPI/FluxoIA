import * as React from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { AlertCircle, Check, Download, MailPlus, UserPlus, Users } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useAuth } from '@/contexts/AuthContext'
import { AdminIndicators } from '@/features/admin/dashboard/components/AdminIndicators'
import { AdminShortcuts } from '@/features/admin/dashboard/components/AdminShortcuts'
import { InvitesTable } from '@/features/admin/dashboard/components/InvitesTable'
import { UserFilters } from '@/features/admin/dashboard/components/UserFilters'
import { UsersPagination } from '@/features/admin/dashboard/components/UsersPagination'
import { UsersSummary } from '@/features/admin/dashboard/components/UsersSummary'
import { UsersTable } from '@/features/admin/dashboard/components/UsersTable'
import { useAdminOverview } from '@/features/admin/dashboard/hooks/useAdminOverview'
import { useUsersQuery } from '@/features/admin/dashboard/hooks/useUsersQuery'
import { exportarUsuariosCsv } from '@/features/admin/dashboard/utils/exportUsersCsv'
import { NotificationBell } from '@/features/notifications/NotificationBell'
import { adminService } from '@/services/adminService'
import { usersService } from '@/services/usersService'
import type { ConviteUsuario } from '@/types/admin'
import type { Usuario } from '@/types/auth'

type AbaAtiva = 'usuarios' | 'convites'

interface LocationState {
  createdUserName?: string
  updatedUserName?: string
  inviteCreated?: string
  invitedUserMessage?: string
}

function mensagemInicial(state: LocationState | null): string | null {
  if (!state) return null
  if (state.createdUserName) return `Usuário ${state.createdUserName} cadastrado com sucesso.`
  if (state.updatedUserName) return `Usuário ${state.updatedUserName} atualizado com sucesso.`
  if (state.inviteCreated) return `Convite enviado para ${state.inviteCreated}.`
  return state.invitedUserMessage ?? null
}

export function AdminDashboardPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, logout } = useAuth()

  const {
    resumo,
    convites,
    unidades,
    carregando: carregandoPainel,
    erro: erroPainel,
    recarregarResumo,
    substituirConvite,
  } = useAdminOverview()

  const consulta = useUsersQuery()
  const [aba, setAba] = React.useState<AbaAtiva>('usuarios')
  const [sucesso, setSucesso] = React.useState<string | null>(() =>
    mensagemInicial(location.state as LocationState | null),
  )
  const [erroAcao, setErroAcao] = React.useState<string | null>(null)
  const [conviteProcessando, setConviteProcessando] = React.useState<string | null>(null)

  const mensagemErro = erroAcao ?? erroPainel ?? consulta.erro

  if (!user || user.papel !== 'admin') return null

  async function executarAcao(acao: () => Promise<string>) {
    setErroAcao(null)
    try {
      setSucesso(await acao())
    } catch (falha) {
      setErroAcao(
        falha instanceof Error ? falha.message : 'Não foi possível concluir a operação.',
      )
    }
  }

  async function alternarStatus(usuario: Usuario) {
    await executarAcao(async () => {
      const atualizado = await usersService.updateStatus(usuario.id, !usuario.is_active)
      consulta.recarregar()
      await recarregarResumo()
      return `Usuário ${atualizado.nome} ${atualizado.is_active ? 'ativado' : 'desativado'}.`
    })
  }

  async function removerUsuario(usuario: Usuario) {
    if (!window.confirm(`Deseja realmente remover o usuário ${usuario.nome} (${usuario.email})?`)) {
      return
    }
    await executarAcao(async () => {
      await usersService.remove(usuario.id)
      consulta.recarregar()
      await recarregarResumo()
      return `Usuário ${usuario.nome} removido.`
    })
  }

  async function reenviarConvite(convite: ConviteUsuario) {
    setConviteProcessando(convite.id)
    await executarAcao(async () => {
      substituirConvite(await adminService.reenviarConvite(convite.id))
      await recarregarResumo()
      return `Convite reenviado para ${convite.email}.`
    })
    setConviteProcessando(null)
  }

  async function cancelarConvite(convite: ConviteUsuario) {
    if (!window.confirm(`Cancelar o convite de ${convite.nome} (${convite.email})?`)) return

    setConviteProcessando(convite.id)
    await executarAcao(async () => {
      substituirConvite(await adminService.cancelarConvite(convite.id))
      await recarregarResumo()
      return `Convite de ${convite.nome} cancelado.`
    })
    setConviteProcessando(null)
  }

  async function copiarLinkConvite(convite: ConviteUsuario) {
    await executarAcao(async () => {
      await navigator.clipboard.writeText(convite.link_ativacao)
      return 'Link de convite copiado para a área de transferência.'
    })
  }

  async function exportarUsuarios() {
    if (consulta.usuarios.length === 0) {
      setErroAcao('Não há usuários visíveis para exportar com os filtros atuais.')
      return
    }

    exportarUsuariosCsv(consulta.usuarios)

    const mensagem =
      consulta.totalFiltrado > consulta.usuarios.length
        ? `Exportados ${consulta.usuarios.length} de ${consulta.totalFiltrado} usuário(s) desta página. Ajuste os filtros para exportar outros conjuntos.`
        : `Exportados ${consulta.usuarios.length} usuário(s).`
    setErroAcao(null)
    setSucesso(mensagem)
  }

  const pendentes = convites.filter((convite) => convite.status_efetivo === 'pendente').length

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
            <Badge variant="secondary">Administrador</Badge>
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
            Administração do Sistema
          </p>
          <h1 className="font-serif text-3xl font-semibold leading-tight text-fx-marinho sm:text-4xl">
            Painel Administrativo
          </h1>
          <p className="max-w-2xl text-sm leading-relaxed text-fx-cinza">
            Gerencie usuários, acessos, perfis e permissões do sistema.
          </p>
        </div>

        {mensagemErro && (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-3.5 py-3 text-sm text-fx-alerta"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{mensagemErro}</span>
          </div>
        )}
        {sucesso && (
          <div
            role="status"
            className="flex items-start gap-2 rounded-sm border border-fx-sucesso/40 bg-fx-sucesso/10 px-3.5 py-3 text-sm text-fx-sucesso"
          >
            <Check className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{sucesso}</span>
          </div>
        )}

        <AdminIndicators resumo={resumo} />

        <Card>
          <CardHeader className="gap-4">
            <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
              <div className="space-y-1.5">
                <CardTitle className="flex items-center gap-2 text-xl">
                  <Users className="h-5 w-5 text-fx-azul" />
                  Gestão de Usuários
                </CardTitle>
                <CardDescription>
                  Consulta paginada com filtros, ordenação e ações de administração de contas.
                </CardDescription>
                <UsersSummary
                  totalGeral={resumo?.total_usuarios ?? 0}
                  totalFiltrado={consulta.totalFiltrado}
                  ativos={consulta.totalAtivosFiltrados}
                  inativos={consulta.totalInativosFiltrados}
                  convitesPendentes={resumo?.convites_pendentes ?? pendentes}
                />
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <Button type="button" size="sm" onClick={() => navigate('/usuarios/novo')}>
                  <UserPlus className="h-4 w-4" />
                  Novo Usuário
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={() => navigate('/usuarios/convite')}
                >
                  <MailPlus className="h-4 w-4" />
                  Convidar Usuário
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => void exportarUsuarios()}
                  disabled={consulta.usuarios.length === 0}
                >
                  <Download className="h-4 w-4" />
                  Exportar Usuários
                </Button>
              </div>
            </div>

            <UserFilters
              filtros={consulta.filtros}
              unidades={unidades}
              onAlterar={consulta.atualizarFiltro}
              onLimpar={consulta.limparFiltros}
            />

            <div className="flex gap-1 border-b border-fx-linha" role="tablist" aria-label="Seções da gestão de usuários">
              <AbaBotao
                id="aba-usuarios"
                rotulo={`Usuários (${consulta.totalFiltrado})`}
                ativa={aba === 'usuarios'}
                onSelecionar={() => setAba('usuarios')}
              />
              <AbaBotao
                id="aba-convites"
                rotulo={`Convites (${convites.length})`}
                ativa={aba === 'convites'}
                onSelecionar={() => setAba('convites')}
              />
            </div>
          </CardHeader>

          <CardContent className="space-y-4">
            {aba === 'usuarios' ? (
              <>
                <UsersTable
                  usuarios={consulta.usuarios}
                  usuarioAtualId={user.id}
                  ordenacao={consulta.ordenacao}
                  carregando={consulta.carregando}
                  onOrdenar={consulta.alternarOrdenacao}
                  onEditar={(usuario) => navigate(`/usuarios/${usuario.id}/editar`)}
                  onAlternarStatus={(usuario) => void alternarStatus(usuario)}
                  onRemover={(usuario) => void removerUsuario(usuario)}
                  onNovoUsuario={() => navigate('/usuarios/novo')}
                />
                {consulta.totalFiltrado > 0 && (
                  <UsersPagination
                    total={consulta.totalFiltrado}
                    pagina={consulta.pagina}
                    totalPaginas={consulta.totalPaginas}
                    tamanhoPagina={consulta.tamanhoPagina}
                    desabilitado={consulta.carregando}
                    onPagina={consulta.irParaPagina}
                    onTamanhoPagina={consulta.alterarTamanhoPagina}
                  />
                )}
              </>
            ) : (
              <InvitesTable
                convites={convites}
                carregando={carregandoPainel}
                processandoId={conviteProcessando}
                onReenviar={(convite) => void reenviarConvite(convite)}
                onCancelar={(convite) => void cancelarConvite(convite)}
                onCopiarLink={(convite) => void copiarLinkConvite(convite)}
                onConvidar={() => navigate('/usuarios/convite')}
              />
            )}
          </CardContent>
        </Card>

        <AdminShortcuts onNavegar={(rota) => navigate(rota)} />
      </main>
    </div>
  )
}

function AbaBotao({
  id,
  rotulo,
  ativa,
  onSelecionar,
}: {
  id: string
  rotulo: string
  ativa: boolean
  onSelecionar: () => void
}) {
  return (
    <button
      id={id}
      type="button"
      role="tab"
      aria-selected={ativa}
      onClick={onSelecionar}
      className={`-mb-px border-b-2 px-3 py-2 text-sm font-semibold transition-colors ${
        ativa
          ? 'border-fx-azul text-fx-marinho'
          : 'border-transparent text-fx-cinza hover:text-fx-marinho'
      }`}
    >
      {rotulo}
    </button>
  )
}
