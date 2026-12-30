from . import models
from django.views import View
from urllib.parse import urlencode
from django.shortcuts import render
from django.http import HttpResponse
from django.db.models import Case, IntegerField, Prefetch, Value, When
from django.views.generic import ListView
from django.views.generic import DetailView


class ListaProdutos(ListView):
    """
    URL: /produtos/
    """
    model = models.Produto
    template_name = "produto/produto_lista.html"
    context_object_name = "produtos"
    paginate_by = 100

    def get_queryset(self):
        queryset = super().get_queryset().select_related('categoria').order_by(
            Case(
                When(slug__startswith='vitrine-', then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            ),
            'id',
        )

        categoria_slug = self.request.GET.get('categoria', '').strip()
        termo_busca = self.request.GET.get('q', '').strip()

        if categoria_slug:
            queryset = queryset.filter(categoria__slug=categoria_slug)

        if termo_busca:
            queryset = queryset.filter(nome__icontains=termo_busca)

        return queryset

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        categoria = self.request.GET.get('categoria', '').strip()
        busca = self.request.GET.get('q', '').strip()
        contexto['categoria_selecionada'] = categoria
        contexto['busca'] = busca

        if not categoria and not busca and contexto.get('page_obj') and contexto['page_obj'].number == 1:
            catalogo = models.Produto.objects.select_related('categoria').filter(
                slug__startswith='vitrine-real-'
            ).order_by('id')
            contexto['produtos_recomendados'] = catalogo[10:16]
            contexto['produto_ate_100'] = models.Produto.objects.select_related('categoria').filter(
                preco_marketing__lte=100
            ).order_by('preco_marketing', 'id').first()

        query_dict = {}
        if categoria:
            query_dict['categoria'] = categoria
        if busca:
            query_dict['q'] = busca
        contexto['extra_query'] = urlencode(query_dict)
        return contexto


class DetalheProduto(DetailView):
    """
    URL: /produtos/detalhe/<slug:slug>/
    """
    model = models.Produto
    template_name = "produto/detalhes.html"
    context_object_name = "produto"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return super().get_queryset().select_related('categoria').prefetch_related(
            Prefetch('variacao_set', queryset=models.Variacao.objects.order_by('id'))
        )

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['variacoes'] = list(contexto['produto'].variacao_set.all())
        return contexto
    


class ExcluirProduto(View):
    """
    URL: /produtos/excluir/<int:produto_id>/
    """

    def get(self, *args, **kwargs):
        return HttpResponse("GET: Excluir produto")
