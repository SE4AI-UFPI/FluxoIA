import * as React from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/contexts/AuthContext'

interface AdminPageShellProps {
  etiqueta: string
  titulo: string
  subtitulo: string
  acao?: React.ReactNode
  children: React.ReactNode
}

export function AdminPageShell({ etiqueta, titulo, subtitulo, acao, children }: AdminPageShellProps) {
  const navigate = useNavigate()
  const { user, logout } = useAuth()

  return (
    <div className="min-h-screen bg-fx-fundo text-fx-grafite">
      <header className="border-b border-fx-linha bg-fx-papel">
        <div className="mx-auto flex min-h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          <img src="/logo/fluxoia-horizontal-cor.svg" alt="FluxoIA" className="h-8 w-auto select-none" />
          <div className="flex items-center gap-3">
            <div className="hidden flex-col items-end sm:flex">
              <span className="text-sm font-semibold text-fx-marinho">{user?.nome}</span>
              <span className="text-xs text-fx-cinza">{user?.email}</span>
            </div>
            <Badge variant="secondary">Administrador</Badge>
            <Button variant="outline" size="sm" onClick={logout}>
              Sair
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl space-y-6 px-4 py-7 sm:px-6 sm:py-9">
        <Button type="button" variant="ghost" size="sm" onClick={() => navigate('/usuarios')}>
          <ArrowLeft className="h-4 w-4" />
          Voltar ao painel administrativo
        </Button>

        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-fx-cinza">{etiqueta}</p>
            <h1 className="font-serif text-3xl font-semibold leading-tight text-fx-marinho">{titulo}</h1>
            <p className="max-w-2xl text-sm leading-relaxed text-fx-cinza">{subtitulo}</p>
          </div>
          {acao}
        </div>

        {children}
      </main>
    </div>
  )
}
