import * as React from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Loader2, Send } from 'lucide-react'
import { ORIENTACOES_TEXTS } from '@/constants/orientacoesTexts'
import { Button } from '@/components/ui/button'
import { MensagemOrientacao } from '@/features/orientacoes/components/MensagemOrientacao'
import { MenuPublico } from '@/features/navigation/public-menu'
import { orientacoesService } from '@/services/orientacoesService'
import type { MensagemChat, OpcaoDesambiguacao, RespostaOrientacao } from '@/types/orientacao'

type EstadoServico = 'carregando' | 'pronto' | 'indisponivel'

function novoId(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `m-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

export function OrientacoesPage() {
  const [estado, setEstado] = React.useState<EstadoServico>('carregando')
  const [mensagens, setMensagens] = React.useState<MensagemChat[]>([])
  const [consultaId, setConsultaId] = React.useState<string | null>(null)
  const [texto, setTexto] = React.useState('')
  const [enviando, setEnviando] = React.useState(false)
  const [erro, setErro] = React.useState<string | null>(null)
  const [aviso, setAviso] = React.useState('')
  const [feedbackEnviado, setFeedbackEnviado] = React.useState(false)

  React.useEffect(() => {
    let ativo = true

    orientacoesService
      .obterStatus()
      .then((status) => {
        if (ativo) setEstado(status.habilitado ? 'pronto' : 'indisponivel')
      })
      .catch(() => {
        if (ativo) setEstado('indisponivel')
      })

    return () => {
      ativo = false
    }
  }, [])

  const registrarResposta = React.useCallback((resposta: RespostaOrientacao) => {
    setConsultaId(resposta.consulta_id)
    setAviso(resposta.aviso)
    setFeedbackEnviado(false)
    setMensagens((anterior) => [
      ...anterior,
      {
        id: novoId(),
        papel: 'assistente',
        texto: resposta.resposta || resposta.aviso,
        opcoes: resposta.opcoes,
        evidencias: resposta.evidencias,
        fontes: resposta.fontes,
        emRevisao: resposta.em_revisao,
      },
    ])
  }, [])

  const responder = React.useCallback(
    async (rotuloUsuario: string, envio: string) => {
      setEnviando(true)
      setErro(null)
      setAviso('')
      setMensagens((anterior) => [...anterior, { id: novoId(), papel: 'usuario', texto: rotuloUsuario }])

      try {
        const resposta = consultaId
          ? await orientacoesService.continuar(consultaId, envio)
          : await orientacoesService.consultar(envio)
        registrarResposta(resposta)
      } catch {
        setErro(ORIENTACOES_TEXTS.erroTexto)
      } finally {
        setEnviando(false)
        setTexto('')
      }
    },
    [consultaId, registrarResposta],
  )

  function enviar(evento: React.FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const pergunta = texto.trim()
    if (!pergunta || enviando) return
    void responder(pergunta, pergunta)
  }

  function escolherOpcao(opcao: OpcaoDesambiguacao) {
    if (enviando) return
    const rotulo = opcao.acao === 'nenhum' ? ORIENTACOES_TEXTS.rotulos.opcaoNenhum : opcao.nome
    const envio = opcao.acao === 'nenhum' ? 'nenhum destes' : (opcao.processo_id ?? opcao.nome)
    void responder(rotulo, envio)
  }

  async function avaliar(util: boolean) {
    if (!consultaId) return
    try {
      await orientacoesService.avaliar(consultaId, util)
      setFeedbackEnviado(true)
    } catch {
      setFeedbackEnviado(true)
    }
  }

  function reiniciar() {
    setMensagens([])
    setConsultaId(null)
    setTexto('')
    setErro(null)
    setAviso('')
    setFeedbackEnviado(false)
  }

  if (estado === 'carregando') {
    return (
      <main className="grid min-h-screen place-items-center bg-fx-fundo text-fx-cinza">
        <p className="flex items-center gap-2 text-sm">
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
          {ORIENTACOES_TEXTS.carregando}
        </p>
      </main>
    )
  }

  if (estado === 'indisponivel') {
    return (
      <main className="min-h-screen bg-fx-fundo px-6 py-16">
        <div className="mx-auto max-w-xl rounded-[14px] border border-fx-linha bg-fx-papel p-8 text-center">
          <h1 className="text-xl font-semibold text-fx-marinho">{ORIENTACOES_TEXTS.indisponivelTitulo}</h1>
          <p className="mt-2 text-sm text-fx-cinza">{ORIENTACOES_TEXTS.indisponivelTexto}</p>
          <Link
            to="/login"
            className="mt-5 inline-flex items-center gap-1.5 text-sm font-semibold text-fx-azul hover:underline"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            {ORIENTACOES_TEXTS.entrar}
          </Link>
        </div>
      </main>
    )
  }

  const ultima = mensagens[mensagens.length - 1]
  const podeAvaliar = Boolean(consultaId) && ultima?.papel === 'assistente' && !enviando

  return (
    <div className="min-h-screen bg-fx-fundo text-fx-grafite">
      <MenuPublico />

      <main className="mx-auto w-full max-w-3xl px-4 py-8 sm:px-6">
        <header className="mb-6">
          <h1 className="text-2xl font-semibold text-fx-marinho">{ORIENTACOES_TEXTS.titulo}</h1>
          <p className="mt-1 text-sm text-fx-cinza">{ORIENTACOES_TEXTS.subtitulo}</p>
          <p className="mt-2 rounded-sm border border-fx-linha bg-fx-nevoa/60 px-3 py-2 text-xs text-fx-cinza">
            {ORIENTACOES_TEXTS.avisoBase}
          </p>
        </header>

        {mensagens.length ? (
          <ul
            role="log"
            aria-live="polite"
            aria-relevant="additions"
            aria-label={ORIENTACOES_TEXTS.rotulos.listaMensagens}
            className="space-y-3"
          >
            {mensagens.map((mensagem) => (
              <MensagemOrientacao
                key={mensagem.id}
                mensagem={mensagem}
                onEscolherOpcao={escolherOpcao}
                desabilitado={enviando}
              />
            ))}
          </ul>
        ) : (
          <p className="rounded-[12px] border border-dashed border-fx-linha bg-fx-papel px-4 py-6 text-sm text-fx-cinza">
            {ORIENTACOES_TEXTS.avisoPrivacidade}
          </p>
        )}

        {aviso ? (
          <p role="status" className="mt-3 text-sm text-fx-alerta">
            {aviso}
          </p>
        ) : null}

        {erro ? (
          <p role="alert" className="mt-3 rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-3 py-2 text-sm text-fx-alerta">
            {erro}
          </p>
        ) : null}

        {podeAvaliar ? (
          <div className="mt-4 flex flex-wrap items-center gap-2 text-sm text-fx-cinza">
            {feedbackEnviado ? (
              <span role="status">{ORIENTACOES_TEXTS.feedback.obrigado}</span>
            ) : (
              <>
                <span>{ORIENTACOES_TEXTS.feedback.pergunta}</span>
                <Button type="button" size="sm" variant="outline" onClick={() => void avaliar(true)}>
                  {ORIENTACOES_TEXTS.feedback.util}
                </Button>
                <Button type="button" size="sm" variant="outline" onClick={() => void avaliar(false)}>
                  {ORIENTACOES_TEXTS.feedback.inutil}
                </Button>
              </>
            )}
          </div>
        ) : null}

        <form onSubmit={enviar} className="mt-6 space-y-2">
          <label htmlFor="pergunta-orientacao" className="block text-sm font-medium text-fx-grafite">
            {ORIENTACOES_TEXTS.campoLabel}
          </label>
          <textarea
            id="pergunta-orientacao"
            value={texto}
            onChange={(evento) => setTexto(evento.target.value)}
            placeholder={ORIENTACOES_TEXTS.campoPlaceholder}
            rows={3}
            maxLength={1000}
            disabled={enviando}
            className="w-full resize-y rounded-[10px] border border-fx-linha bg-fx-papel px-3.5 py-2.5 text-sm text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul disabled:opacity-60"
          />

          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-fx-cinza">{ORIENTACOES_TEXTS.avisoPrivacidade}</p>
            <div className="flex items-center gap-2">
              {mensagens.length ? (
                <Button type="button" variant="ghost" size="sm" onClick={reiniciar} disabled={enviando}>
                  {ORIENTACOES_TEXTS.novaConsulta}
                </Button>
              ) : null}
              <Button type="submit" size="sm" disabled={enviando || !texto.trim()}>
                {enviando ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    {ORIENTACOES_TEXTS.enviando}
                  </>
                ) : (
                  <>
                    <Send className="h-4 w-4" aria-hidden="true" />
                    {ORIENTACOES_TEXTS.enviar}
                  </>
                )}
              </Button>
            </div>
          </div>
        </form>
      </main>
    </div>
  )
}
