from django.template import Library
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from utils.urls import formata_preco as formata_preco_utils

register = Library()

@register.filter
def formata_preco(valor):
    return formata_preco_utils(valor)


@register.filter(name='formatar_preco')
def formatar_preco(valor):
    return formata_preco_utils(valor)


@register.filter(name="percentual_desconto")
def percentual_desconto(produto):
    """Retorna desconto arredondado, ou zero se os preços não formam uma oferta."""
    try:
        preco = Decimal(str(produto.preco_marketing))
        promocional = Decimal(str(produto.preco_marketing_promocional))
    except (AttributeError, InvalidOperation, TypeError, ValueError):
        return 0

    if not preco.is_finite() or not promocional.is_finite() or preco <= 0 or promocional <= 0 or promocional >= preco:
        return 0

    return int(((preco - promocional) * Decimal("100") / preco).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


@register.filter(name="preco_em_partes")
def preco_em_partes(valor):
    """Divide o preço brasileiro em reais e centavos para destaque tipográfico."""
    texto = formata_preco_utils(valor)
    if "," not in texto:
        return {"inteiro": texto, "centavos": "00"}
    inteiro, centavos = texto.rsplit(",", 1)
    return {"inteiro": inteiro, "centavos": centavos}


@register.inclusion_tag("produto/partials/preco_oferta.html")
def preco_oferta(produto):
    """Prepara preço promocional, parcelas e rótulos explícitos de estudo."""
    try:
        preco_base = Decimal(str(produto.preco_marketing))
        preco_promocional = Decimal(str(produto.preco_marketing_promocional))
    except (AttributeError, InvalidOperation, TypeError, ValueError):
        preco_base = Decimal("0.00")
        preco_promocional = Decimal("0.00")

    desconto = percentual_desconto(produto)
    preco_atual = preco_promocional if desconto else preco_base
    parcelas = (preco_base / Decimal("6")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "preco_base": preco_base,
        "preco_atual": preco_atual,
        "parcelas": parcelas,
        "desconto": desconto,
    }
