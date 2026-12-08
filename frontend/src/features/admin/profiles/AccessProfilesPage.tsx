import * as React from 'react'
import { AlertCircle, CheckCircle2, ShieldCheck, Users } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { adminService } from '@/services/adminService'
import type { PerfilAcesso } from '@/types/admin'
import { AdminPageShell } from '@/features/admin/shared/AdminPageShell'

export function AccessProfilesPage() {
  const [perfis, setPerfis] = React.useState<PerfilAcesso[]>([])
  const [carregando, setCarregando] = React.useState(true)
  const [erro, setErro] = React.useState<string | null>(null)

  React.useEffect(() => {
    let ativo = true
    adminService
      .perfis()
      .then((dados) => {
        if (ativo) setPerfis(dados)
      })
      .catch((err: unknown) => {
        if (ativo) setErro(err instanceof Error ? err.message : 'Não foi possível carregar os perfis.')
      })
      .finally(() => {
        if (ativo) setCarregando(false)
      })
    return () => {
      ativo = false
    }
  }, [])

  return (
    <AdminPageShell
      etiqueta="Administração complementar"
      titulo="Perfis e Permissões"
      subtitulo="Catálogo RBAC da plataforma: cada perfil define o escopo de atuação e as permissões concedidas aos servidores."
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

      {carregando ? (
        <p className="text-sm text-fx-cinza">Carregando perfis de acesso...</p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {perfis.map((perfil) => (
            <Card key={perfil.valor}>
              <CardHeader>
                <div className="flex items-start justify-between gap-3">
                  <div className="space-y-1">
                    <CardTitle className="flex items-center gap-2 text-lg">
                      <ShieldCheck className="h-5 w-5 text-fx-azul" />
                      {perfil.rotulo}
                    </CardTitle>
                    <CardDescription>{perfil.descricao}</CardDescription>
                  </div>
                  <Badge variant="secondary">
                    <Users className="mr-1 h-3 w-3" />
                    {perfil.total_usuarios}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent>
                <ul className="space-y-1.5">
                  {perfil.permissoes.map((permissao) => (
                    <li key={permissao} className="flex items-start gap-2 text-sm text-fx-grafite">
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-fx-sucesso" aria-hidden="true" />
                      <span>{permissao}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </AdminPageShell>
  )
}
