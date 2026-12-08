import { HelpCircle, Workflow } from 'lucide-react'
import { ORIENTACOES_TEXTS } from '@/constants/orientacoesTexts'
import type { OpcaoDesambiguacao } from '@/types/orientacao'

interface Props {
  opcoes: OpcaoDesambiguacao[]
  onEscolher: (opcao: OpcaoDesambiguacao) => void
  desabilitado?: boolean
}

/**
 * Opções de desambiguação.
 *
 * Cada candidato mostra o nome, o setor e uma linha de escopo (objetivo do
 * processo). A opção "Nenhum destes" usa exatamente o mesmo componente/peso
 * visual dos candidatos e leva ao fluxo de aviso de processo faltante.
 */
export function OpcoesDesambiguacao({ opcoes, onEscolher, desabilitado = false }: Props) {
  if (!opcoes.length) return null

  return (
    <div className="mt-3 space-y-2">
      <p className="text-[13px] font-semibold text-fx-marinho">{ORIENTACOES_TEXTS.opcoesTitulo}</p>
      <p className="text-xs text-fx-cinza">{ORIENTACOES_TEXTS.opcoesAjuda}</p>

      <ul className="space-y-2">
        {opcoes.map((opcao) => {
          const ehNenhum = opcao.acao === 'nenhum'
          const Icone = ehNenhum ? HelpCircle : Workflow
          return (
            <li key={opcao.processo_id ?? 'nenhum'}>
              <button
                type="button"
                onClick={() => onEscolher(opcao)}
                disabled={desabilitado}
                data-acao={opcao.acao}
                className="w-full rounded-[10px] border border-fx-linha bg-fx-papel px-3.5 py-2.5 text-left transition-colors hover:border-fx-azul hover:bg-fx-claro/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul disabled:cursor-not-allowed disabled:opacity-60"
              >
                <span className="flex items-start gap-2">
                  <Icone className="mt-0.5 h-4 w-4 shrink-0 text-fx-azul" aria-hidden="true" />
                  <span className="min-w-0">
                    <span className="block text-[13px] font-semibold text-fx-grafite">
                      {ehNenhum ? ORIENTACOES_TEXTS.rotulos.opcaoNenhum : opcao.nome}
                      {!ehNenhum && opcao.setor ? (
                        <span className="ml-1 font-normal text-fx-cinza">— {opcao.setor}</span>
                      ) : null}
                    </span>
                    <span className="mt-0.5 block text-xs leading-relaxed text-fx-cinza">
                      {opcao.escopo}
                    </span>
                  </span>
                </span>
              </button>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
