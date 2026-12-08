"""
Django settings for FluxoIA backend project.
"""

from datetime import timedelta
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / '.env')

_raw_secret_key = os.getenv(
    'DJANGO_SECRET_KEY',
    'django-insecure-7w*=h_=qr*mqe-fs2qtli9e)wyrtmy7*l#@f=_gounv=t_+&(%',
)
SECRET_KEY = (
    _raw_secret_key
    if len(_raw_secret_key.encode('utf-8')) >= 32
    else f'{_raw_secret_key}-fluxoia-dev-hmac-sha256-padding-key'
)

DEBUG = os.getenv('DJANGO_DEBUG', 'True').lower() in ('true', '1', 'yes')

ALLOWED_HOSTS = os.getenv('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'rest_framework',
    'corsheaders',
    # Local apps
    'core',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

import sys

# Database (PostgreSQL when POSTGRES_DB is set, otherwise SQLite for local dev)
# A suíte de testes roda em SQLite por padrão; para exercitar o PostgreSQL real
# use ``USE_POSTGRES_TESTS=1`` (o job de CI e o script de avaliação dependem disso).
_rodando_pytest = 'pytest' in sys.modules
_postgres_em_testes = os.getenv('USE_POSTGRES_TESTS', '').strip() == '1'
use_postgres = (
    bool(os.getenv('POSTGRES_DB'))
    and os.getenv('USE_SQLITE_TESTS') != '1'
    and (not _rodando_pytest or _postgres_em_testes)
)
if use_postgres:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.getenv('POSTGRES_DB', 'fluxoia'),
            'USER': os.getenv('POSTGRES_USER', 'postgres'),
            'PASSWORD': os.getenv('POSTGRES_PASSWORD', 'postgres'),
            'HOST': os.getenv('POSTGRES_HOST', 'localhost'),
            'PORT': os.getenv('POSTGRES_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'pt-br'
TIME_ZONE = 'America/Fortaleza'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
AUTH_USER_MODEL = 'core.User'

# CORS & REST Framework
CORS_ALLOWED_ORIGINS = os.getenv(
    'CORS_ALLOWED_ORIGINS',
    'http://localhost:5173,http://127.0.0.1:5173',
).split(',')

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'orientacoes_sessao': os.getenv('ORIENTACOES_THROTTLE_SESSAO', '10/min'),
        'orientacoes_ip': os.getenv('ORIENTACOES_THROTTLE_IP', '300/hour'),
    },
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=8),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# URL pública do frontend (usada nos links de convite/ativação por e-mail)
FRONTEND_BASE_URL = os.getenv('FRONTEND_BASE_URL', 'http://localhost:5173')

# E-mail (convites e ativação de conta)
EMAIL_BACKEND = os.getenv(
    'EMAIL_BACKEND',
    'django.core.mail.backends.console.EmailBackend',
)
EMAIL_HOST = os.getenv('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'true').lower() in ('1', 'true', 'yes')
EMAIL_TIMEOUT = int(os.getenv('EMAIL_TIMEOUT', '15'))
DEFAULT_FROM_EMAIL = os.getenv(
    'DEFAULT_FROM_EMAIL',
    'FluxoIA <nao-responda@fluxoia.pi.gov.br>',
)

# LLM Configuration (LiteLLM / DeepSeek / OpenAI / Local Ollama)
LLM_PROVIDER = os.getenv('LLM_PROVIDER', 'litellm')  # 'litellm' | 'openai_compatible'
LLM_MODEL = os.getenv('LLM_MODEL', 'gemini/gemini-2.0-flash')
LLM_BASE_URL = os.getenv('LLM_BASE_URL', '')
LLM_API_KEY = os.getenv('LLM_API_KEY', '')
LLM_TIMEOUT = int(os.getenv('LLM_TIMEOUT', '60'))

# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
# ``default`` preserva o comportamento histórico do projeto (LocMemCache).
# ``throttle`` existe exclusivamente para os contadores de rate limit do módulo
# de Orientações: usa Redis quando REDIS_URL estiver definida (preparado para o
# futuro, sem exigir o pacote ``redis`` instalado agora) e, caso contrário, cai
# para DatabaseCache — que é compartilhado entre workers e exige a execução de
# ``python manage.py createcachetable`` após as migrações.
REDIS_URL = os.getenv('REDIS_URL', '').strip()

if REDIS_URL:
    _cache_throttle = {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
    }
else:
    _cache_throttle = {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': os.getenv('ORIENTACOES_THROTTLE_TABLE', 'orientacoes_throttle_cache'),
        'TIMEOUT': 3600,
    }

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'fluxoia-default',
    },
    'throttle': _cache_throttle,
}

# ---------------------------------------------------------------------------
# Orientações — assistente público de apoio operacional
# ---------------------------------------------------------------------------
ORIENTACOES_ENABLED = os.getenv('ORIENTACOES_ENABLED', 'False').lower() in ('1', 'true', 'yes')
ORIENTACOES_RETENCAO_DIAS = int(os.getenv('ORIENTACOES_RETENCAO_DIAS', '365'))
ORIENTACOES_MAX_MENSAGENS_POR_CONSULTA = int(os.getenv('ORIENTACOES_MAX_MENSAGENS_POR_CONSULTA', '8'))
ORIENTACOES_MAX_CLARIFICACOES = int(os.getenv('ORIENTACOES_MAX_CLARIFICACOES', '2'))
ORIENTACOES_LIMIAR_CONFIANCA = float(os.getenv('ORIENTACOES_LIMIAR_CONFIANCA', '0.35'))
ORIENTACOES_LIMIAR_CONFIRMACAO = float(os.getenv('ORIENTACOES_LIMIAR_CONFIRMACAO', '0.10'))
ORIENTACOES_MAX_CANDIDATOS = int(os.getenv('ORIENTACOES_MAX_CANDIDATOS', '5'))
ORIENTACOES_USAR_LLM = os.getenv('ORIENTACOES_USAR_LLM', 'true').lower() in ('1', 'true', 'yes')

