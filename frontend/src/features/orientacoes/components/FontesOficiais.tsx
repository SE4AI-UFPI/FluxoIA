import { BadgeCheck, AlertTriangle } from 'lucide-react'
import { ORIENTACOES_TEXTS } from '@/constants/orientacoesTexts'
import type { FonteOrientacao } from '@/types/orientacao'

interface Props {
  fontes: FonteOrientacao[]
  emRevisao?: boolean
}

/**
 * Referências da resposta.
 *
 * Exibe somente dados publicados (processo, versão, data de validação). O trecho
 * da entrevista que originou cada etapa **não** é exposto aqui: esse vínculo é
 * interno e fica disponível apenas para usuários autenticados na tela de BPMN.
 */
export function FontesOficiais({ fontes, emRevisao = false }: Props) {
  if (!fontes.length) return null

  return (
    <footer className="mt-3 border-t border-fx-linha pt-2.5">
      <p className="text-[11px] font-semibold uppercase tracking-wide text-fx-cinza">
        {ORIENTACOES_TEXTS.fontes.titulo}
      </p>
      <ul className="mt-1 space-y-0.5">
        {fontes.map((fonte) => (
          <li key={fonte.processo_id} className="flex items-center gap-1.5 text-xs text-fx-grafite">
            <BadgeCheck className="h-3.5 w-3.5 shrink-0 text-fx-sucesso" aria-hidden="true" />
            <span>
              {fonte.processo}
              {fonte.codigo ? ` (${fonte.codigo})` : ''} · {ORIENTACOES_TEXTS.fontes.versao}{' '}
              {fonte.versao} · {ORIENTACOES_TEXTS.fontes.validadaEm} {fonte.validada_em}
            </span>
          </li>
        ))}
      </ul>

      {emRevisao ? (
        <p className="mt-1.5 flex items-start gap-1.5 text-xs text-fx-alerta">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          {ORIENTACOES_TEXTS.fontes.emRevisao}
        </p>
      ) : null}
    </footer>
  )
}
