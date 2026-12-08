import * as React from 'react'
import { usersService } from '@/services/usersService'
import type {
  CampoOrdenacaoUsuario,
  FiltrosUsuarios,
  PaginaUsuarios,
} from '@/types/admin'
import type { Usuario } from '@/types/auth'

export const TAMANHOS_PAGINA = [10, 20, 50] as const
export type TamanhoPagina = (typeof TAMANHOS_PAGINA)[number]

const FILTROS_INICIAIS: FiltrosUsuarios = {
  busca: '',
  unidade: 'todas',
  papel: 'todos',
  status: 'todos',
}

const ORDENACAO_INICIAL = 'nome'
const DEBOUNCE_BUSCA_MS = 350

interface ResultadoConsulta {
  usuarios: Usuario[]
  totalFiltrado: number
  totalPaginas: number
  totalAtivosFiltrados: number
  totalInativosFiltrados: number
  pagina: number
  tamanhoPagina: TamanhoPagina
  carregando: boolean
  erro: string | null
}

export interface UseUsersQueryResult extends ResultadoConsulta {
  filtros: FiltrosUsuarios
  ordenacao: string
  atualizarFiltro: <Campo extends keyof FiltrosUsuarios>(
    campo: Campo,
    valor: FiltrosUsuarios[Campo],
  ) => void
  limparFiltros: () => void
  irParaPagina: (pagina: number) => void
  alterarTamanhoPagina: (tamanho: TamanhoPagina) => void
  alternarOrdenacao: (campo: CampoOrdenacaoUsuario) => void
  recarregar: () => void
}

function montarResultado(resposta: PaginaUsuarios): ResultadoConsulta {
  return {
    usuarios: resposta.results,
    totalFiltrado: resposta.count,
    totalPaginas: Math.max(resposta.total_paginas, 1),
    totalAtivosFiltrados: resposta.totais_filtrados.ativos,
    totalInativosFiltrados: resposta.totais_filtrados.inativos,
    pagina: resposta.pagina,
    tamanhoPagina: resposta.tamanho_pagina as TamanhoPagina,
    carregando: false,
    erro: null,
  }
}

/** Encapsula filtros, ordenação e paginação da listagem de usuários. */
export function useUsersQuery(): UseUsersQueryResult {
  const [filtros, setFiltros] = React.useState<FiltrosUsuarios>(FILTROS_INICIAIS)
  const [buscaAplicada, setBuscaAplicada] = React.useState('')
  const [pagina, setPagina] = React.useState(1)
  const [tamanhoPagina, setTamanhoPagina] = React.useState<TamanhoPagina>(10)
  const [ordenacao, setOrdenacao] = React.useState(ORDENACAO_INICIAL)
  const [versao, setVersao] = React.useState(0)

  const [resultado, setResultado] = React.useState<ResultadoConsulta>({
    usuarios: [],
    totalFiltrado: 0,
    totalPaginas: 1,
    totalAtivosFiltrados: 0,
    totalInativosFiltrados: 0,
    pagina: 1,
    tamanhoPagina: 10,
    carregando: true,
    erro: null,
  })

  const { busca } = filtros
  const { unidade, papel, status } = filtros

  // Evita disparar uma requisição a cada tecla digitada na busca rápida.
  React.useEffect(() => {
    const temporizador = window.setTimeout(() => {
      setBuscaAplicada(busca)
      setPagina(1)
    }, DEBOUNCE_BUSCA_MS)

    return () => window.clearTimeout(temporizador)
  }, [busca])

  React.useEffect(() => {
    let ativo = true
    setResultado((atual) => ({ ...atual, carregando: true }))

    usersService
      .search({
        busca: buscaAplicada,
        unidade,
        papel,
        status,
        pagina,
        tamanhoPagina,
        ordenacao,
      })
      .then((resposta) => {
        if (ativo) setResultado(montarResultado(resposta))
      })
      .catch((erro: unknown) => {
        if (!ativo) return

        // A página pode deixar de existir após uma exclusão ou novo filtro:
        // volta para a primeira página antes de exibir erro.
        if (pagina > 1) {
          setPagina(1)
          return
        }

        setResultado((atual) => ({
          ...atual,
          usuarios: [],
          totalFiltrado: 0,
          totalPaginas: 1,
          carregando: false,
          erro:
            erro instanceof Error
              ? erro.message
              : 'Não foi possível carregar a lista de usuários.',
        }))
      })

    return () => {
      ativo = false
    }
  }, [buscaAplicada, unidade, papel, status, pagina, tamanhoPagina, ordenacao, versao])

  const atualizarFiltro = React.useCallback(
    <Campo extends keyof FiltrosUsuarios>(campo: Campo, valor: FiltrosUsuarios[Campo]) => {
      setFiltros((atual) => ({ ...atual, [campo]: valor }))
      if (campo !== 'busca') setPagina(1)
    },
    [],
  )

  const limparFiltros = React.useCallback(() => {
    setFiltros(FILTROS_INICIAIS)
    setBuscaAplicada('')
    setPagina(1)
  }, [])

  const irParaPagina = React.useCallback((novaPagina: number) => {
    setPagina(novaPagina)
  }, [])

  const alterarTamanhoPagina = React.useCallback((tamanho: TamanhoPagina) => {
    setTamanhoPagina(tamanho)
    setPagina(1)
  }, [])

  const alternarOrdenacao = React.useCallback((campo: CampoOrdenacaoUsuario) => {
    setOrdenacao((atual) => (atual === campo ? `-${campo}` : campo))
    setPagina(1)
  }, [])

  const recarregar = React.useCallback(() => {
    setVersao((atual) => atual + 1)
  }, [])

  return {
    ...resultado,
    filtros,
    ordenacao,
    atualizarFiltro,
    limparFiltros,
    irParaPagina,
    alterarTamanhoPagina,
    alternarOrdenacao,
    recarregar,
  }
}
