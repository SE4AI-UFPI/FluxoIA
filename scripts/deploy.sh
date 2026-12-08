#!/usr/bin/env bash
# ==============================================================================
# FluxoIA - Script de Deploy Automático para Ubuntu VPS (Sem Docker)
# ==============================================================================
set -euo pipefail

# Diretório raiz do projeto (onde o script está localizado)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "==> Iniciando deploy do FluxoIA em: ${PROJECT_ROOT}"
cd "${PROJECT_ROOT}"

# 1. Atualizar repositório Git
echo "==> Sincronizando código com origin/main..."
git fetch origin main
git reset --hard origin/main

# 1.1 Garantir que os containers de infraestrutura (Postgres e LiteLLM) estão ativos e atualizados
echo "==> Atualizando e iniciando serviços Docker (Postgres e LiteLLM)..."
docker compose up -d db litellm

# 2. Configurar backend Python
echo "==> Configurando Backend (Python venv)..."
if [ ! -d "backend/venv" ]; then
    echo "    Criando ambiente virtual em backend/venv..."
    python3 -m venv backend/venv
fi

source backend/venv/bin/activate

echo "    Instalando/atualizando dependências Python..."
pip install --upgrade pip --quiet
pip install -r backend/requirements.txt --quiet

echo "    Executando migrações do banco de dados..."
python backend/manage.py migrate --noinput

echo "    Garantindo a tabela de cache usada pelo rate limit das Orientações..."
python backend/manage.py createcachetable

echo "    Coletando arquivos estáticos..."
python backend/manage.py collectstatic --noinput

deactivate

# 3. Configurar frontend Node.js / React
echo "==> Compilando Frontend (React/Vite)..."
cd "${PROJECT_ROOT}/frontend"

if [ -f "package-lock.json" ]; then
    npm ci --silent
else
    npm install --silent
fi

npm run build
cd "${PROJECT_ROOT}"

# 4. Reiniciar serviços no sistema
echo "==> Reiniciando serviços do sistema..."
if systemctl is-active --quiet fluxoia; then
    sudo systemctl restart fluxoia
    echo "    Serviço 'fluxoia' (Gunicorn) reiniciado com sucesso."
else
    echo "    [AVISO] Serviço 'fluxoia' ainda não existe ou não está ativo no systemd."
    echo "    Se for o primeiro deploy, configure /etc/systemd/system/fluxoia.service."
fi

if systemctl is-active --quiet nginx; then
    sudo systemctl reload nginx
    echo "    Nginx recarregado com sucesso."
else
    echo "    [AVISO] Nginx não está ativo."
fi
# 5. Agendar a verificação diária de prazos das demandas
echo "==> Configurando agendamento diário de prazos (verificar_prazos)..."
mkdir -p "${PROJECT_ROOT}/backend/logs"
CRON_MARCADOR="manage.py verificar_prazos"
CRON_LINHA="0 7 * * * cd ${PROJECT_ROOT} && ${PROJECT_ROOT}/backend/venv/bin/python backend/manage.py verificar_prazos >> ${PROJECT_ROOT}/backend/logs/verificar_prazos.log 2>&1"
# Recria apenas a entrada do FluxoIA para manter o agendamento idempotente.
( crontab -l 2>/dev/null | grep -v "${CRON_MARCADOR}" || true; echo "${CRON_LINHA}" ) | crontab -
echo "    Cron diÃ¡rio configurado para 07:00 (log: backend/logs/verificar_prazos.log)."
echo "==> Deploy concluído com sucesso!"
