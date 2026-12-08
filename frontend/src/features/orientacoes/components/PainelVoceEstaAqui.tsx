import { MapPin } from 'lucide-react'
import { ORIENTACOES_TEXTS } from '@/constants/orientacoesTexts'
import type { PassoOrientacao } from '@/types/orientacao'

interface Props {
  passos: PassoOrientacao[]
  etapaAtual?: string
}

/**
 * Painel "Você está aqui": lista as etapas oficiais na ordem e destaca a etapa
 * que corresponde à dúvida do colaborador (`aria-current="step"`).
 */
export function PainelVoceEstaAqui({ passos, etapaAtual }: Props) {
  if (!passos.length) return null

  const destacada = etapaAtual && passos.some((passo) => passo.nome === etapaAtual) ? etapaAtual : ''

  return (
    <section
      aria-label={ORIENTACOES_TEXTS.voceEstaAqui.titulo}
      className="rounded-[10px] border border-fx-linha bg-fx-nevoa/60 p-3.5"
    >
      <h4 className="mb-1 flex items-center gap-1.5 text-[13px] font-semibold text-fx-marinho">
        <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
        {ORIENTACOES_TEXTS.voceEstaAqui.titulo}
      </h4>
      <p className="mb-2 text-xs text-fx-cinza">
        {destacada ? ORIENTACOES_TEXTS.voceEstaAqui.descricao : ORIENTACOES_TEXTS.voceEstaAqui.semEtapa}
      </p>

      <ol className="space-y-1">
        {passos.map((passo) => {
          const atual = Boolean(destacada) && passo.nome === destacada
          return (
            <li
              key={passo.elemento_id || `${passo.ordem}-${passo.nome}`}
              aria-current={atual ? 'step' : undefined}
              data-etapa-atual={atual ? 'true' : 'false'}
              className={[
                'rounded-sm px-2.5 py-1.5 text-xs leading-relaxed',
                atual
                  ? 'border-l-4 border-fx-azul bg-fx-papel font-semibold text-fx-marinho'
                  : 'text-fx-grafite',
              ].join(' ')}
            >
              <span className="mr-1 tabular-nums text-fx-cinza">{passo.ordem}.</span>
              {passo.nome}
              {passo.raia ? <span className="ml-1 text-fx-cinza">({passo.raia})</span> : null}
              {atual ? (
                <span className="ml-2 rounded-full bg-fx-azul/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-fx-azul">
                  {ORIENTACOES_TEXTS.voceEstaAqui.marcador}
                </span>
              ) : null}
            </li>
          )
        })}
      </ol>
    </section>
  )
}
