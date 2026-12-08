import * as React from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertCircle, ArrowLeft, ClipboardCopy, Clock, Link2, MailPlus, Send } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { SETORES_INSTITUCIONAIS } from '@/constants/institutionalSectors'
import { useAuth } from '@/contexts/AuthContext'
import { adminService } from '@/services/adminService'
import { PAPEL_LABEL, type PapelUsuario } from '@/types/auth'
import type { ConviteUsuario } from '@/types/admin'

interface FormularioConvite {
  nome: string
  email: string
  unidade: string
  papel: PapelUsuario
}

const INITIAL: FormularioConvite = {
  nome: '',
  email: '',
  unidade: '',
  papel: 'operacional',
}

const PERFIS: PapelUsuario[] = ['operacional', 'coordenador', 'supervisor', 'admin']

export function InviteUserPage() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [form, setForm] = React.useState<FormularioConvite>(INITIAL)
  const [enviando, setEnviando] = React.useState(false)
  const [erro, setErro] = React.useState<string | null>(null)
  const [convite, setConvite] = React.useState<ConviteUsuario | null>(null)
  const [copiado, setCopiado] = React.useState(false)

  if (!user || user.papel !== 'admin') return null

  function atualizar<K extends keyof FormularioConvite>(campo: K, valor: FormularioConvite[K]) {
    setForm((prev) => ({ ...prev, [campo]: valor }))
  }

  async function enviar(event: React.FormEvent) {
    event.preventDefault()
    setErro(null)

    if (!form.nome.trim()) return setErro('Informe o nome do servidor.')
    if (!form.email.trim()) return setErro('Informe o e-mail institucional.')
    if (!form.unidade.trim()) return setErro('Selecione a unidade do servidor.')

    setEnviando(true)
    try {
      const criado = await adminService.criarConvite({
        nome: form.nome.trim(),
        email: form.email.trim(),
        setor: form.unidade.trim(),
        secretaria: '',
        papel: form.papel,
      })
      setConvite(criado)
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Não foi possível gerar o convite.')
    } finally {
      setEnviando(false)
    }
  }

  async function copiar() {
    if (!convite) return
    try {
      await navigator.clipboard.writeText(convite.link_ativacao)
      setCopiado(true)
      window.setTimeout(() => setCopiado(false), 2500)
    } catch {
      setErro('Não foi possível copiar o link automaticamente.')
    }
  }

  return (
    <div className="min-h-screen bg-fx-fundo text-fx-grafite">
      <header className="border-b border-fx-linha bg-fx-papel">
        <div className="mx-auto flex min-h-16 max-w-4xl items-center justify-between gap-4 px-4 sm:px-6">
          <img src="/logo/fluxoia-horizontal-cor.svg" alt="FluxoIA" className="h-8 w-auto select-none" />
          <Badge variant="secondary">Administrador</Badge>
        </div>
      </header>

      <main className="mx-auto w-full max-w-4xl space-y-6 px-4 py-7 sm:px-6 sm:py-9">
        <Button type="button" variant="ghost" size="sm" onClick={() => navigate('/usuarios')}>
          <ArrowLeft className="h-4 w-4" />
          Voltar ao painel
        </Button>

        <div className="space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-fx-cinza">
            Fluxo B · Convite / Pré-cadastro
          </p>
          <h1 className="font-serif text-3xl font-semibold leading-tight text-fx-marinho">
            Convidar Usuário
          </h1>
          <p className="max-w-2xl text-sm leading-relaxed text-fx-cinza">
            Gere um convite com token seguro para o servidor concluir o próprio cadastro. O link é
            enviado por e-mail e possui data de expiração.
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

        {convite ? (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-xl">
                <Send className="h-5 w-5 text-fx-sucesso" />
                Convite gerado com sucesso
              </CardTitle>
              <CardDescription>
                O e-mail automático foi disparado para <strong>{convite.email}</strong>. Se o envio
                falhar, compartilhe o link abaixo manualmente.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="rounded-sm border border-fx-linha bg-fx-nevoa/30 p-3">
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-fx-cinza">Perfil</p>
                  <p className="mt-1 text-sm font-semibold text-fx-marinho">
                    {PAPEL_LABEL[convite.papel]}
                  </p>
                </div>
                <div className="rounded-sm border border-fx-linha bg-fx-nevoa/30 p-3">
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-fx-cinza">Expira em</p>
                  <p className="mt-1 flex items-center gap-1.5 text-sm font-semibold text-fx-marinho">
                    <Clock className="h-3.5 w-3.5" />
                    {new Date(convite.expira_em).toLocaleString('pt-BR')}
                  </p>
                </div>
                <div className="rounded-sm border border-fx-linha bg-fx-nevoa/30 p-3">
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-fx-cinza">Status</p>
                  <p className="mt-1 text-sm font-semibold text-fx-marinho">
                    {convite.status_efetivo === 'pendente' ? 'Pendente' : convite.status_efetivo}
                  </p>
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="link-convite" className="flex items-center gap-1.5">
                  <Link2 className="h-4 w-4" />
                  Link de ativação
                </Label>
                <div className="flex flex-col gap-2 sm:flex-row">
                  <Input id="link-convite" value={convite.link_ativacao} readOnly className="font-mono text-xs" />
                  <Button type="button" variant="outline" onClick={() => void copiar()}>
                    <ClipboardCopy className="h-4 w-4" />
                    {copiado ? 'Copiado!' : 'Copiar link'}
                  </Button>
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                <Button type="button" onClick={() => navigate('/usuarios')}>
                  Ir para o painel
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setConvite(null)
                    setForm(INITIAL)
                  }}
                >
                  Convidar outro servidor
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-xl">
                <MailPlus className="h-5 w-5 text-fx-azul" />
                Dados do convite
              </CardTitle>
              <CardDescription>
                Informe os dados básicos. O servidor completará CPF, matrícula, cargo e senha ao aceitar.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form className="space-y-5" onSubmit={enviar} noValidate>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-2 sm:col-span-2">
                    <Label htmlFor="convite-nome">Nome completo</Label>
                    <Input
                      id="convite-nome"
                      value={form.nome}
                      onChange={(event) => atualizar('nome', event.target.value)}
                      placeholder="Nome do servidor"
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="convite-email">E-mail institucional</Label>
                    <Input
                      id="convite-email"
                      type="email"
                      value={form.email}
                      onChange={(event) => atualizar('email', event.target.value)}
                      placeholder="nome@pi.gov.br"
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="convite-unidade">Unidade / Setor</Label>
                    <Input
                      id="convite-unidade"
                      list="unidades-institucionais"
                      value={form.unidade}
                      onChange={(event) => atualizar('unidade', event.target.value)}
                      placeholder="Ex.: SDU: Protocolo"
                      required
                    />
                    <datalist id="unidades-institucionais">
                      {SETORES_INSTITUCIONAIS.map((setor) => (
                        <option key={setor} value={setor} />
                      ))}
                    </datalist>
                  </div>

                  <div className="space-y-2 sm:col-span-2">
                    <Label htmlFor="convite-perfil">Perfil de acesso</Label>
                    <select
                      id="convite-perfil"
                      value={form.papel}
                      onChange={(event) => atualizar('papel', event.target.value as PapelUsuario)}
                      className="h-10 w-full rounded-sm border border-fx-linha bg-white px-3 text-sm text-fx-grafite focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fx-azul"
                    >
                      {PERFIS.map((papel) => (
                        <option key={papel} value={papel}>
                          {PAPEL_LABEL[papel]}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 border-t border-fx-linha pt-4">
                  <Button type="submit" disabled={enviando}>
                    <MailPlus className="h-4 w-4" />
                    {enviando ? 'Gerando convite...' : 'Gerar convite e enviar e-mail'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => navigate('/usuarios')}>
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
