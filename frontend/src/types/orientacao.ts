/** Contratos da API pública de Orientações (espelham `core/services/orientacoes`). */

export type StatusConsultaOrientacao =
  | 'respondida'
  | 'esclarecimento'
  | 'nao_encontrada'
  | 'erro'

export interface PassoOrientacao {
  ordem: number
  elemento_id: string
  nome: string
  raia: string
  tipo?: string
  origem_entrevista?: string
}

export interface FonteOrientacao {
  processo_id: string
  processo: string
  codigo: string
  setor: string
  versao: string
  validada_em: string
  em_revisao: boolean
}

export interface OpcaoDesambiguacao {
  processo_id: string | null
  nome: string
  setor: string
  secretaria: string
  escopo: string
  score: number
  acao: 'processo' | 'nenhum'
}

export interface EvidenciasOrientacao {
  passos?: PassoOrientacao[]
  etapa_atual?: string
  documentos?: string[]
  prazo?: string
  condicoes?: string[]
}

export interface RespostaOrientacao {
  consulta_id: string
  status: StatusConsultaOrientacao
  confianca: number
  resposta: string
  fontes: FonteOrientacao[]
  evidencias: EvidenciasOrientacao
  opcoes: OpcaoDesambiguacao[]
  em_revisao: boolean
  processo: {
    processo_id: string
    nome: string
    codigo: string
    setor: string
    versao: string
  } | null
  aviso: string
  mensagens_restantes: number
  consultado_em: string
}

export interface StatusOrientacoes {
  habilitado: boolean
  retencao_dias: number
  max_mensagens: number
}

export interface MensagemChat {
  id: string
  papel: 'usuario' | 'assistente'
  texto: string
  opcoes?: OpcaoDesambiguacao[]
  evidencias?: EvidenciasOrientacao
  fontes?: FonteOrientacao[]
  emRevisao?: boolean
}
