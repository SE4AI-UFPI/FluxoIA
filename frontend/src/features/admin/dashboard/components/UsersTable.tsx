import { ArrowDown, ArrowUp, ArrowUpDown, Pencil, Trash2, UserPlus } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { CampoOrdenacaoUsuario } from '@/types/admin'
import { PAPEL_LABEL, type Usuario } from '@/types/auth'

interface UsersTableProps {
  usuarios: Usuario[]
  usuarioAtualId: string
  ordenacao: string
  carregando: boolean
  onOrdenar: (campo: CampoOrdenacaoUsuario) => void
  onEditar: (usuario: Usuario) => void
  onAlternarStatus: (usuario: Usuario) => void
  onRemover: (usuario: Usuario) => void
  onNovoUsuario: () => void
}

interface ColunaTabela {
  rotulo: string
  campo?: CampoOrdenacaoUsuario
  alinhamento?: 'right'
}

const COLUNAS: ColunaTabela[] = [
  { rotulo: 'Usuário', campo: 'nome' },
  { rotulo: 'Unidade' },
  { rotulo: 'Perfil', campo: 'perfil' },
  { rotulo: 'Status', campo: 'status' },
  { rotulo: 'Último acesso', campo: 'ultimo_acesso' },
  { rotulo: 'Cadastro', campo: 'cadastro' },
]

function formatarData(valor: string | null): string {
  if (!valor) return 'Nunca acessou'
  return new Date(valor).toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function UsersTable({
  usuarios,
  usuarioAtualId,
  ordenacao,
  carregando,
  onOrdenar,
  onEditar,
  onAlternarStatus,
  onRemover,
  onNovoUsuario,
}: UsersTableProps) {
  if (carregando) {
    return <p className="py-8 text-sm text-fx-cinza">Carregando usuários...</p>
  }

  if (usuarios.length === 0) {
    return (
      <div className="space-y-3 py-8 text-center">
        <p className="text-sm text-fx-cinza">
          Nenhum usuário encontrado para os filtros aplicados.
        </p>
        <Button type="button" variant="outline" size="sm" onClick={onNovoUsuario}>
          <UserPlus className="h-4 w-4" />
          Cadastrar novo usuário
        </Button>
      </div>
    )
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-fx-linha text-xs font-semibold uppercase tracking-wider text-fx-cinza">
            {COLUNAS.map((coluna) => (
              <th
                key={coluna.rotulo}
                scope="col"
                className={`px-4 py-2.5 first:pl-0 ${coluna.alinhamento === 'right' ? 'text-right' : ''}`}
              >
                {coluna.campo ? (
                  <CabecalhoOrdenavel
                    coluna={{ campo: coluna.campo, rotulo: coluna.rotulo }}
                    ordenacao={ordenacao}
                    onOrdenar={onOrdenar}
                  />
                ) : (
                  coluna.rotulo
                )}
              </th>
            ))}
            <th scope="col" className="py-2.5 pl-4 text-right">Ações</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-fx-linha/70">
          {usuarios.map((usuario) => {
            const ehProprioUsuario = usuario.id === usuarioAtualId
            return (
              <tr key={usuario.id} className="hover:bg-fx-nevoa/20">
                <td className="py-3 pr-4">
                  <p className="font-semibold text-fx-marinho">{usuario.nome}</p>
                  <p className="text-xs text-fx-cinza">{usuario.email}</p>
                  {usuario.matricula && (
                    <p className="text-[11px] text-fx-cinza">Matrícula: {usuario.matricula}</p>
                  )}
                </td>
                <td className="px-4 py-3 text-xs text-fx-grafite">
                  <p className="font-medium">
                    {usuario.setor || usuario.secretaria || 'Acesso institucional completo'}
                  </p>
                  {usuario.secretaria && usuario.setor && (
                    <p className="text-[11px] text-fx-cinza">Órgão: {usuario.secretaria}</p>
                  )}
                </td>
                <td className="px-4 py-3">
                  <Badge variant="secondary">{PAPEL_LABEL[usuario.papel]}</Badge>
                </td>
                <td className="px-4 py-3">
                  <Badge variant={usuario.is_active ? 'success' : 'outline'}>
                    {usuario.is_active ? 'Ativo' : 'Inativo'}
                  </Badge>
                </td>
                <td className="px-4 py-3 text-xs text-fx-grafite">
                  {formatarData(usuario.ultimo_acesso)}
                </td>
                <td className="px-4 py-3 text-xs text-fx-grafite">
                  {formatarData(usuario.criado_em)}
                </td>
                <td className="py-3 pl-4 text-right">
                  <div className="inline-flex items-center gap-1.5">
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 text-fx-marinho hover:text-fx-azul"
                      aria-label={`Editar ${usuario.nome}`}
                      title="Editar usuário"
                      onClick={() => onEditar(usuario)}
                    >
                      <Pencil className="h-4 w-4" />
                    </Button>
                    {ehProprioUsuario ? (
                      <span className="px-2 text-xs text-fx-cinza">Sessão atual</span>
                    ) : (
                      <>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => onAlternarStatus(usuario)}
                        >
                          {usuario.is_active ? 'Desativar' : 'Ativar'}
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8 text-fx-alerta hover:text-fx-alerta"
                          aria-label={`Remover ${usuario.nome}`}
                          title="Remover usuário"
                          onClick={() => onRemover(usuario)}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </>
                    )}
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function CabecalhoOrdenavel({
  coluna,
  ordenacao,
  onOrdenar,
}: {
  coluna: { campo: CampoOrdenacaoUsuario; rotulo: string }
  ordenacao: string
  onOrdenar: (campo: CampoOrdenacaoUsuario) => void
}) {
  const ascendente = ordenacao === coluna.campo
  const descendente = ordenacao === `-${coluna.campo}`
  const Icone = ascendente ? ArrowUp : descendente ? ArrowDown : ArrowUpDown

  return (
    <th scope="col" className="px-4 py-2.5 first:pl-0">
      <button
        type="button"
        onClick={() => onOrdenar(coluna.campo)}
        aria-label={`Ordenar por ${coluna.rotulo}`}
        className={`inline-flex items-center gap-1 uppercase tracking-wider transition-colors hover:text-fx-marinho ${
          ascendente || descendente ? 'text-fx-marinho' : ''
        }`}
      >
        {coluna.rotulo}
        <Icone className="h-3 w-3" aria-hidden="true" />
      </button>
    </th>
  )
}
