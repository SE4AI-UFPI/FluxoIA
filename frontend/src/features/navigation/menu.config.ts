import {
  Building2,
  ChartNoAxesCombined,
  ClipboardList,
  HelpCircle,
  LayoutDashboard,
  MessageSquareText,
  ScrollText,
  Settings2,
  ShieldCheck,
  ShieldEllipsis,
  Stamp,
  UsersRound,
  Workflow,
} from 'lucide-react'
import type { MenuConfigItem, MenuSection } from './navigation.types'

export const MENU_SECTION_LABEL = 'Navegação do sistema'
export const MENU_ADMIN_SECTION_LABEL = 'Administração'

export const MENU_SECTION_LABELS: Record<MenuSection, string> = {
  sistema: MENU_SECTION_LABEL,
  administracao: MENU_ADMIN_SECTION_LABEL,
}

export const MENU_ITEMS: MenuConfigItem[] = [
  {
    id: 'dashboard',
    label: 'Início / Dashboard',
    path: '/',
    icon: LayoutDashboard,
    permission: 'dashboard:view',
    section: 'sistema',
    end: true,
  },
  {
    id: 'new-demand',
    label: 'Nova Demanda',
    path: '/demandas/nova',
    icon: ClipboardList,
    permission: 'demands:create',
    section: 'sistema',
  },
  {
    id: 'process-map',
    label: 'Mapear Processo (IA)',
    path: '/processos/novo',
    icon: MessageSquareText,
    permission: 'processes:create',
    section: 'sistema',
  },
  {
    id: 'bpmn-viewer',
    label: 'Visualizador BPMN',
    path: '/bpmn',
    icon: Workflow,
    permission: 'processes:view',
    section: 'sistema',
  },
  {
    id: 'governance',
    label: 'Validação & Governança',
    path: '/governanca',
    icon: ShieldCheck,
    permission: 'governance:validate',
    section: 'sistema',
  },
  {
    id: 'final-approval',
    label: 'Validação Institucional',
    path: '/publicacao',
    icon: Stamp,
    permission: 'governance:publish',
    section: 'sistema',
  },
  {
    id: 'indicators',
    label: 'Relatórios & Indicadores',
    path: '/indicadores',
    icon: ChartNoAxesCombined,
    permission: 'indicators:view',
    section: 'sistema',
  },
  {
    id: 'user-management',
    label: 'Gestão de Usuários',
    path: '/usuarios',
    icon: UsersRound,
    permission: 'users:manage',
    section: 'administracao',
  },
  {
    id: 'interview-questions',
    label: 'Perguntas da Entrevista',
    path: '/perguntas-entrevista',
    icon: HelpCircle,
    permission: 'users:manage',
    section: 'administracao',
  },
  {
    id: 'admin-profiles',
    label: 'Perfis e Permissões',
    path: '/admin/perfis',
    icon: ShieldEllipsis,
    permission: 'users:manage',
    section: 'administracao',
  },
  {
    id: 'admin-sectors',
    label: 'Setores/Unidades',
    path: '/admin/setores',
    icon: Building2,
    permission: 'users:manage',
    section: 'administracao',
  },
  {
    id: 'admin-audit',
    label: 'Auditoria de Acessos',
    path: '/admin/auditoria',
    icon: ScrollText,
    permission: 'users:manage',
    section: 'administracao',
  },
  {
    id: 'admin-settings',
    label: 'Configurações do Sistema',
    path: '/admin/configuracoes',
    icon: Settings2,
    permission: 'users:manage',
    section: 'administracao',
  },
]

/**
 * Itens exibidos no modo "acesso livre" (sem login).
 *
 * Nada de mapeamento, governança, indicadores ou administração: essas funções
 * continuam exigindo autenticação e permissão de papel.
 */
export const MENU_ITEMS_PUBLICOS: Array<Pick<MenuConfigItem, 'id' | 'label' | 'path' | 'icon'>> = [
  {
    id: 'orientacoes',
    label: 'Orientações',
    path: '/orientacoes',
    icon: HelpCircle,
  },
]