import * as React from 'react'
import { AlertCircle, Building2, MapPin, Users } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { adminService } from '@/services/adminService'
import type { SetorAgregado } from '@/types/admin'
import { AdminPageShell } from '@/features/admin/shared/AdminPageShell'

export function SectorsPage() {
  const [setores, setSetores] = React.useState<SetorAgregado[]>([])
  const [carregando, setCarregando] = React.useState(true)
  const [erro, setErro] = React.useState<string | null>(null)

  React.useEffect(() => {
    let ativo = true
    adminService
      .setores()
      .then((dados) => {
        if (ativo) setSetores(dados)
      })
      .catch((err: unknown) => {
        if (ativo) setErro(err instanceof Error ? err.message : 'Não foi possível carregar as unidades.')
      })
      .finally(() => {
        if (ativo) setCarregando(false)
      })
    return () => {
      ativo = false
    }
  }, [])

  const totalOrgaos = React.useMemo(
    () => new Set(setores.map((item) => item.secretaria)).size,
    [setores],
  )
  const totalUsuarios = React.useMemo(
    () => setores.reduce((acumulado, item) => acumulado + item.total_usuarios, 0),
    [setores],
  )

  return (
    <AdminPageShell
      etiqueta="Administração complementar"
      titulo="Setores e Unidades"
      subtitulo="Distribuição dos servidores por órgão e unidade, com base no escopo de atuação registrado em cada conta."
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

      <section className="grid grid-cols-2 gap-3 lg:grid-cols-3">
        <Card>
          <CardContent className="flex items-start justify-between gap-3 pt-5">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-fx-cinza">Órgãos</p>
              <p className="mt-2 text-2xl font-semibold text-fx-marinho">{totalOrgaos}</p>
            </div>
            <Building2 className="h-5 w-5 text-fx-azul" aria-hidden="true" />
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-start justify-between gap-3 pt-5">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-fx-cinza">Unidades</p>
              <p className="mt-2 text-2xl font-semibold text-fx-marinho">{setores.length}</p>
            </div>
            <MapPin className="h-5 w-5 text-fx-azul" aria-hidden="true" />
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-start justify-between gap-3 pt-5">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-fx-cinza">Servidores</p>
              <p className="mt-2 text-2xl font-semibold text-fx-marinho">{totalUsuarios}</p>
            </div>
            <Users className="h-5 w-5 text-fx-sucesso" aria-hidden="true" />
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle className="text-xl">Unidades com servidores vinculados</CardTitle>
          <CardDescription>Contagem consolidada por órgão e unidade.</CardDescription>
        </CardHeader>
        <CardContent>
          {carregando ? (
            <p className="text-sm text-fx-cinza">Carregando unidades...</p>
          ) : setores.length === 0 ? (
            <p className="text-sm text-fx-cinza">Nenhuma unidade com servidores vinculados.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-fx-linha text-xs font-semibold uppercase tracking-wider text-fx-cinza">
                    <th className="py-2.5 pr-4">Órgão / Secretaria</th>
                    <th className="px-4 py-2.5">Unidade / Setor</th>
                    <th className="px-4 py-2.5 text-right">Servidores</th>
                    <th className="py-2.5 pl-4 text-right">Ativos</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-fx-linha/70">
                  {setores.map((item) => (
                    <tr key={`${item.secretaria}-${item.setor}`} className="hover:bg-fx-nevoa/20">
                      <td className="py-3 pr-4 font-medium text-fx-marinho">{item.secretaria}</td>
                      <td className="px-4 py-3 text-fx-grafite">{item.setor || '—'}</td>
                      <td className="px-4 py-3 text-right font-semibold text-fx-marinho">
                        {item.total_usuarios}
                      </td>
                      <td className="py-3 pl-4 text-right">
                        <Badge variant={item.usuarios_ativos > 0 ? 'success' : 'outline'}>
                          {item.usuarios_ativos}
                        </Badge>
                      </td>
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
