from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.contrib import messages
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render, reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import View

from produto.models import Variacao


CENTAVOS = Decimal('0.01')


def _decimal_preco(valor):
    try:
        return Decimal(str(valor or '0')).quantize(CENTAVOS, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError):
        return Decimal('0.00')


def _obter_preco_total_item(item):
    """Retorna o total da linha como Decimal, aceitando sessões antigas com floats."""
    preco_promocional = _decimal_preco(item.get('preco_quantitativo_promocional'))
    if preco_promocional > 0:
        return preco_promocional
    return _decimal_preco(item.get('preco_quantitativo'))


def _redirecionar_para_origem_segura(request, destino_padrao):
    referer = request.META.get('HTTP_REFERER', '')
    if referer and url_has_allowed_host_and_scheme(
        url=referer,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(referer)
    return redirect(destino_padrao)


def _montar_item_carrinho(variacao, quantidade):
    produto = variacao.produto
    preco_unitario = _decimal_preco(variacao.preco)
    preco_promocional = _decimal_preco(variacao.preco_promocional)
    if preco_unitario <= 0 or preco_promocional < 0 or preco_promocional > preco_unitario:
        raise ValueError('A variação tem um preço inválido.')
    if preco_promocional <= 0 or preco_promocional == preco_unitario:
        preco_promocional = None

    imagem = produto.imagem.name if produto.imagem else ''
    return {
        'produto_id': produto.id,
        'produto_nome': produto.nome,
        'variacao_nome': variacao.nome or '',
        'variacao_id': str(variacao.id),
        'preco_unitario': str(preco_unitario),
        'preco_unitario_promocional': str(preco_promocional) if preco_promocional else None,
        'preco_quantitativo': str((preco_unitario * quantidade).quantize(CENTAVOS)),
        'preco_quantitativo_promocional': (
            str((preco_promocional * quantidade).quantize(CENTAVOS))
            if preco_promocional
            else None
        ),
        'quantidade': quantidade,
        'estoque': variacao.estoque,
        'slug': produto.slug,
        'imagem': imagem,
    }


def _obter_variacao(variacao_id):
    try:
        identificador = int(variacao_id)
    except (TypeError, ValueError):
        return None
    return Variacao.objects.select_related('produto').filter(pk=identificador).first()


class Carrinho(View):
    def get(self, request, *args, **kwargs):
        carrinho = request.session.get('carrinho', {})
        if not isinstance(carrinho, dict):
            carrinho = {}

        total = sum(
            (_obter_preco_total_item(item) for item in carrinho.values() if isinstance(item, dict)),
            Decimal('0.00'),
        )
        return render(
            request,
            'carrinho_de_compras/carrinho.html',
            {'carrinho': carrinho, 'preco_quantitativo': total},
        )


class AdicionarAoCarrinho(View):
    """Adiciona uma unidade, respeitando o estoque atual da variação."""

    def post(self, request, *args, **kwargs):
        destino = reverse('produto:lista')
        variacao_id = request.POST.get('vid')
        variacao = _obter_variacao(variacao_id)
        if variacao is None:
            messages.error(request, 'Produto não encontrado.')
            return _redirecionar_para_origem_segura(request, destino)

        carrinho = request.session.get('carrinho', {})
        if not isinstance(carrinho, dict):
            carrinho = {}
        chave = str(variacao.id)
        item_atual = carrinho.get(chave)
        try:
            quantidade_atual = int(item_atual.get('quantidade', 0)) if isinstance(item_atual, dict) else 0
        except (TypeError, ValueError):
            quantidade_atual = 0

        if variacao.estoque <= 0:
            messages.error(request, 'Produto sem estoque.')
            return _redirecionar_para_origem_segura(request, destino)
        if quantidade_atual >= variacao.estoque:
            messages.error(request, 'Você já adicionou todo o estoque disponível desse produto.')
            return _redirecionar_para_origem_segura(request, destino)

        try:
            item = _montar_item_carrinho(variacao, max(quantidade_atual, 0) + 1)
        except ValueError:
            messages.error(request, 'O preço dessa variação está inválido.')
            return _redirecionar_para_origem_segura(request, destino)

        carrinho[chave] = item
        request.session['carrinho'] = carrinho
        request.session.modified = True

        messages.success(request, f'{variacao.produto.nome} adicionado ao carrinho de compras.')
        return _redirecionar_para_origem_segura(request, destino)


class RemoverProdutoDoCarrinho(View):
    def post(self, request, *args, **kwargs):
        variacao_id = request.POST.get('vid')
        carrinho = request.session.get('carrinho', {})

        if not isinstance(carrinho, dict) or not variacao_id or variacao_id not in carrinho:
            messages.error(request, 'Produto não encontrado no carrinho.')
            return redirect('carrinho_de_compras:carrinho')

        item = carrinho.pop(variacao_id)
        request.session['carrinho'] = carrinho
        request.session.modified = True
        produto_nome = item.get('produto_nome', 'Produto') if isinstance(item, dict) else 'Produto'
        messages.success(request, f'{produto_nome} removido do carrinho de compras.')
        return redirect('carrinho_de_compras:carrinho')


class AtualizarProdutoDoCarrinho(View):
    """Atualiza a quantidade enviada pelo formulário do carrinho via POST."""

    def post(self, request, *args, **kwargs):
        variacao_id = request.POST.get('vid')
        carrinho = request.session.get('carrinho', {})
        if not isinstance(carrinho, dict) or not variacao_id or variacao_id not in carrinho:
            messages.error(request, 'Produto não encontrado no carrinho.')
            return redirect('carrinho_de_compras:carrinho')

        try:
            quantidade = int(request.POST.get('quantidade', ''))
        except (TypeError, ValueError):
            messages.error(request, 'Informe uma quantidade válida.')
            return redirect('carrinho_de_compras:carrinho')
        if quantidade < 1:
            messages.error(request, 'A quantidade precisa ser maior que zero.')
            return redirect('carrinho_de_compras:carrinho')

        variacao = _obter_variacao(variacao_id)
        if variacao is None:
            carrinho.pop(variacao_id, None)
            request.session['carrinho'] = carrinho
            request.session.modified = True
            messages.error(request, 'Essa variação não está mais disponível e foi removida do carrinho.')
            return redirect('carrinho_de_compras:carrinho')

        if variacao.estoque <= 0:
            carrinho.pop(variacao_id, None)
            request.session['carrinho'] = carrinho
            request.session.modified = True
            messages.error(request, 'Essa variação ficou sem estoque e foi removida do carrinho.')
            return redirect('carrinho_de_compras:carrinho')

        if quantidade > variacao.estoque:
            quantidade = variacao.estoque
            messages.warning(request, f'A quantidade foi ajustada para o estoque disponível: {quantidade}.')
        else:
            messages.success(request, 'Quantidade atualizada.')

        try:
            item = _montar_item_carrinho(variacao, quantidade)
        except ValueError:
            messages.error(request, 'O preço dessa variação está inválido.')
            return redirect('carrinho_de_compras:carrinho')

        carrinho[variacao_id] = item
        request.session['carrinho'] = carrinho
        request.session.modified = True
        return redirect('carrinho_de_compras:carrinho')
