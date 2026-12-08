# Guia de Deploy Nativo na VPS Contabo (Sem Docker e Sem LiteLLM)

Este guia descreve como configurar a VPS Ubuntu da Contabo e o pipeline de CI/CD do GitHub Actions para o **FluxoIA**.

---

## 1. O que roda na VPS

- **Sistema Operacional:** Ubuntu 22.04 LTS ou 24.04 LTS
- **Web Server & Proxy:** Nginx (porta 80)
- **Backend:** Python 3.12 + Gunicorn (gerenciado por `systemd`)
- **Frontend:** React + Vite (arquivos estáticos compilados em `frontend/dist/` servidos direto pelo Nginx)
- **Banco de Dados:** SQLite (padrão sem dependência extra) ou PostgreSQL local
- **IA / LLM:** Conexão direta com provedores (ex: DeepSeek ou OpenAI) sem necessidade de proxy LiteLLM

---

## 2. Passo a Passo Inicial na VPS (Feito 1 única vez)

Acesse a VPS via SSH (pelo terminal ou PuTTY):
```bash
ssh root@<IP_DA_SUA_VPS>
```

### 2.1 Atualizar o sistema e instalar dependências básicas
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git curl nginx python3-pip python3-venv build-essential
```

### 2.2 Instalar Node.js (v20 LTS)
```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
```

### 2.3 Clonar o repositório em `/var/www/fluxoia`
```bash
sudo mkdir -p /var/www/fluxoia
sudo chown -R $USER:$USER /var/www/fluxoia
git clone https://github.com/SE4AI-UFPI/FluxoIA.git /var/www/fluxoia
cd /var/www/fluxoia
```

### 2.4 Criar e preencher o `.env` do Backend
Crie o arquivo `/var/www/fluxoia/backend/.env`:
```bash
cat << 'EOF' > /var/www/fluxoia/backend/.env
# Chave secreta do Django (gere uma aleatória ou deixe esta provisória)
DJANGO_SECRET_KEY=sua-chave-secreta-muito-segura-e-longa-32-chars

DJANGO_DEBUG=False
# Adicione o IP da sua VPS ou domínio:
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,<IP_DA_SUA_VPS>
CORS_ALLOWED_ORIGINS=http://localhost,http://127.0.0.1,http://<IP_DA_SUA_VPS>

# Conexão Direta com a LLM (DeepSeek ou OpenAI) sem LiteLLM
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
LLM_API_KEY=sk-sua-chave-aqui-da-deepseek
LLM_TIMEOUT=120
EOF
```

### 2.5 Configurar o Serviço Systemd (Gunicorn)
Copie o template de serviço incluído no repositório:
```bash
sudo cp /var/www/fluxoia/scripts/fluxoia.service /etc/systemd/system/fluxoia.service
sudo systemctl daemon-reload
sudo systemctl enable fluxoia
```

### 2.6 Configurar o Nginx
```bash
sudo cp /var/www/fluxoia/scripts/nginx-fluxoia.conf /etc/nginx/sites-available/fluxoia
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/fluxoia /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 2.7 Executar o Primeiro Deploy Manual
Rode o script para instalar tudo pela primeira vez:
```bash
chmod +x /var/www/fluxoia/scripts/deploy.sh
/var/www/fluxoia/scripts/deploy.sh
```

Pronto! Acesse no navegador: `http://<IP_DA_SUA_VPS>`

### 2.8 Módulo de Orientações (assistente público)

O assistente de Orientações responde **sem login** e usa um cache próprio para o
rate limit. Três passos são obrigatórios em produção:

1. **Tabela de cache dos contadores** — o `scripts/deploy.sh` já executa
   `manage.py createcachetable` logo após as migrações. Para rodar manualmente:
   ```bash
   cd /var/www/fluxoia
   source backend/venv/bin/activate
   python backend/manage.py createcachetable
   ```
   Sem essa tabela (e sem Redis), o rate limit falha com erro de banco.
   Alternativa compartilhada entre workers: definir `REDIS_URL` no `.env`
   (requer servidor Redis e o pacote `redis` instalado no venv).

2. **Habilitar a flag e ajustar os limites** no `/var/www/fluxoia/backend/.env`:
   ```bash
   ORIENTACOES_ENABLED=True
   ORIENTACOES_THROTTLE_SESSAO=10/min
   ORIENTACOES_THROTTLE_IP=300/hour
   ORIENTACOES_RETENCAO_DIAS=365
   ```

3. **Indexar o corpus oficial** (apenas processos validados pelo coordenador) e
   manter o índice atualizado após cada publicação:
   ```bash
   python backend/manage.py reindexar_orientacoes
   python backend/manage.py seed_sinonimos_orientacoes   # vocabulário inicial
   ```

O comando `manage.py check` emite o aviso `orientacoes.W001` se a flag estiver
ligada com `DEBUG=False` e o cache `throttle` for LocMemCache (contadores não
compartilhados entre workers).

Para aplicar a política de retenção (LGPD), agende a limpeza mensal:
```bash
sudo crontab -e
# 0 4 1 * * cd /var/www/fluxoia && backend/venv/bin/python backend/manage.py limpar_orientacoes >> backend/logs/limpar_orientacoes.log 2>&1
```

#### Testes e avaliação em PostgreSQL

A suíte roda em SQLite por padrão. Para exercitar também a busca textual nativa
(`django.contrib.postgres`, config `portuguese`) e a avaliação do assistente:

```bash
cd /var/www/fluxoia
source backend/venv/bin/activate

# testes contra o Postgres do docker-compose
export POSTGRES_DB=fluxoia POSTGRES_USER=fluxoia POSTGRES_PASSWORD=<senha>
export POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=5432 USE_POSTGRES_TESTS=1
pytest backend -q

# avaliação do assistente (métricas de top-1, top-3, etapa, abstenção)
python backend/scripts/eval_orientacoes.py --verboso
```

O arquivo `backend/tests/fixtures/orientacoes_casos.json` é editável: substitua o
array `perguntas` pelas perguntas reais coletadas com a equipe, sem alterar o
formato dos campos.

---

## 3. Configurar CI/CD com GitHub Actions

O repositório já contém o workflow [deploy.yml](file:///.github/workflows/deploy.yml). Toda vez que você der `git push origin main`, o GitHub Actions roda os testes unitários e atualiza a VPS automaticamente.

### 3.1 Gerar o par de chaves SSH para o GitHub Actions
No terminal da sua máquina local ou na própria VPS, crie uma chave dedicada para o deploy:
```bash
ssh-keygen -t ed25519 -C "github-actions-deploy" -f ~/deploy_key -N ""
```
Isso gera:
- `~/deploy_key` (chave privada)
- `~/deploy_key.pub` (chave pública)

Adicione a chave pública na VPS em `~/.ssh/authorized_keys`:
```bash
cat ~/deploy_key.pub >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

### 3.2 Adicionar os Segredos no GitHub
Vá no GitHub em **Settings** > **Secrets and variables** > **Actions** > **New repository secret** e cadastre:

| Nome do Secret | Valor |
| --- | --- |
| `VPS_HOST` | O IP da sua VPS Contabo (ex: `161.97.xxx.xxx`) |
| `VPS_USER` | `root` (ou o usuário configurado na VPS) |
| `VPS_SSH_KEY` | O conteúdo completo da chave privada `deploy_key` (incluindo `-----BEGIN...` e `-----END...`) |
| `VPS_PORT` | `22` (opcional, padrão 22) |

A partir daí, qualquer commit na branch `main` disparará o teste e o deploy automático na Contabo!
