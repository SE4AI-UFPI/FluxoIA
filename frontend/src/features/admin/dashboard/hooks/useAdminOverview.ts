import * as React from 'react'
import { adminService } from '@/services/adminService'
import type { ConviteUsuario, ResumoAdministrativo } from '@/types/admin'

interface UseAdminOverviewResult {
  resumo: ResumoAdministrativo | null
  convites: ConviteUsuario[]
  unidades: string[]
  carregando: boolean
  erro: string | null
  recarregarResumo: () => Promise<void>
  substituirConvite: (convite: ConviteUsuario) => void
}

function coletarUnidades(setores: Array<{ secretaria: string; setor: string }>): string[] {
  const unidades = new Set<string>()

  for (const linha of setores) {
    const referencia = linha.setor?.trim() || linha.secretaria?.trim()
    if (referencia) unidades.add(referencia)
  }

  return [...unidades].sort((a, b) => a.localeCompare(b, 'pt-BR'))
}

/** Carrega indicadores, convites e unidades disponíveis para os filtros. */
export function useAdminOverview(): UseAdminOverviewResult {
  const [resumo, setResumo] = React.useState<ResumoAdministrativo | null>(null)
  const [convites, setConvites] = React.useState<ConviteUsuario[]>([])
  const [unidades, setUnidades] = React.useState<string[]>([])
  const [carregando, setCarregando] = React.useState(true)
  const [erro, setErro] = React.useState<string | null>(null)

  const recarregarResumo = React.useCallback(async () => {
    setCarregando(true)
    try {
      const [resumoAtualizado, convitesAtualizados, setores] = await Promise.all([
        adminService.resumo(),
        adminService.listarConvites(),
        adminService.setores(),
      ])
      setResumo(resumoAtualizado)
      setConvites(convitesAtualizados)
      setUnidades(coletarUnidades(setores))
      setErro(null)
    } catch (falha) {
      setErro(
        falha instanceof Error ? falha.message : 'Não foi possível carregar o painel administrativo.',
      )
    } finally {
      setCarregando(false)
    }
  }, [])

  React.useEffect(() => {
    void recarregarResumo()
  }, [recarregarResumo])

  const substituirConvite = React.useCallback((conviteAtualizado: ConviteUsuario) => {
    setConvites((atuais) =>
      atuais.map((convite) => (convite.id === conviteAtualizado.id ? conviteAtualizado : convite)),
    )
  }, [])

  return {
    resumo,
    convites,
    unidades,
    carregando,
    erro,
    recarregarResumo,
    substituirConvite,
  }
}
