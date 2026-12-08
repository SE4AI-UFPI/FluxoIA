import { Building2, ListFilter, ScrollText, ShieldCheck, Users } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

const ATALHOS = [
  { titulo: 'Perfis e Permissões', descricao: 'Matriz RBAC por perfil', rota: '/admin/perfis', Icone: ShieldCheck },
  { titulo: 'Setores/Unidades', descricao: 'Órgãos e unidades vinculadas', rota: '/admin/setores', Icone: Building2 },
  { titulo: 'Auditoria de Acessos', descricao: 'Trilha de eventos do sistema', rota: '/admin/auditoria', Icone: ScrollText },
  { titulo: 'Configurações do Sistema', descricao: 'Parâmetros e políticas', rota: '/admin/configuracoes', Icone: ListFilter },
]

interface AdminShortcutsProps {
  onNavegar: (rota: string) => void
}

export function AdminShortcuts({ onNavegar }: AdminShortcutsProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-lg">
          <Users className="h-5 w-5 text-fx-azul" aria-hidden="true" />
          Administração complementar
        </CardTitle>
        <CardDescription>
          Perfis, unidades, auditoria de acessos e parâmetros institucionais do FluxoIA.
        </CardDescription>
      </CardHeader>
      <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {ATALHOS.map(({ titulo, descricao, rota, Icone }) => (
          <button
            key={rota}
            type="button"
            onClick={() => onNavegar(rota)}
            className="flex items-start gap-3 rounded-sm border border-fx-linha bg-white p-4 text-left transition-colors hover:border-fx-azul/60 hover:bg-fx-nevoa/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul"
          >
            <Icone className="mt-0.5 h-5 w-5 shrink-0 text-fx-azul" aria-hidden="true" />
            <span className="min-w-0">
              <span className="block text-sm font-semibold text-fx-marinho">{titulo}</span>
              <span className="block text-xs text-fx-cinza">{descricao}</span>
            </span>
          </button>
        ))}
      </CardContent>
    </Card>
  )
}
