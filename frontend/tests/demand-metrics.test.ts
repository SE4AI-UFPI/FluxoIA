import assert from 'node:assert/strict'
import test from 'node:test'
import {
  agruparAlertas,
  classificarPrazo,
  calcularIndicadoresDemandas,
  descreverPrazo,
  filtrarDemandasAtribuidas,
  filtrarProcessosCriados,
  ordenarDemandas,
} from '../src/features/demands/metrics/demandMetrics'
import type { ProcessoSupervisao } from '../src/features/supervisor/types/supervisor.types'

const HOJE = new Date(2026, 11, 10) // 10/12/2026

function processo(
  parcial: Partial<ProcessoSupervisao> & Pick<ProcessoSupervisao, 'id' | 'status'>,
): ProcessoSupervisao {
  return {
    codigo: parcial.id.toUpperCase(),
    nome: `Processo ${parcial.id}`,
    setor: 'SDU: Protocolo',
    secretaria: 'SDU',
    objetivo: 'Objetivo',
    prioridade: 'media',
    prioridade_label: 'Média',
    prazo: null,
    etapa_atual: 2,
    versao_atual: '1.0',
    submetido_em: null,
    aprovado_em: null,
    atualizado_em: '2026-12-01T10:00:00Z',
    criado_em: '2026-12-01T09:00:00Z',
    criado_por: 'supervisor-1',
    criado_por_nome: 'QA Supervisora',
    responsavel: 'operacional-1',
    responsavel_nome: 'QA Operacional',
    aprovado_por_nome: '',
    publicado_por_nome: '',
    publicado_em: null,
    bpmn_xml_atual: null,
    revisoes_governanca: [],
    versoes_bpmn: [],
    ...parcial,
  } as ProcessoSupervisao
}

test('classificação de prazo considera atraso, dois dias de alerta e ausência', () => {
  assert.equal(classificarPrazo('2026-12-09', HOJE), 'vencido')
  assert.equal(classificarPrazo('2026-12-10', HOJE), 'proximo')
  assert.equal(classificarPrazo('2026-12-12', HOJE), 'proximo')
  assert.equal(classificarPrazo('2026-12-20', HOJE), 'no_prazo')
  assert.equal(classificarPrazo(null, HOJE), 'sem_prazo')
})

test('descrição do prazo destaca atraso e vencimento no dia', () => {
  assert.equal(descreverPrazo('2026-12-08', HOJE).destaque, 'vencido')
  assert.match(descreverPrazo('2026-12-08', HOJE).texto, /2d em atraso/)
  assert.match(descreverPrazo('2026-12-10', HOJE).texto, /vence hoje/)
  assert.equal(descreverPrazo(null, HOJE).texto, 'Sem prazo')
})

test('indicadores separam demandas pendentes, em execução, correções e homologação', () => {
  const demandas = [
    processo({ id: 'a', status: 'rascunho' }),
    processo({ id: 'b', status: 'em_entrevista' }),
    processo({ id: 'c', status: 'em_modelagem' }),
    processo({ id: 'd', status: 'em_avaliacao' }),
    processo({ id: 'e', status: 'ajustes_solicitados' }),
    processo({ id: 'f', status: 'aguardando_validacao' }),
    processo({ id: 'g', status: 'publicado' }),
  ]

  assert.deepEqual(calcularIndicadoresDemandas(demandas), {
    pendentes: 2,
    emExecucao: 2,
    correcoesSolicitadas: 1,
    aguardandoHomologacao: 1,
  })
})

test('separa demandas atribuídas de processos criados pelo próprio usuário', () => {
  const processos = [
    processo({ id: 'atribuida', status: 'em_modelagem' }),
    processo({ id: 'criada', status: 'rascunho', criado_por: 'operacional-1', responsavel: null }),
    processo({ id: 'de-outro', status: 'em_modelagem', responsavel: 'operacional-2' }),
  ]

  assert.deepEqual(
    filtrarDemandasAtribuidas(processos, 'operacional-1').map((item) => item.id),
    ['atribuida'],
  )
  assert.deepEqual(
    filtrarProcessosCriados(processos, 'operacional-1').map((item) => item.id),
    ['criada'],
  )
})

test('ordenação prioriza prazo mais próximo e, no empate, maior prioridade', () => {
  const demandas = [
    processo({ id: 'sem-prazo', status: 'em_modelagem', prazo: null, prioridade: 'urgente' }),
    processo({ id: 'longe', status: 'em_modelagem', prazo: '2026-12-30', prioridade: 'urgente' }),
    processo({ id: 'media', status: 'em_modelagem', prazo: '2026-12-12', prioridade: 'media' }),
    processo({ id: 'urgente', status: 'em_modelagem', prazo: '2026-12-12', prioridade: 'urgente' }),
  ]

  assert.deepEqual(
    ordenarDemandas(demandas, HOJE).map((item) => item.id),
    ['urgente', 'media', 'longe', 'sem-prazo'],
  )
})

test('alertas agrupam vencidas, próximas do vencimento e correções', () => {
  const demandas = [
    processo({ id: 'vencida', status: 'em_modelagem', prazo: '2026-12-09' }),
    processo({ id: 'proxima', status: 'em_modelagem', prazo: '2026-12-11' }),
    processo({ id: 'correcao', status: 'ajustes_solicitados', prazo: '2026-12-20' }),
    processo({ id: 'tranquila', status: 'em_modelagem', prazo: '2026-12-25' }),
  ]

  const alertas = agruparAlertas(demandas, HOJE)

  assert.deepEqual(alertas.vencidas.map((item) => item.id), ['vencida'])
  assert.deepEqual(alertas.proximas.map((item) => item.id), ['proxima'])
  assert.deepEqual(alertas.correcoes.map((item) => item.id), ['correcao'])
})
