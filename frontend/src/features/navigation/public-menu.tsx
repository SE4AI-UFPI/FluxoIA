import { Link, useLocation } from 'react-router-dom'
import { MENU_ITEMS_PUBLICOS } from './menu.config'

/**
 * Menu do modo "acesso livre" (sem login).
 *
 * Renderiza apenas os itens marcados como públicos em `menu.config.ts` — nada de
 * mapeamento, governança, indicadores ou administração, que exigem autenticação.
 */
export function MenuPublico() {
  const { pathname } = useLocation()

  return (
    <header className="border-b border-fx-linha bg-fx-papel">
      <div className="mx-auto flex w-full max-w-3xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <img
            src="/logo/fluxoia-horizontal-cor.svg"
            alt="FluxoIA"
            className="h-8 w-auto select-none"
          />
          <nav aria-label="Orientações">
            <ul className="flex items-center gap-1">
              {MENU_ITEMS_PUBLICOS.map((item) => {
                const Icone = item.icon
                const ativo = pathname === item.path
                return (
                  <li key={item.id}>
                    <Link
                      to={item.path}
                      aria-current={ativo ? 'page' : undefined}
                      className={[
                        'inline-flex items-center gap-1.5 rounded-sm px-2.5 py-1.5 text-xs font-semibold transition-colors',
                        ativo ? 'bg-fx-claro text-fx-marinho' : 'text-fx-cinza hover:text-fx-marinho',
                      ].join(' ')}
                    >
                      <Icone className="h-3.5 w-3.5" aria-hidden="true" />
                      {item.label}
                    </Link>
                  </li>
                )
              })}
            </ul>
          </nav>
        </div>

        <Link
          to="/login"
          className="text-xs font-semibold text-fx-azul hover:underline"
        >
          Acesso institucional
        </Link>
      </div>
    </header>
  )
}
