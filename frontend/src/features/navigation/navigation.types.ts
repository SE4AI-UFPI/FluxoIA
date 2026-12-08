import type { LucideIcon } from 'lucide-react'
import type { PapelUsuario, Usuario } from '@/types/auth'

export type MenuId =
  | 'orientacoes'
  | 'dashboard'
  | 'new-demand'
  | 'process-map'
  | 'bpmn-viewer'
  | 'governance'
  | 'final-approval'
  | 'indicators'
  | 'reports'
  | 'user-management'
  | 'interview-questions'
  | 'admin-profiles'
  | 'admin-sectors'
  | 'admin-audit'
  | 'admin-settings'

export type MenuSection = 'sistema' | 'administracao'

export type MenuPermission =
  | 'dashboard:view'
  | 'demands:create'
  | 'processes:create'
  | 'processes:view'
  | 'governance:validate'
  | 'governance:publish'
  | 'indicators:view'
  | 'reports:view'
  | 'users:manage'

export interface MenuConfigItem {
  id: MenuId
  label: string
  path: string
  icon: LucideIcon
  permission: MenuPermission
  section?: MenuSection
  end?: boolean
}

export type NavigationUser = Pick<Usuario, 'papel' | 'permissoes'> & {
  papel: PapelUsuario
}