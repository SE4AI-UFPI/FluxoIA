import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '@/contexts/AuthContext'
import { DashboardPlaceholder } from '@/pages/DashboardPlaceholder'
import { LoginPage } from '@/pages/LoginPage'
import { UserRegistrationPage } from '@/features/users/UserRegistrationPage'
import { AdminDashboardPage } from '@/features/admin/dashboard/AdminDashboardPage'
import { InviteUserPage } from '@/features/admin/invites/InviteUserPage'
import { ActivateAccountPage } from '@/features/admin/activation/ActivateAccountPage'
import { AccessProfilesPage } from '@/features/admin/profiles/AccessProfilesPage'
import { SectorsPage } from '@/features/admin/sectors/SectorsPage'
import { AccessAuditPage } from '@/features/admin/audit/AccessAuditPage'
import { SystemSettingsPage } from '@/features/admin/settings/SystemSettingsPage'
import { NewDemandPage } from '@/features/governance/pages/NewDemandPage'
import { NotificationsPage } from '@/features/notifications/NotificationsPage'
import { QuestionsManagementPage } from '@/features/admin/questions/QuestionsManagementPage'
import { OrientacoesPage } from '@/features/orientacoes/pages/OrientacoesPage'
import { canAccessMenu } from '@/features/navigation/permissions.config'
import { Sidebar } from '@/features/navigation/sidebar'

const ProcessMappingPage = lazy(() =>
  import('@/features/process-mapping/pages/ProcessMappingPage').then((module) => ({
    default: module.ProcessMappingPage,
  })),
)

const SupervisorValidationPage = lazy(() =>
  import('@/features/supervisor/pages/ValidationPage').then((module) => ({
    default: module.ValidationPage,
  })),
)

const FinalApprovalPage = lazy(() =>
  import('@/features/supervisor/pages/FinalApprovalPage').then((module) => ({
    default: module.FinalApprovalPage,
  })),
)

const SupervisorReportsPage = lazy(() =>
  import('@/features/supervisor/pages/ReportsPage').then((module) => ({
    default: module.ReportsPage,
  })),
)

const BPMNViewerBibliotecaPage = lazy(() =>
  import('@/features/bpmn-viewer/pages/BPMNViewerPage').then((module) => ({
    default: module.BPMNViewerPage,
  })),
)

function Fallback({ mensagem }: { mensagem: string }) {
  return (
    <div className="min-h-screen bg-fx-fundo p-6 text-sm font-semibold text-fx-marinho">
      {mensagem}
    </div>
  )
}

function GovernanceRoute() {
  const { user } = useAuth()

  return (
    <ProtectedRoute>
      {user && !canAccessMenu(user, 'governance:validate') ? (
        <Navigate to="/" replace />
      ) : (
        <Suspense fallback={<Fallback mensagem="Carregando validação..." />}>
          <SupervisorValidationPage />
        </Suspense>
      )}
    </ProtectedRoute>
  )
}

function FinalApprovalRoute() {
  const { user } = useAuth()

  return (
    <ProtectedRoute>
      {user && !canAccessMenu(user, 'governance:publish') ? (
        <Navigate to="/" replace />
      ) : (
        <Suspense fallback={<Fallback mensagem="Carregando aval final..." />}>
          <FinalApprovalPage />
        </Suspense>
      )}
    </ProtectedRoute>
  )
}

function BpmnViewerRoute() {
  const { user } = useAuth()
  const podeConsultar = user ? canAccessMenu(user, 'processes:view') : false

  return (
    <ProtectedRoute>
      {user && !podeConsultar ? (
        <Navigate to="/" replace />
      ) : (
        <Suspense fallback={<Fallback mensagem="Carregando visualizador BPMN..." />}>
          <BPMNViewerBibliotecaPage />
        </Suspense>
      )}
    </ProtectedRoute>
  )
}

function ReportsRoute({ permissao }: { permissao: 'reports:view' | 'indicators:view' }) {
  const { user } = useAuth()

  return (
    <ProtectedRoute>
      {user && !canAccessMenu(user, permissao) ? (
        <Navigate to="/" replace />
      ) : (
        <Suspense fallback={<Fallback mensagem="Carregando relatórios..." />}>
          <SupervisorReportsPage />
        </Suspense>
      )}
    </ProtectedRoute>
  )
}

function NewDemandRoute() {
  const { user } = useAuth()

  return (
    <ProtectedRoute>
      {user && !canAccessMenu(user, 'demands:create') ? (
        <Navigate to="/" replace />
      ) : (
        <NewDemandPage />
      )}
    </ProtectedRoute>
  )
}

function ProcessMappingRoute() {
  const { user } = useAuth()

  return (
    <ProtectedRoute>
      {user && !canAccessMenu(user, 'processes:create') ? (
        <Navigate to="/" replace />
      ) : (
        <Suspense
          fallback={(
            <div className="min-h-screen bg-fx-fundo p-6 text-sm font-semibold text-fx-marinho">
              Carregando mapeamento de processos...
            </div>
          )}
        >
          <ProcessMappingPage />
        </Suspense>
      )}
    </ProtectedRoute>
  )
}

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth()

  if (isLoading) {
    return (
      <div className="min-h-screen bg-fx-fundo flex items-center justify-center p-6">
        <p className="text-sm font-semibold text-fx-marinho">Verificando sessão...</p>
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <Sidebar>{children}</Sidebar>
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { user } = useAuth()
  if (user?.papel !== 'admin') return <Navigate to="/" replace />
  return <>{children}</>
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/orientacoes" element={<OrientacoesPage />} />
          <Route path="/ativar-conta" element={<ActivateAccountPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <DashboardPlaceholder />
              </ProtectedRoute>
            }
          />
          <Route
            path="/usuarios"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <AdminDashboardPage />
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/usuarios/convite"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <InviteUserPage />
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/usuarios/novo"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <UserRegistrationPage />
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/usuarios/:id/editar"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <UserRegistrationPage />
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/perguntas-entrevista"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <QuestionsManagementPage />
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/perfis"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <AccessProfilesPage />
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/setores"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <SectorsPage />
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/auditoria"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <AccessAuditPage />
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/configuracoes"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <SystemSettingsPage />
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route path="/mapear-processo" element={<ProcessMappingRoute />} />
          <Route path="/processos/novo" element={<ProcessMappingRoute />} />
          <Route path="/demandas/nova" element={<NewDemandRoute />} />
          <Route
            path="/notificacoes"
            element={
              <ProtectedRoute>
                <NotificationsPage />
              </ProtectedRoute>
            }
          />
          <Route path="/governanca" element={<GovernanceRoute />} />
          <Route path="/publicacao" element={<FinalApprovalRoute />} />
          <Route path="/indicadores" element={<ReportsRoute permissao="indicators:view" />} />
          <Route path="/relatorios" element={<ReportsRoute permissao="reports:view" />} />
          <Route path="/bpmn" element={<BpmnViewerRoute />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
