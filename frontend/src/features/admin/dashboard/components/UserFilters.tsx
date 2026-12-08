import { ListFilter, Search, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import type { FiltroPapel, FiltroStatus, FiltrosUsuarios } from '@/types/admin'

interface UserFiltersProps {
  filtros: FiltrosUsuarios
  unidades: string[]
  onAlterar: <Campo extends keyof FiltrosUsuarios>(
    campo: Campo,
    valor: FiltrosUsuarios[Campo],
  ) => void
  onLimpar: () => void
}

export function UserFilters({ filtros, unidades, onAlterar, onLimpar }: UserFiltersProps) {
  const temFiltroAtivo =
    Boolean(filtros.busca) ||
    filtros.unidade !== 'todas' ||
    filtros.papel !== 'todos' ||
    filtros.status !== 'todos'

  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-[minmax(220px,1.4fr)_repeat(3,minmax(160px,1fr))_auto]">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-fx-cinza" aria-hidden="true" />
        <label className="sr-only" htmlFor="filtro-busca">
          Busca rápida por nome, e-mail, matrícula ou unidade
        </label>
        <Input
          id="filtro-busca"
          value={filtros.busca}
          onChange={(event) => onAlterar('busca', event.target.value)}
          placeholder="Buscar por nome, e-mail, matrícula ou unidade..."
          className="pl-9"
        />
      </div>

      <FiltroSelect
        id="filtro-unidade"
        label="Filtrar por unidade"
        valor={filtros.unidade}
        onChange={(valor) => onAlterar('unidade', valor)}
        opcoes={[
          { valor: 'todas', rotulo: 'Todas as Unidades' },
          ...unidades.map((unidade) => ({ valor: unidade, rotulo: unidade })),
        ]}
      />

      <FiltroSelect
        id="filtro-perfil"
        label="Filtrar por perfil"
        valor={filtros.papel}
        onChange={(valor) => onAlterar('papel', valor as FiltroPapel)}
        opcoes={[
          { valor: 'todos', rotulo: 'Todos os Perfis' },
          { valor: 'admin', rotulo: 'Administrador' },
          { valor: 'supervisor', rotulo: 'Supervisor de Setor' },
          { valor: 'coordenador', rotulo: 'Coordenador' },
          { valor: 'operacional', rotulo: 'Usuário Operacional' },
        ]}
      />

      <FiltroSelect
        id="filtro-status"
        label="Filtrar por status"
        valor={filtros.status}
        onChange={(valor) => onAlterar('status', valor as FiltroStatus)}
        opcoes={[
          { valor: 'todos', rotulo: 'Todos os Status' },
          { valor: 'ativo', rotulo: 'Somente Ativos' },
          { valor: 'inativo', rotulo: 'Somente Inativos' },
        ]}
      />

      <Button
        type="button"
        variant="ghost"
        size="sm"
        className="h-10 justify-start"
        onClick={onLimpar}
        disabled={!temFiltroAtivo}
      >
        <X className="h-3.5 w-3.5" />
        Limpar
      </Button>
    </div>
  )
}

function FiltroSelect({
  id,
  label,
  valor,
  onChange,
  opcoes,
}: {
  id: string
  label: string
  valor: string
  onChange: (valor: string) => void
  opcoes: Array<{ valor: string; rotulo: string }>
}) {
  return (
    <div className="relative">
      <label className="sr-only" htmlFor={id}>{label}</label>
      <select
        id={id}
        value={valor}
        onChange={(event) => onChange(event.target.value)}
        className="h-10 w-full appearance-none rounded-sm border border-fx-linha bg-white pl-3 pr-9 text-sm text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul"
      >
        {opcoes.map((opcao) => (
          <option key={opcao.valor} value={opcao.valor}>{opcao.rotulo}</option>
        ))}
      </select>
      <ListFilter className="pointer-events-none absolute right-3 top-3 h-4 w-4 text-fx-cinza" aria-hidden="true" />
    </div>
  )
}
