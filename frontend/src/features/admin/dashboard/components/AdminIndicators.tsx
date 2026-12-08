import { CheckCircle2, MailPlus, ShieldCheck, UserX, Users } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import type { ResumoAdministrativo } from '@/types/admin'

interface AdminIndicatorsProps {
  resumo: ResumoAdministrativo | null
}

interface IndicadorConfig {
  titulo: string
  valor: number
  descricao: string
  Icone: typeof Users
  cor: string
}

export function AdminIndicators({ resumo }: AdminIndicatorsProps) {
  const indicadores: IndicadorConfig[] = [
    {
      titulo: 'Usuários Ativos',
      valor: resumo?.usuarios_ativos ?? 0,
      descricao: 'Contas com acesso liberado',
      Icone: CheckCircle2,
      cor: 'text-fx-sucesso',
    },
    {
      titulo: 'Usuários Inativos',
      valor: resumo?.usuarios_inativos ?? 0,
      descricao: 'Contas desativadas',
      Icone: UserX,
      cor: 'text-fx-alerta',
    },
    {
      titulo: 'Convites Pendentes',
      valor: resumo?.convites_pendentes ?? 0,
      descricao: 'Aguardando conclusão do cadastro',
      Icone: MailPlus,
      cor: 'text-fx-azul',
    },
    {
      titulo: 'Perfis de Acesso',
      valor: resumo?.perfis_acesso ?? 0,
      descricao: 'Perfis RBAC em uso',
      Icone: ShieldCheck,
      cor: 'text-fx-azul',
    },
  ]

  return (
    <section aria-label="Indicadores administrativos" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {indicadores.map(({ titulo, valor, descricao, Icone, cor }) => (
        <Card key={titulo}>
          <CardContent className="flex items-start justify-between gap-3 pt-5">
            <div className="min-w-0">
              <p className="text-xs font-semibold uppercase tracking-wide text-fx-cinza">{titulo}</p>
              <p className="mt-2 text-3xl font-semibold text-fx-marinho">{valor}</p>
              <p className="mt-1 truncate text-[11px] text-fx-cinza">{descricao}</p>
            </div>
            <Icone className={`h-5 w-5 shrink-0 ${cor}`} aria-hidden="true" />
          </CardContent>
        </Card>
      ))}
    </section>
  )
}
