import * as React from 'react'
import { AlertCircle, ListFilter, RotateCcw, Search, ShieldCheck } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { adminService } from '@/services/adminService'
import type { CategoriaEvento, EventoAuditoria } from '@/types/admin'
import { AdminPageShell } from '@/features/admin/shared/AdminPageShell'

const CATEGORIAS: Array<{ valor: '' | CategoriaEvento; rotulo: string }> = [
  { valor: '', rotulo: 'Todas as categorias' },
  { valor: 'autenticacao', rotulo: 'Autenticação' },
  { valor: 'usuarios', rotulo: 'Usuários' },
  { valor: 'convites', rotulo: 'Convites' },
  { valor: 'governanca', rotulo: 'Governança' },
  { valor: 'sistema', rotulo: 'Sistema' },
]

const CATEGORIA_VARIANT: Record<CategoriaEvento, 'default' | 'secondary' | 'success' | 'warning' | 'outline'> = {
  autenticacao: 'default',
  usuarios: 'secondary',
  convites: 'warning',
  governanca: 'success',
  sistema: 'outline',
}

export function AccessAuditPage() {
  const [eventos, setEventos] = React.useState<EventoAuditoria[]>([])
  const [carregando, setCarregando] = React.useState(true)
  const [erro, setErro] = React.useState<string | null>(null)
  const [categoria, setCategoria] = React.useState<'' | CategoriaEvento>('')
  const [termo, setTermo] = React.useState('')

  const carregar = React.useCallback(async (filtros: { categoria?: string; q?: string }) => {
    setCarregando(true)
    try {
      const dados = await adminService.auditoria(filtros)
      setEventos(dados)
      setErro(null)
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Não foi possível carregar a auditoria.')
    } finally {
      setCarregando(false)
    }
  }, [])

  React.useEffect(() => {
    void carregar({})
  }, [carregar])

  function aplicar(event: React.FormEvent) {
    event.preventDefault()
    void carregar({ categoria: categoria || undefined, q: termo.trim() || undefined })
  }

  function limpar() {
    setCategoria('')
    setTermo('')
    void carregar({})
  }

  return (
    <AdminPageShell
      etiqueta="Administração complementar"
      titulo="Auditoria de Acessos"
      subtitulo="Trilha de rastreabilidade das ações de autenticação, gestão de usuários, convites e configurações do sistema."
    >
      {erro && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-3.5 py-3 text-sm text-fx-alerta"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{erro}</span>
        </div>
      )}

      <Card>
        <CardHeader className="space-y-4">
          <div>
            <CardTitle className="flex items-center gap-2 text-xl">
              <ShieldCheck className="h-5 w-5 text-fx-azul" />
              Eventos registrados ({eventos.length})
            </CardTitle>
            <CardDescription>
              Registro imutável com autor, alvo, endereço IP e instante do evento.
            </CardDescription>
          </div>

          <form className="grid gap-3 sm:grid-cols-[minmax(200px,1fr)_minmax(170px,0.6fr)_auto]" onSubmit={aplicar}>
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-fx-cinza" aria-hidden="true" />
              <label className="sr-only" htmlFor="auditoria-termo">Buscar na auditoria</label>
              <Input
                id="auditoria-termo"
                value={termo}
                onChange={(event) => setTermo(event.target.value)}
                placeholder="Buscar por e-mail, ação ou descrição..."
                className="pl-9"
              />
            </div>

            <div className="relative">
              <label className="sr-only" htmlFor="auditoria-categoria">Filtrar por categoria</label>
              <select
                id="auditoria-categoria"
                value={categoria}
                onChange={(event) => setCategoria(event.target.value as '' | CategoriaEvento)}
                className="h-10 w-full appearance-none rounded-sm border border-fx-linha bg-white pl-3 pr-9 text-sm text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul"
              >
                {CATEGORIAS.map((item) => (
                  <option key={item.valor || 'todas'} value={item.valor}>{item.rotulo}</option>
                ))}
              </select>
              <ListFilter className="pointer-events-none absolute right-3 top-3 h-4 w-4 text-fx-cinza" aria-hidden="true" />
            </div>

            <div className="flex gap-2">
              <Button type="submit" size="sm" className="h-10">
                Filtrar
              </Button>
              <Button type="button" size="sm" variant="outline" className="h-10" onClick={limpar}>
                <RotateCcw className="h-3.5 w-3.5" />
                Limpar
              </Button>
            </div>
          </form>
        </CardHeader>

        <CardContent>
          {carregando ? (
            <p className="py-6 text-sm text-fx-cinza">Carregando eventos...</p>
          ) : eventos.length === 0 ? (
            <p className="py-6 text-sm text-fx-cinza">Nenhum evento encontrado para os filtros aplicados.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-fx-linha text-xs font-semibold uppercase tracking-wider text-fx-cinza">
                    <th className="py-2.5 pr-4">Data</th>
                    <th className="px-4 py-2.5">Categoria</th>
                    <th className="px-4 py-2.5">Ação</th>
                    <th className="px-4 py-2.5">Descrição</th>
                    <th className="px-4 py-2.5">Autor</th>
                    <th className="py-2.5 pl-4">IP</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-fx-linha/70">
                  {eventos.map((evento) => (
                    <tr key={evento.id} className="hover:bg-fx-nevoa/20">
                      <td className="whitespace-nowrap py-3 pr-4 text-xs text-fx-grafite">
                        {new Date(evento.criado_em).toLocaleString('pt-BR')}
                      </td>
                      <td className="px-4 py-3">
                        <Badge variant={CATEGORIA_VARIANT[evento.categoria]}>
                          {evento.categoria_label}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-fx-marinho">{evento.acao}</td>
                      <td className="px-4 py-3 text-xs text-fx-grafite">{evento.descricao}</td>
                      <td className="px-4 py-3 text-xs text-fx-grafite">
                        {evento.ator_email || evento.alvo_email || '—'}
                      </td>
                      <td className="py-3 pl-4 font-mono text-xs text-fx-cinza">{evento.ip ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </AdminPageShell>
  )
}
