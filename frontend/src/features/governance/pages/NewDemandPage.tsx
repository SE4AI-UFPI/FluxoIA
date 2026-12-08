import * as React from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertCircle, ArrowLeft, Check, Send, UserCheck } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { SETORES_INSTITUCIONAIS } from '@/constants/institutionalSectors'
import { useAuth } from '@/contexts/AuthContext'
import {
  governanceService,
  type ResponsavelDisponivel,
} from '@/features/governance/services/governance.service'
import { PAPEL_LABEL } from '@/types/auth'
import type { PrioridadeDemanda } from '@/features/supervisor/types/supervisor.types'

interface FormularioDemanda {
  nome: string
  setor: string
  objetivo: string
  descricao: string
  responsavel: string
  prioridade: PrioridadeDemanda
  prazo: string
}

const PRIORIDADES: Array<{ valor: PrioridadeDemanda; rotulo: string }> = [
  { valor: 'baixa', rotulo: 'Baixa' },
  { valor: 'media', rotulo: 'Média' },
  { valor: 'alta', rotulo: 'Alta' },
  { valor: 'urgente', rotulo: 'Urgente' },
]

/** Prazo padrão: 7 dias a partir de hoje. */
function prazoPadrao(): string {
  const data = new Date()
  data.setDate(data.getDate() + 7)
  return data.toISOString().slice(0, 10)
}

export function NewDemandPage() {
  const navigate = useNavigate()
  const { user, logout } = useAuth()

  const [responsaveis, setResponsaveis] = React.useState<ResponsavelDisponivel[]>([])
  const [form, setForm] = React.useState<FormularioDemanda>({
    nome: '',
    setor: user?.setor ?? '',
    objetivo: '',
    descricao: '',
    responsavel: '',
    prioridade: 'media',
    prazo: prazoPadrao(),
  })
  const [erro, setErro] = React.useState<string | null>(null)
  const [enviando, setEnviando] = React.useState(false)
  const [criada, setCriada] = React.useState<{ nome: string; responsavel: string } | null>(null)

  React.useEffect(() => {
    let ativo = true
    governanceService
      .listarResponsaveis()
      .then((dados) => {
        if (!ativo) return
        setResponsaveis(dados)
        setForm((atual) => ({
          ...atual,
          responsavel: atual.responsavel || (dados[0]?.id ?? ''),
        }))
      })
      .catch(() => {
        if (ativo) setResponsaveis([])
      })
    return () => {
      ativo = false
    }
  }, [])

  if (!user) return null

  function atualizar<Campo extends keyof FormularioDemanda>(
    campo: Campo,
    valor: FormularioDemanda[Campo],
  ) {
    setForm((atual) => ({ ...atual, [campo]: valor }))
  }

  async function enviar(event: React.FormEvent) {
    event.preventDefault()
    setErro(null)

    if (!form.nome.trim()) return setErro('Informe o nome da demanda.')
    if (!form.setor.trim()) return setErro('Informe o setor da demanda.')
    if (!form.objetivo.trim()) return setErro('Descreva o objetivo do mapeamento.')
    if (!form.responsavel) return setErro('Selecione o responsável pelo mapeamento.')
    if (!form.prazo) return setErro('Informe o prazo de entrega da demanda.')

    setEnviando(true)
    try {
      const processo = await governanceService.criarDemanda({
        nome: form.nome.trim(),
        setor: form.setor.trim(),
        objetivo: form.objetivo.trim(),
        descricao: form.descricao.trim(),
        responsavel: form.responsavel,
        prioridade: form.prioridade,
        prazo: form.prazo,
      })
      const responsavel = responsaveis.find((item) => item.id === form.responsavel)
      setCriada({ nome: processo.codigo ?? form.nome.trim(), responsavel: responsavel?.nome ?? '' })
    } catch (falha) {
      setErro(falha instanceof Error ? falha.message : 'Não foi possível criar a demanda.')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="min-h-screen bg-fx-fundo text-fx-grafite">
      <header className="border-b border-fx-linha bg-fx-papel">
        <div className="mx-auto flex min-h-16 max-w-4xl items-center justify-between gap-4 px-4 sm:px-6">
          <img src="/logo/fluxoia-horizontal-cor.svg" alt="FluxoIA" className="h-8 w-auto select-none" />
          <div className="flex items-center gap-3">
            <span className="hidden text-sm font-semibold text-fx-marinho sm:inline">{user.nome}</span>
            <Badge variant="secondary">{PAPEL_LABEL[user.papel]}</Badge>
            <Button variant="outline" size="sm" onClick={logout}>
              Sair
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-4xl space-y-6 px-4 py-7 sm:px-6 sm:py-9">
        <Button type="button" variant="ghost" size="sm" onClick={() => navigate('/governanca')}>
          <ArrowLeft className="h-4 w-4" />
          Voltar à governança
        </Button>

        <div className="space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-fx-cinza">
            Fluxo hierárquico · etapa 1
          </p>
          <h1 className="font-serif text-3xl font-semibold leading-tight text-fx-marinho">
            Nova Demanda de Mapeamento
          </h1>
          <p className="max-w-2xl text-sm leading-relaxed text-fx-cinza">
            Crie a demanda e atribua o servidor responsável. Ele receberá uma notificação interna e
            um e-mail para executar o mapeamento.
          </p>
        </div>

        {erro && (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-3.5 py-3 text-sm text-fx-alerta"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{erro}</span>
          </div>
        )}

        {criada ? (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-xl">
                <Check className="h-5 w-5 text-fx-sucesso" />
                Demanda criada e atribuída
              </CardTitle>
              <CardDescription>
                Demanda <strong>{criada.nome}</strong> atribuída a{' '}
                <strong>{criada.responsavel || 'responsável selecionado'}</strong>. O servidor foi
                notificado por e-mail e na caixa de notificações.
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-2">
              <Button type="button" onClick={() => navigate('/governanca')}>
                Ir para a fila de homologação
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setCriada(null)
                  setForm({
                    nome: '',
                    setor: user.setor ?? '',
                    objetivo: '',
                    descricao: '',
                    responsavel: responsaveis[0]?.id ?? '',
                    prioridade: 'media',
                    prazo: prazoPadrao(),
                  })
                }}
              >
                Criar outra demanda
              </Button>
            </CardContent>
          </Card>
        ) : (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-xl">
                <UserCheck className="h-5 w-5 text-fx-azul" />
                Dados da demanda
              </CardTitle>
              <CardDescription>O responsável executa o mapeamento e envia para sua homologação.</CardDescription>
            </CardHeader>
            <CardContent>
              <form className="space-y-5" onSubmit={enviar} noValidate>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-2 sm:col-span-2">
                    <Label htmlFor="demanda-nome">Nome do processo</Label>
                    <Input
                      id="demanda-nome"
                      value={form.nome}
                      onChange={(event) => atualizar('nome', event.target.value)}
                      placeholder="Ex.: Concessão de alvará de construção"
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="demanda-setor">Setor / Unidade</Label>
                    <Input
                      id="demanda-setor"
                      list="setores-demanda"
                      value={form.setor}
                      onChange={(event) => atualizar('setor', event.target.value)}
                      required
                    />
                    <datalist id="setores-demanda">
                      {SETORES_INSTITUCIONAIS.map((setor) => (
                        <option key={setor} value={setor} />
                      ))}
                    </datalist>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="demanda-responsavel">Responsável pelo mapeamento</Label>
                    <select
                      id="demanda-responsavel"
                      value={form.responsavel}
                      onChange={(event) => atualizar('responsavel', event.target.value)}
                      className="h-10 w-full rounded-sm border border-fx-linha bg-white px-3 text-sm text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul"
                      required
                    >
                      <option value="">Selecione um servidor...</option>
                      {responsaveis.map((responsavel) => (
                        <option key={responsavel.id} value={responsavel.id}>
                          {responsavel.nome} · {responsavel.setor}
                        </option>
                      ))}
                    </select>
                    {responsaveis.length === 0 && (
                      <p className="text-xs text-fx-cinza">
                        Nenhum usuário operacional disponível no seu escopo.
                      </p>
                    )}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="demanda-prioridade">Prioridade</Label>
                    <select
                      id="demanda-prioridade"
                      value={form.prioridade}
                      onChange={(event) =>
                        atualizar('prioridade', event.target.value as PrioridadeDemanda)
                      }
                      className="h-10 w-full rounded-sm border border-fx-linha bg-white px-3 text-sm text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul"
                    >
                      {PRIORIDADES.map((prioridade) => (
                        <option key={prioridade.valor} value={prioridade.valor}>
                          {prioridade.rotulo}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="demanda-prazo">Prazo de entrega</Label>
                    <Input
                      id="demanda-prazo"
                      type="date"
                      value={form.prazo}
                      onChange={(event) => atualizar('prazo', event.target.value)}
                      required
                    />
                  </div>

                  <div className="space-y-2 sm:col-span-2">
                    <Label htmlFor="demanda-objetivo">Objetivo</Label>
                    <textarea
                      id="demanda-objetivo"
                      value={form.objetivo}
                      onChange={(event) => atualizar('objetivo', event.target.value)}
                      rows={3}
                      className="w-full rounded-sm border border-fx-linha bg-white px-3 py-2 text-sm text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul"
                      placeholder="Descreva o resultado esperado do mapeamento."
                      required
                    />
                  </div>

                  <div className="space-y-2 sm:col-span-2">
                    <Label htmlFor="demanda-descricao">Observações (opcional)</Label>
                    <textarea
                      id="demanda-descricao"
                      value={form.descricao}
                      onChange={(event) => atualizar('descricao', event.target.value)}
                      rows={2}
                      className="w-full rounded-sm border border-fx-linha bg-white px-3 py-2 text-sm text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul"
                    />
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 border-t border-fx-linha pt-4">
                  <Button type="submit" disabled={enviando}>
                    <Send className="h-4 w-4" />
                    {enviando ? 'Criando demanda...' : 'Criar demanda e notificar responsável'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => navigate('/governanca')}>
                    Cancelar
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  )
}
