import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { TAMANHOS_PAGINA, type TamanhoPagina } from '@/features/admin/dashboard/hooks/useUsersQuery'

interface UsersPaginationProps {
  total: number
  pagina: number
  totalPaginas: number
  tamanhoPagina: TamanhoPagina
  desabilitado: boolean
  onPagina: (pagina: number) => void
  onTamanhoPagina: (tamanho: TamanhoPagina) => void
}

export function UsersPagination({
  total,
  pagina,
  totalPaginas,
  tamanhoPagina,
  desabilitado,
  onPagina,
  onTamanhoPagina,
}: UsersPaginationProps) {
  const primeiroRegistro = total === 0 ? 0 : (pagina - 1) * tamanhoPagina + 1
  const ultimoRegistro = Math.min(pagina * tamanhoPagina, total)

  return (
    <div className="flex flex-col gap-3 border-t border-fx-linha pt-4 sm:flex-row sm:items-center sm:justify-between">
      <p className="text-xs text-fx-cinza">
        {total === 0
          ? 'Nenhum usuário para exibir'
          : `Mostrando ${primeiroRegistro}–${ultimoRegistro} de ${total.toLocaleString('pt-BR')} usuário(s)`}
      </p>

      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <label htmlFor="tamanho-pagina" className="text-xs font-semibold text-fx-cinza">
            Registros por página
          </label>
          <select
            id="tamanho-pagina"
            value={tamanhoPagina}
            disabled={desabilitado}
            onChange={(event) => onTamanhoPagina(Number(event.target.value) as TamanhoPagina)}
            className="h-8 rounded-sm border border-fx-linha bg-white px-2 text-xs text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul disabled:opacity-50"
          >
            {TAMANHOS_PAGINA.map((tamanho) => (
              <option key={tamanho} value={tamanho}>{tamanho}</option>
            ))}
          </select>
        </div>

        <nav className="flex items-center gap-1.5" aria-label="Paginação de usuários">
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={desabilitado || pagina <= 1}
            onClick={() => onPagina(pagina - 1)}
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            Anterior
          </Button>
          <span className="px-1 text-xs font-semibold text-fx-marinho" aria-live="polite">
            Página {pagina} de {totalPaginas}
          </span>
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={desabilitado || pagina >= totalPaginas}
            onClick={() => onPagina(pagina + 1)}
          >
            Próxima
            <ChevronRight className="h-3.5 w-3.5" />
          </Button>
        </nav>
      </div>
    </div>
  )
}
