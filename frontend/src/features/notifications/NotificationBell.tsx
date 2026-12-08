import * as React from 'react'
import { useNavigate } from 'react-router-dom'
import { Bell } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { notificacaoService } from '@/services/notificacaoService'

const INTERVALO_ATUALIZACAO_MS = 60_000

/** Sino do cabeçalho com contador de notificações internas não lidas. */
export function NotificationBell() {
  const navigate = useNavigate()
  const [naoLidas, setNaoLidas] = React.useState(0)

  React.useEffect(() => {
    let ativo = true

    const atualizar = () => {
      notificacaoService
        .contarNaoLidas()
        .then((total) => {
          if (ativo) setNaoLidas(total)
        })
        .catch(() => {
          if (ativo) setNaoLidas(0)
        })
    }

    atualizar()
    const intervalo = window.setInterval(atualizar, INTERVALO_ATUALIZACAO_MS)

    return () => {
      ativo = false
      window.clearInterval(intervalo)
    }
  }, [])

  return (
    <Button
      type="button"
      variant="ghost"
      size="icon"
      className="relative h-9 w-9"
      aria-label={
        naoLidas > 0 ? `Notificações (${naoLidas} não lidas)` : 'Notificações'
      }
      title="Notificações"
      onClick={() => navigate('/notificacoes')}
    >
      <Bell className="h-4 w-4" />
      {naoLidas > 0 && (
        <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-fx-alerta px-1 text-[10px] font-bold text-fx-papel">
          {naoLidas > 99 ? '99+' : naoLidas}
        </span>
      )}
    </Button>
  )
}
