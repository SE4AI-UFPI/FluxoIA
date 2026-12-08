import * as React from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { AlertCircle, BadgeCheck, KeyRound, ShieldCheck } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useAuth } from '@/contexts/AuthContext'
import { adminService } from '@/services/adminService'
import { PAPEL_LABEL } from '@/types/auth'
import type { ConvitePublico } from '@/types/admin'

interface FormularioAtivacao {
  password: string
  confirmacao: string
  cpf: string
  matricula: string
  telefone: string
  cargo: string
  setor: string
}

const INITIAL: FormularioAtivacao = {
  password: '',
  confirmacao: '',
  cpf: '',
  matricula: '',
  telefone: '',
  cargo: '',
  setor: '',
}

export function ActivateAccountPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const { login } = useAuth()
  const token = searchParams.get('token') ?? ''

  const [convite, setConvite] = React.useState<ConvitePublico | null>(null)
  const [carregando, setCarregando] = React.useState(true)
  const [erroToken, setErroToken] = React.useState<string | null>(null)
  const [erro, setErro] = React.useState<string | null>(null)
  const [enviando, setEnviando] = React.useState(false)
  const [form, setForm] = React.useState<FormularioAtivacao>(INITIAL)

  React.useEffect(() => {
    if (!token) {
      setErroToken('Link inválido: token ausente.')
      setCarregando(false)
      return
    }

    let ativo = true
    adminService
      .consultarConvitePublico(token)
      .then((dados) => {
        if (!ativo) return
        setConvite(dados)
        setForm((prev) => ({
          ...prev,
          cargo: dados.cargo ?? '',
          setor: dados.setor ?? '',
        }))
      })
      .catch((err: unknown) => {
        if (!ativo) return
        setErroToken(
          err instanceof Error ? err.message : 'Não foi possível validar este convite.',
        )
      })
      .finally(() => {
        if (ativo) setCarregando(false)
      })

    return () => {
      ativo = false
    }
  }, [token])

  function atualizar(campo: keyof FormularioAtivacao, valor: string) {
    setForm((prev) => ({ ...prev, [campo]: valor }))
  }

  async function concluir(event: React.FormEvent) {
    event.preventDefault()
    setErro(null)

    if (form.password.length < 8) {
      setErro('A senha deve ter no mínimo 8 caracteres.')
      return
    }
    if (form.password !== form.confirmacao) {
      setErro('A confirmação de senha não confere.')
      return
    }

    setEnviando(true)
    try {
      await adminService.aceitarConvite({
        token,
        password: form.password,
        cpf: form.cpf || undefined,
        matricula: form.matricula || undefined,
        telefone: form.telefone || undefined,
        cargo: form.cargo || undefined,
        setor: form.setor || undefined,
      })

      if (convite) {
        await login({ email: convite.email, password: form.password })
        navigate('/', { replace: true })
      }
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Não foi possível concluir o cadastro.')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-fx-fundo text-fx-grafite">
      <header className="border-b border-fx-linha bg-fx-papel">
        <div className="mx-auto flex min-h-16 max-w-4xl items-center justify-between gap-4 px-4 sm:px-6">
          <img src="/logo/fluxoia-horizontal-cor.svg" alt="FluxoIA" className="h-8 w-auto select-none" />
          <Badge variant="secondary">Ativação de acesso</Badge>
        </div>
      </header>

      <main className="mx-auto w-full max-w-2xl flex-1 px-4 py-10 sm:px-6">
        {carregando ? (
          <p className="text-sm font-semibold text-fx-marinho">Validando convite...</p>
        ) : erroToken ? (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-xl">
                <AlertCircle className="h-5 w-5 text-fx-alerta" />
                Convite indisponível
              </CardTitle>
              <CardDescription>{erroToken}</CardDescription>
            </CardHeader>
            <CardContent>
              <Button type="button" variant="outline" onClick={() => navigate('/login')}>
                Ir para o login
              </Button>
            </CardContent>
          </Card>
        ) : convite ? (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-2xl">
                <ShieldCheck className="h-6 w-6 text-fx-azul" />
                {convite.tipo === 'ativacao' ? 'Ative sua conta' : 'Conclua seu cadastro'}
              </CardTitle>
              <CardDescription>
                <strong>{convite.nome}</strong> · {convite.email} · {PAPEL_LABEL[convite.papel]}
                {convite.setor ? ` · ${convite.setor}` : ''}
              </CardDescription>
            </CardHeader>

            <CardContent>
              {erro && (
                <div
                  role="alert"
                  className="mb-4 flex items-start gap-2 rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-3.5 py-3 text-sm text-fx-alerta"
                >
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{erro}</span>
                </div>
              )}

              <form className="space-y-5" onSubmit={concluir} noValidate>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor="ativacao-senha">Senha de acesso</Label>
                    <Input
                      id="ativacao-senha"
                      type="password"
                      value={form.password}
                      onChange={(event) => atualizar('password', event.target.value)}
                      autoComplete="new-password"
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="ativacao-confirmacao">Confirmar senha</Label>
                    <Input
                      id="ativacao-confirmacao"
                      type="password"
                      value={form.confirmacao}
                      onChange={(event) => atualizar('confirmacao', event.target.value)}
                      autoComplete="new-password"
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="ativacao-cpf">CPF</Label>
                    <Input
                      id="ativacao-cpf"
                      value={form.cpf}
                      onChange={(event) => atualizar('cpf', event.target.value)}
                      placeholder="000.000.000-00"
                      inputMode="numeric"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="ativacao-matricula">Matrícula</Label>
                    <Input
                      id="ativacao-matricula"
                      value={form.matricula}
                      onChange={(event) => atualizar('matricula', event.target.value)}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="ativacao-telefone">Telefone</Label>
                    <Input
                      id="ativacao-telefone"
                      value={form.telefone}
                      onChange={(event) => atualizar('telefone', event.target.value)}
                      placeholder="(86) 99999-9999"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="ativacao-cargo">Cargo</Label>
                    <Input
                      id="ativacao-cargo"
                      value={form.cargo}
                      onChange={(event) => atualizar('cargo', event.target.value)}
                    />
                  </div>
                  <div className="space-y-2 sm:col-span-2">
                    <Label htmlFor="ativacao-setor">Unidade / Setor</Label>
                    <Input
                      id="ativacao-setor"
                      value={form.setor}
                      onChange={(event) => atualizar('setor', event.target.value)}
                    />
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-3 border-t border-fx-linha pt-4">
                  <Button type="submit" disabled={enviando}>
                    <KeyRound className="h-4 w-4" />
                    {enviando ? 'Concluindo...' : 'Concluir cadastro'}
                  </Button>
                  <p className="flex items-center gap-1.5 text-xs text-fx-cinza">
                    <BadgeCheck className="h-3.5 w-3.5" />
                    Link pessoal e intransferível.
                  </p>
                </div>
              </form>

              <p className="mt-4 text-xs text-fx-cinza">
                Já possui acesso? <Link to="/login" className="font-semibold text-fx-azul underline-offset-4 hover:underline">Entrar</Link>
              </p>
            </CardContent>
          </Card>
        ) : null}
      </main>
    </div>
  )
}
