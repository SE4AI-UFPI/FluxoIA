import { useAuth } from '@/contexts/AuthContext'
import { AdminDashboardPage } from '@/features/admin/dashboard/AdminDashboardPage'
import { CoordinatorDashboardPage } from '@/features/coordinator/pages/CoordinatorDashboardPage'
import { OperationalDemandsPage } from '@/features/demands/pages/OperationalDemandsPage'
import { SupervisorDashboardPage } from '@/features/supervisor/pages/SupervisorDashboardPage'

export function DashboardPlaceholder() {
  const { user } = useAuth()

  if (!user) return null

  // Administrador: painel de gestão de acessos e usuários (sem foco em processos).
  if (user.papel === 'admin') {
    return <AdminDashboardPage />
  }

  // Coordenador: governança e validação institucional (não executa mapeamentos).
  if (user.papel === 'coordenador') {
    return <CoordinatorDashboardPage />
  }

  // O perfil supervisor possui painel próprio de homologação técnica.
  if (user.papel === 'supervisor') {
    return <SupervisorDashboardPage />
  }

  // Operacional: demandas atribuídas pelo supervisor.
  return <OperationalDemandsPage />
}
