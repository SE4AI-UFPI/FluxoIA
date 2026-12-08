/**
 * Executa toda a suíte `node:test` do frontend.
 *
 * Os testes usam `node:test` + `node:assert` e importam módulos TypeScript do
 * projeto com caminhos relativos **sem extensão** — o Node puro não resolve isso,
 * então os arquivos são carregados pelo Vite em modo SSR (mesma abordagem do
 * `run-process-readonly.mjs`, mas sem lista fixa de arquivos).
 *
 * Uso: `npm run test:unidade` ou `node tests/run-node-tests.mjs`.
 */
import { readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'

const diretorioDosTestes = new URL('.', import.meta.url)
const arquivos = readdirSync(diretorioDosTestes)
  .filter((nome) => /\.test\.tsx?$/.test(nome))
  .sort()

if (arquivos.length === 0) {
  console.error('Nenhum arquivo de teste encontrado em tests/.')
  process.exit(1)
}

console.log(`Executando ${arquivos.length} arquivo(s) de teste: ${arquivos.join(', ')}`)

const server = await createServer({
  server: { middlewareMode: true },
  appType: 'custom',
  logLevel: 'error',
})

try {
  for (const arquivo of arquivos) {
    await server.ssrLoadModule(`/tests/${arquivo}`)
  }
} catch (erro) {
  console.error(`Falha ao carregar testes de ${fileURLToPath(diretorioDosTestes)}`)
  throw erro
} finally {
  await server.close()
}
