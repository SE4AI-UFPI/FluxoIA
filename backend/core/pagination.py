from django.db.models import Count, Q
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

TAMANHOS_PAGINA_PERMITIDOS = (10, 20, 50)
TAMANHO_PAGINA_PADRAO = 10
TAMANHO_MAXIMO = 50


class PaginacaoUsuarios(PageNumberPagination):
    """
    Paginação da gestão de usuários.

    Além do envelope padrão, devolve os totais por status do conjunto já
    filtrado, evitando uma segunda requisição para os contadores.
    """

    page_size = TAMANHO_PAGINA_PADRAO
    page_size_query_param = 'page_size'
    max_page_size = TAMANHO_MAXIMO

    def get_page_size(self, request):
        # Aceita somente as opções expostas na interface; qualquer outro
        # valor volta ao padrão para não permitir listagens extensas.
        valor = request.query_params.get(self.page_size_query_param)
        if valor is None:
            return self.page_size

        try:
            tamanho = int(valor)
        except (TypeError, ValueError):
            return self.page_size

        return tamanho if tamanho in TAMANHOS_PAGINA_PERMITIDOS else self.page_size

    def get_paginated_response(self, data):
        totais = self.page.paginator.object_list.aggregate(
            ativos=Count('id', filter=Q(is_active=True)),
            inativos=Count('id', filter=Q(is_active=False)),
        )

        return Response(
            {
                'count': self.page.paginator.count,
                'total_paginas': self.page.paginator.num_pages,
                'pagina': self.page.number,
                'tamanho_pagina': self.get_page_size(self.request),
                'totais_filtrados': {
                    'ativos': totais['ativos'] or 0,
                    'inativos': totais['inativos'] or 0,
                },
                'next': self.get_next_link(),
                'previous': self.get_previous_link(),
                'results': data,
            }
        )
