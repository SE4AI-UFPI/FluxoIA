import assert from 'node:assert/strict'
import test from 'node:test'
import {
  calcularIndicadoresGovernanca,
  montarFilaValidacao,
} from '../src/features/coordinator/metrics/coordinatorMetrics'
import type { ProcessoSupervisao } from '../src/features/supervisor/types/supervisor.types'

function processo(parcial: Partial<ProcessoSupervisao> & Pick<ProcessoSupervisao, 'id' | 'status'>): ProcessoSupervisao {
  return {
    codigo: parcial.id.toUpperCase(),
    nome: `Processo ${parcial.id}`,
    setor: 'SDU: Protocolo',
    secretaria: 'SDU',
    objetivo: 'Objetivo',
    etapa_atual: 4,
    versao_atual: '1.0',
    submetido_em: null,
    aprovado_em: null,
    atualizado_em: '2026-12-01T10:00:00Z',
    criado_em: '2026-12-01T09:00:00Z',
    criado_por_nome: 'QA Operacional',
    responsavel_nome: 'QA Operacional',
    aprovado_por_nome: 'QA Supervisora',
    publicado_por_nome: '',
    publicado_em: null,
    bpmn_xml_atual: null,
    revisoes_governanca: [],
    versoes_bpmn: [],
    ...parcial,
  } as ProcessoSupervisao
}

test('indicadores separam fila, validações do coordenador, ajustes e publicados', () => {
  const processos = [
    processo({ id: 'a', status: 'aprovado' }),
    processo({ id: 'b', status: 'aprovado' }),
    processo({ id: 'c', status: 'publicado', publicado_por_nome: 'QA Coordenador' }),
    processo({ id: 'd', status: 'publicado', publicado_por_nome: 'Outro Coordenador' }),
    processo({ id: 'e', status: 'ajustes_solicitados' }),
    processo({ id: 'f', status: 'aguardando_validacao' }),
  ]

  const indicadores = calcularIndicadoresGovernanca(processos, 'QA Coordenador')

  assert.equal(indicadores.aguardandoValidacao, 2)
  assert.equal(indicadores.validados, 1)
  assert.equal(indicadores.publicados, 2)
  assert.equal(indicadores.ajustesSolicitados, 1)
})

test('fila de validação contém apenas homologados, do mais antigo ao mais recente', () => {
  const processos = [
    processo({ id: 'novo', status: 'aprovado', aprovado_em: '2026-12-05T12:00:00Z' }),
    processo({ id: 'antigo', status: 'aprovado', aprovado_em: '2026-12-01T12:00:00Z' }),
    processo({ id: 'publicado', status: 'publicado', aprovado_em: '2026-11-20T12:00:00Z' }),
    processo({ id: 'rascunho', status: 'rascunho' }),
  ]

  const fila = montarFilaValidacao(processos)

  assert.deepEqual(
    fila.map((item) => item.id),
    ['antigo', 'novo'],
  )
})

test('painel do coordenador fica vazio quando não há processos no escopo', () => {
  const indicadores = calcularIndicadoresGovernanca([], 'QA Coordenador')

  assert.deepEqual(indicadores, {
    aguardandoValidacao: 0,
    validados: 0,
    ajustesSolicitados: 0,
    publicados: 0,
  })
  assert.deepEqual(montarFilaValidacao([]), [])
})
