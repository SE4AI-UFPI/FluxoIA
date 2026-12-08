from django.db.models import F, Q, QuerySet
from rest_framework_simplejwt.tokens import RefreshToken
from core.models import PapelUsuario, User

# Campos que o usuário pode usar para ordenar a listagem (allowlist evita
# ordenação por campos internos ou custosos).
CAMPOS_ORDENACAO = {
    'nome': ('nome', 'email'),
    '-nome': ('-nome', 'email'),
    'cadastro': ('criado_em', 'nome'),
    '-cadastro': ('-criado_em', 'nome'),
    'status': ('is_active', 'nome'),
    '-status': ('-is_active', 'nome'),
    'perfil': ('papel', 'nome'),
    '-perfil': ('-papel', 'nome'),
}
ORDENACAO_PADRAO = 'nome'


def listar_usuarios(
    *,
    busca: str | None = None,
    nome: str | None = None,
    email: str | None = None,
    matricula: str | None = None,
    unidade: str | None = None,
    papel: str | None = None,
    secretaria: str | None = None,
    setor: str | None = None,
    is_active: str | None = None,
    ordenacao: str | None = None,
    usuario_solicitante: User | None = None,
) -> QuerySet[User]:
    """Lista usuários aplicando filtros e ordenação antes da paginação."""
    qs = User.objects.all()

    if busca:
        termo = busca.strip()
        qs = qs.filter(
            Q(nome__icontains=termo)
            | Q(email__icontains=termo)
            | Q(matricula__icontains=termo)
            | Q(setor__icontains=termo)
            | Q(secretaria__icontains=termo)
        )

    if nome:
        qs = qs.filter(nome__icontains=nome.strip())

    if email:
        qs = qs.filter(email__icontains=email.strip())

    if matricula:
        qs = qs.filter(matricula__icontains=matricula.strip())

    if unidade:
        termo = unidade.strip()
        qs = qs.filter(Q(setor__icontains=termo) | Q(secretaria__icontains=termo))

    if papel:
        qs = qs.filter(papel=papel)

    if secretaria:
        qs = qs.filter(secretaria__icontains=secretaria)

    if setor:
        qs = qs.filter(setor__icontains=setor)

    if is_active is not None:
        ativo = is_active.lower() in ('true', '1', 'yes')
        qs = qs.filter(is_active=ativo)

    if usuario_solicitante and usuario_solicitante.papel != PapelUsuario.ADMIN:
        qs = qs.filter(pk=usuario_solicitante.pk)

    return _aplicar_ordenacao(qs, ordenacao)


def _aplicar_ordenacao(qs: QuerySet[User], ordenacao: str | None) -> QuerySet[User]:
    chave = (ordenacao or ORDENACAO_PADRAO).strip()
    if chave not in CAMPOS_ORDENACAO and chave not in ('ultimo_acesso', '-ultimo_acesso'):
        chave = ORDENACAO_PADRAO

    if chave in ('ultimo_acesso', '-ultimo_acesso'):
        # Quem nunca acessou deve ficar sempre no fim da lista.
        expressao = F('ultimo_acesso')
        expressao = expressao.asc(nulls_last=True) if chave == 'ultimo_acesso' else expressao.desc(nulls_last=True)
        return qs.order_by(expressao, 'nome')

    return qs.order_by(*CAMPOS_ORDENACAO[chave])


def criar_usuario(*, dados: dict) -> User:
    """Cria um novo usuário criptografando a senha (quando informada)."""
    dados_limpos = dict(dados)
    password = dados_limpos.pop('password', None)
    return User.objects.create_user(password=password, **dados_limpos)


def registrar_usuario_com_tokens(*, dados: dict) -> dict:
    """Realiza o auto-cadastro (Sign Up) e já emite os tokens JWT de acesso."""
    user = criar_usuario(dados=dados)
    refresh = RefreshToken.for_user(user)
    return {
        'user': user,
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


def atualizar_usuario(*, usuario_alvo: User, dados: dict, usuario_solicitante: User) -> User:
    """
    Atualiza os dados de um usuário.
    Se quem está editando não for ADMIN, impede alteração de 'papel' e 'is_active'.
    """
    dados_limpos = dict(dados)

    if usuario_solicitante.papel != PapelUsuario.ADMIN:
        dados_limpos.pop('papel', None)
        dados_limpos.pop('is_active', None)
        dados_limpos.pop('secretaria', None)
        dados_limpos.pop('setor', None)
        dados_limpos.pop('setores_vinculados', None)
        dados_limpos.pop('permissoes', None)

    password = dados_limpos.pop('password', None)

    for campo, valor in dados_limpos.items():
        setattr(usuario_alvo, campo, valor)

    if password:
        usuario_alvo.set_password(password)

    usuario_alvo.save()
    return usuario_alvo


def alterar_senha(*, usuario: User, nova_senha: str) -> None:
    """Altera a senha do usuário autenticado."""
    usuario.set_password(nova_senha)
    usuario.save(update_fields=['password', 'atualizado_em'])


def remover_usuario(*, usuario_alvo: User) -> None:
    """Remove um usuário do banco de dados."""
    usuario_alvo.delete()
