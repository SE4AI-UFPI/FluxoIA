interface UsersSummaryProps {
  totalGeral: number
  totalFiltrado: number
  ativos: number
  inativos: number
  convitesPendentes: number
}

interface ItemResumo {
  rotulo: string
  valor: number
}

const formatar = (valor: number) => valor.toLocaleString('pt-BR')

/** Contadores da gestão de usuários; os status refletem os filtros aplicados. */
export function UsersSummary({
  totalGeral,
  totalFiltrado,
  ativos,
  inativos,
  convitesPendentes,
}: UsersSummaryProps) {
  const itens: ItemResumo[] = [
    { rotulo: 'Total de Usuários', valor: totalGeral },
    { rotulo: 'Ativos', valor: ativos },
    { rotulo: 'Inativos', valor: inativos },
    { rotulo: 'Convites Pendentes', valor: convitesPendentes },
  ]

  const filtroAtivo = totalFiltrado !== totalGeral

  return (
    <div className="flex flex-wrap items-center gap-x-5 gap-y-1 text-xs text-fx-cinza">
      {itens.map((item) => (
        <span key={item.rotulo}>
          {item.rotulo}:{' '}
          <strong className="text-sm font-semibold text-fx-marinho">{formatar(item.valor)}</strong>
        </span>
      ))}
      {filtroAtivo && (
        <span className="text-fx-azul">
          {formatar(totalFiltrado)} resultado(s) com os filtros aplicados
        </span>
      )}
    </div>
  )
}
