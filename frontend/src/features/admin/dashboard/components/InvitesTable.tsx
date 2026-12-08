import { Ban, ClipboardCopy, MailPlus, RefreshCw, Send } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  STATUS_CONVITE_LABEL,
  type ConviteUsuario,
  type StatusConvite,
} from '@/types/admin'
import { PAPEL_LABEL } from '@/types/auth'

const VARIANTE_STATUS: Record<StatusConvite, 'success' | 'warning' | 'outline' | 'secondary'> = {
  pendente: 'warning',
  aceito: 'success',
  expirado: 'outline',
  cancelado: 'secondary',
}

interface InvitesTableProps {
  convites: ConviteUsuario[]
  carregando: boolean
  processandoId: string | null
  onReenviar: (convite: ConviteUsuario) => void
  onCancelar: (convite: ConviteUsuario) => void
  onCopiarLink: (convite: ConviteUsuario) => void
  onConvidar: () => void
}

function formatarData(valor: string | null): string {
  if (!valor) return '—'
  return new Date(valor).toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function InvitesTable({
  convites,
  carregando,
  processandoId,
  onReenviar,
  onCancelar,
  onCopiarLink,
  onConvidar,
}: InvitesTableProps) {
  if (carregando) {
    return <p className="py-8 text-sm text-fx-cinza">Carregando convites...</p>
  }

  if (convites.length === 0) {
    return (
      <div className="space-y-3 py-8 text-center">
        <p className="text-sm text-fx-cinza">Nenhum convite registrado até o momento.</p>
        <Button type="button" variant="outline" size="sm" onClick={onConvidar}>
          <MailPlus className="h-4 w-4" />
          Convidar servidor
        </Button>
      </div>
    )
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-fx-linha text-xs font-semibold uppercase tracking-wider text-fx-cinza">
            <th scope="col" className="py-2.5 pr-4">Nome</th>
            <th scope="col" className="px-4 py-2.5">E-mail</th>
            <th scope="col" className="px-4 py-2.5">Perfil</th>
            <th scope="col" className="px-4 py-2.5">Envio</th>
            <th scope="col" className="px-4 py-2.5">Expiração</th>
            <th scope="col" className="px-4 py-2.5">Status</th>
            <th scope="col" className="py-2.5 pl-4 text-right">Ações</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-fx-linha/70">
          {convites.map((convite) => {
            const encerrado =
              convite.status_efetivo === 'aceito' || convite.status_efetivo === 'cancelado'
            const processando = processandoId === convite.id

            return (
              <tr key={convite.id} className="hover:bg-fx-nevoa/20">
                <td className="py-3 pr-4">
                  <p className="font-semibold text-fx-marinho">{convite.nome}</p>
                  <p className="text-[11px] text-fx-cinza">
                    {convite.tipo === 'ativacao' ? 'Ativação de conta' : 'Convite de cadastro'}
                  </p>
                </td>
                <td className="px-4 py-3 text-xs text-fx-grafite">{convite.email}</td>
                <td className="px-4 py-3">
                  <Badge variant="secondary">{PAPEL_LABEL[convite.papel]}</Badge>
                </td>
                <td className="px-4 py-3 text-xs text-fx-grafite">{formatarData(convite.criado_em)}</td>
                <td className="px-4 py-3 text-xs text-fx-grafite">{formatarData(convite.expira_em)}</td>
                <td className="px-4 py-3">
                  <Badge variant={VARIANTE_STATUS[convite.status_efetivo]}>
                    {STATUS_CONVITE_LABEL[convite.status_efetivo]}
                  </Badge>
                </td>
                <td className="py-3 pl-4 text-right">
                  <div className="inline-flex items-center gap-1.5">
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8"
                      aria-label={`Copiar link do convite de ${convite.nome}`}
                      title="Copiar link de ativação"
                      onClick={() => onCopiarLink(convite)}
                    >
                      <ClipboardCopy className="h-4 w-4" />
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={encerrado || processando}
                      onClick={() => onReenviar(convite)}
                    >
                      {processando ? (
                        <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Send className="h-3.5 w-3.5" />
                      )}
                      Reenviar
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 text-fx-alerta hover:text-fx-alerta disabled:opacity-40"
                      aria-label={`Cancelar convite de ${convite.nome}`}
                      title="Cancelar convite"
                      disabled={encerrado || processando}
                      onClick={() => onCancelar(convite)}
                    >
                      <Ban className="h-4 w-4" />
                    </Button>
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
