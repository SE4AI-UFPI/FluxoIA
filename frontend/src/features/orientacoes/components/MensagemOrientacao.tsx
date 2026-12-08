import type { ReactNode } from 'react'
import { ORIENTACOES_TEXTS } from '@/constants/orientacoesTexts'
import type { MensagemChat, OpcaoDesambiguacao } from '@/types/orientacao'
import { FontesOficiais } from './FontesOficiais'
import { OpcoesDesambiguacao } from './OpcoesDesambiguacao'
import { PainelVoceEstaAqui } from './PainelVoceEstaAqui'

interface Props {
  mensagem: MensagemChat
  onEscolherOpcao?: (opcao: OpcaoDesambiguacao) => void
  desabilitado?: boolean
}

/** Converte `**negrito**` do texto do backend em `<strong>`, sem markdown completo. */
function comNegrito(texto: string): ReactNode[] {
  return texto.split(/(\*\*[^*]+\*\*)/g).map((parte, indice) => {
    const ehNegrito = parte.startsWith('**') && parte.endsWith('**') && parte.length > 4
    return ehNegrito ? (
      <strong key={indice} className="font-semibold text-fx-marinho">
        {parte.slice(2, -2)}
      </strong>
    ) : (
      <span key={indice}>{parte}</span>
    )
  })
}

export function MensagemOrientacao({ mensagem, onEscolherOpcao, desabilitado }: Props) {
  const doUsuario = mensagem.papel === 'usuario'
  const passos = mensagem.evidencias?.passos ?? []

  return (
    <li className={doUsuario ? 'flex justify-end' : 'flex justify-start'}>
      <article
        aria-label={doUsuario ? ORIENTACOES_TEXTS.rotulos.colaborador : ORIENTACOES_TEXTS.rotulos.assistente}
        className={[
          'max-w-[46rem] rounded-[12px] border px-4 py-3 text-sm leading-relaxed',
          doUsuario
            ? 'border-fx-azul/30 bg-fx-claro text-fx-grafite'
            : 'border-fx-linha bg-fx-papel text-fx-grafite',
        ].join(' ')}
      >
        <p className="whitespace-pre-line">{comNegrito(mensagem.texto)}</p>

        {!doUsuario && passos.length ? (
          <div className="mt-3">
            <PainelVoceEstaAqui passos={passos} etapaAtual={mensagem.evidencias?.etapa_atual} />
          </div>
        ) : null}

        {!doUsuario && mensagem.opcoes?.length && onEscolherOpcao ? (
          <OpcoesDesambiguacao
            opcoes={mensagem.opcoes}
            onEscolher={onEscolherOpcao}
            desabilitado={desabilitado}
          />
        ) : null}

        {!doUsuario && mensagem.fontes?.length ? (
          <FontesOficiais fontes={mensagem.fontes} emRevisao={mensagem.emRevisao} />
        ) : null}
      </article>
    </li>
  )
}
