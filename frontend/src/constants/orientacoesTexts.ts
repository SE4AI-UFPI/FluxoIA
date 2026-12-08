/**
 * Todos os textos da página pública de Orientações.
 *
 * Centralizados aqui para revisão institucional: nenhum texto de interface deve
 * ser escrito direto nos componentes.
 */
export const ORIENTACOES_TEXTS = {
  marca: 'FluxoIA',
  titulo: 'Orientações',
  subtitulo:
    'Apoio operacional para colaboradores: descreva a situação e veja como o processo oficial funciona.',
  avisoPrivacidade:
    'Não informe dados pessoais (CPF, e-mail, telefone). A conversa é registrada sem esses dados.',
  avisoBase:
    'As respostas usam apenas processos já validados pelo órgão. Se o processo ainda não estiver publicado, avisamos em vez de improvisar.',
  carregando: 'Carregando…',
  indisponivelTitulo: 'Orientações indisponível',
  indisponivelTexto:
    'Este serviço está desativado neste ambiente. Use o acesso institucional para falar com a equipe responsável.',
  erroTitulo: 'Não foi possível concluir agora',
  erroTexto: 'Tente novamente em alguns instantes ou procure o protocolo geral do órgão.',
  campoLabel: 'Descreva sua dúvida',
  campoPlaceholder: 'Ex.: preciso autorizar um evento em via pública, o que devo fazer?',
  enviar: 'Enviar',
  enviando: 'Enviando…',
  novaConsulta: 'Nova consulta',
  entrar: 'Acesso institucional',
  suporteOperacional: 'Suporte operacional',
  suporteAjuda: 'Consulta aberta às Orientações, sem necessidade de login.',
  divisoriaOu: 'ou',
  limiteAtingido:
    'Esta conversa atingiu o limite de mensagens. Abra uma nova consulta para tratar de outro assunto.',
  opcoesTitulo: 'Qual destes processos corresponde ao que você precisa?',
  opcoesAjuda: 'Selecione uma opção. Se nenhuma servir, escolha "Nenhum destes".',
  voceEstaAqui: {
    titulo: 'Você está aqui',
    descricao: 'Etapas do processo publicado, na ordem. A etapa destacada é a que corresponde à sua dúvida.',
    marcador: 'etapa atual',
    semEtapa: 'Não foi possível identificar a etapa pela sua mensagem — o fluxo começa na etapa 1.',
  },
  fontes: {
    titulo: 'Base oficial',
    emRevisao: 'Este processo está em revisão interna; a orientação usa a versão publicada.',
    validadaEm: 'validada em',
    versao: 'versão',
  },
  feedback: {
    pergunta: 'Esta orientação ajudou?',
    util: 'Sim',
    inutil: 'Não',
    obrigado: 'Obrigado pelo retorno.',
  },
  rotulos: {
    assistente: 'Assistente de Orientações',
    colaborador: 'Você',
    listaMensagens: 'Conversa com o assistente de Orientações',
    etapaAtual: 'etapa atual',
    opcaoNenhum: 'Nenhum destes',
  },
} as const
