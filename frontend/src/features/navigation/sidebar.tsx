import { useAuth } from '@/contexts/AuthContext'
import { MENU_ITEMS, MENU_SECTION_LABELS } from './menu.config'
import { canAccessMenu } from './permissions.config'
import { MenuItem } from './menu-item'
import type { MenuConfigItem, MenuSection } from './navigation.types'

const SECOES: MenuSection[] = ['sistema', 'administracao']

export function Sidebar({ children }: { children: React.ReactNode }) {
  const { user } = useAuth()
  if (!user) return <>{children}</>

  const visibleItems = MENU_ITEMS.filter((item) => canAccessMenu(user, item.permission))
  const porSecao = (secao: MenuSection) =>
    visibleItems.filter((item) => (item.section ?? 'sistema') === secao)

  return (
    <>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-44 overflow-y-auto border-r border-fx-linha bg-fx-fundo px-2 py-5 lg:block">
        <nav aria-label={MENU_SECTION_LABELS.sistema}>
          {SECOES.map((secao) => {
            const itens = porSecao(secao)
            if (itens.length === 0) return null
            return (
              <div key={secao} className="mb-4">
                <p className="mb-2 px-2.5 text-[10px] font-semibold uppercase tracking-wider text-fx-cinza">
                  {MENU_SECTION_LABELS[secao]}
                </p>
                <ul className="space-y-1">
                  {itens.map((item: MenuConfigItem) => (
                    <li key={item.id}>
                      <MenuItem item={item} />
                    </li>
                  ))}
                </ul>
              </div>
            )
          })}
        </nav>
      </aside>

      <details className="border-b border-fx-linha bg-fx-fundo px-4 py-2 lg:hidden">
        <summary className="cursor-pointer list-none text-xs font-semibold uppercase tracking-wider text-fx-cinza focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul">
          Menu do sistema
        </summary>
        <nav aria-label="Menu do sistema" className="pt-2">
          {SECOES.map((secao) => {
            const itens = porSecao(secao)
            if (itens.length === 0) return null
            return (
              <div key={secao} className="mb-3">
                <p className="mb-1 px-1 text-[10px] font-semibold uppercase tracking-wider text-fx-cinza">
                  {MENU_SECTION_LABELS[secao]}
                </p>
                <ul className="grid gap-1 sm:grid-cols-2">
                  {itens.map((item: MenuConfigItem) => (
                    <li key={item.id}>
                      <MenuItem
                        item={item}
                        onNavigate={(event) => {
                          const details = event.currentTarget.closest('details')
                          if (details) details.open = false
                        }}
                      />
                    </li>
                  ))}
                </ul>
              </div>
            )
          })}
        </nav>
      </details>

      <div className="min-w-0 lg:ml-44">{children}</div>
    </>
  )
}