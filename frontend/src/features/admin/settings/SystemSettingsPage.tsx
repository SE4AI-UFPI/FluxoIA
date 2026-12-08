import * as React from 'react'
import { AlertCircle, Check, Save, Settings2 } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { adminService } from '@/services/adminService'
import type { AtualizarConfiguracaoPayload, ConfiguracaoSistema } from '@/types/admin'
import { AdminPageShell } from '@/features/admin/shared/AdminPageShell'

type BooleanoKey =
  | 'exigir_email_institucional'
  | 'permitir_autocadastro'
  | 'notificacoes_email'

const FLAGS: Array<{ campo: BooleanoKey; titulo: string; descricao: string }> = [
  {
    campo: 'exigir_email_institucional',
    titulo: 'Exigir e-mail institucional',
    descricao: 'Bloqueia convites e cadastros com domínios externos ao órgão.',
  },
  {
    campo: 'notificacoes_email',
    titulo: 'Enviar notificações por e-mail',
    descricao: 'Dispara convites e links de ativação automaticamente.',
  },
  {
    campo: 'permitir_autocadastro',
    titulo: 'Permitir autocadastro',
    descricao: 'Habilita a tela pública de criação de conta sem convite.',
  },
]

export function SystemSettingsPage() {
  const [config, setConfig] = React.useState<ConfiguracaoSistema | null>(null)
  const [carregando, setCarregando] = React.useState(true)
  const [salvando, setSalvando] = React.useState(false)
  const [erro, setErro] = React.useState<string | null>(null)
  const [sucesso, setSucesso] = React.useState<string | null>(null)

  React.useEffect(() => {
    let ativo = true
    adminService
      .configuracoes()
      .then((dados) => {
        if (ativo) setConfig(dados)
      })
      .catch((err: unknown) => {
        if (ativo) setErro(err instanceof Error ? err.message : 'Não foi possível carregar as configurações.')
      })
      .finally(() => {
        if (ativo) setCarregando(false)
      })
    return () => {
      ativo = false
    }
  }, [])

  function atualizar<K extends keyof ConfiguracaoSistema>(campo: K, valor: ConfiguracaoSistema[K]) {
    setConfig((prev) => (prev ? { ...prev, [campo]: valor } : prev))
  }

  async function salvar(event: React.FormEvent) {
    event.preventDefault()
    if (!config) return

    setErro(null)
    setSucesso(null)
    setSalvando(true)

    const payload: AtualizarConfiguracaoPayload = {
      nome_instituicao: config.nome_instituicao,
      sigla_orgao: config.sigla_orgao,
      email_remetente: config.email_remetente,
      dominio_institucional: config.dominio_institucional,
      exigir_email_institucional: config.exigir_email_institucional,
      permitir_autocadastro: config.permitir_autocadastro,
      notificacoes_email: config.notificacoes_email,
      dias_expiracao_convite: Number(config.dias_expiracao_convite),
    }

    try {
      const atualizado = await adminService.atualizarConfiguracoes(payload)
      setConfig(atualizado)
      setSucesso('Configurações atualizadas com sucesso.')
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Não foi possível salvar as configurações.')
    } finally {
      setSalvando(false)
    }
  }

  return (
    <AdminPageShell
      etiqueta="Administração complementar"
      titulo="Configurações do Sistema"
      subtitulo="Parâmetros institucionais de acesso, convites e notificações do FluxoIA."
    >
      {erro && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-sm border border-fx-alerta/40 bg-fx-alerta/10 px-3.5 py-3 text-sm text-fx-alerta"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{erro}</span>
        </div>
      )}
      {sucesso && (
        <div
          role="status"
          className="flex items-start gap-2 rounded-sm border border-fx-sucesso/40 bg-fx-sucesso/10 px-3.5 py-3 text-sm text-fx-sucesso"
        >
          <Check className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{sucesso}</span>
        </div>
      )}

      {carregando || !config ? (
        <p className="text-sm text-fx-cinza">Carregando configurações...</p>
      ) : (
        <form onSubmit={salvar} className="space-y-5">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-xl">
                <Settings2 className="h-5 w-5 text-fx-azul" />
                Identificação institucional
              </CardTitle>
              <CardDescription>Dados usados nos documentos e e-mails oficiais.</CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2 sm:col-span-2">
                <Label htmlFor="cfg-nome">Nome da instituição</Label>
                <Input
                  id="cfg-nome"
                  value={config.nome_instituicao}
                  onChange={(event) => atualizar('nome_instituicao', event.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="cfg-sigla">Sigla do órgão</Label>
                <Input
                  id="cfg-sigla"
                  value={config.sigla_orgao}
                  onChange={(event) => atualizar('sigla_orgao', event.target.value)}
                  placeholder="Ex.: SECTI"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="cfg-remetente">E-mail remetente</Label>
                <Input
                  id="cfg-remetente"
                  type="email"
                  value={config.email_remetente}
                  onChange={(event) => atualizar('email_remetente', event.target.value)}
                />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-xl">Políticas de acesso e convite</CardTitle>
              <CardDescription>Definem como novos servidores ingressam na plataforma.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="cfg-dominio">Domínio institucional</Label>
                  <Input
                    id="cfg-dominio"
                    value={config.dominio_institucional}
                    onChange={(event) => atualizar('dominio_institucional', event.target.value)}
                    placeholder="pi.gov.br"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="cfg-expiracao">Validade do convite (dias)</Label>
                  <Input
                    id="cfg-expiracao"
                    type="number"
                    min={1}
                    max={90}
                    value={config.dias_expiracao_convite}
                    onChange={(event) =>
                      atualizar('dias_expiracao_convite', Number(event.target.value))
                    }
                  />
                </div>
              </div>

              <div className="space-y-2">
                {FLAGS.map((flag) => (
                  <label
                    key={flag.campo}
                    htmlFor={`cfg-${flag.campo}`}
                    className="flex cursor-pointer items-start justify-between gap-4 rounded-sm border border-fx-linha bg-white p-3.5"
                  >
                    <span className="min-w-0">
                      <span className="block text-sm font-semibold text-fx-marinho">{flag.titulo}</span>
                      <span className="block text-xs text-fx-cinza">{flag.descricao}</span>
                    </span>
                    <input
                      id={`cfg-${flag.campo}`}
                      type="checkbox"
                      checked={Boolean(config[flag.campo])}
                      onChange={(event) => atualizar(flag.campo, event.target.checked)}
                      className="mt-1 h-4 w-4 shrink-0 accent-fx-azul"
                    />
                  </label>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-2 text-xs text-fx-cinza">
                <Badge variant="outline">Última atualização</Badge>
                <span>
                  {config.atualizado_em
                    ? new Date(config.atualizado_em).toLocaleString('pt-BR')
                    : '—'}
                </span>
              </div>
            </CardContent>
          </Card>

          <div className="flex flex-wrap gap-2">
            <Button type="submit" disabled={salvando}>
              <Save className="h-4 w-4" />
              {salvando ? 'Salvando...' : 'Salvar configurações'}
            </Button>
          </div>
        </form>
      )}
    </AdminPageShell>
  )
}
