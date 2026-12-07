"""As contas das três teses, refeitas a partir das premissas da planilha (abas `LATAM Contas`, `EUA Contas` e
`Ganho de Share Brasil`).

Cada função devolve uma lista de linhas (rótulo, valor recalculado em Python, valor da célula do Excel, célula), para
mostrar que cada número do deck sai de uma conta explícita e não de um valor digitado. Unidades: R$ mi, salvo
indicação.
"""
from __future__ import annotations

from .modelo import Planilha

Linha = tuple[str, float, float | None, str]  # valor do Excel = None quando a linha é derivada (sem célula própria)


def tese_latam(p: Planilha) -> list[Linha]:
    """Tese I: liquidar o Peru e comprar três fábricas no Centro-Sul (slides 12, 14 e 15)."""
    A = "LATAM Contas"
    v = lambda ref: float(p.v(A, ref))  # noqa: E731
    # 1) saída do Peru: cada ativo × % que vira caixa, menos passivo e custo de fechar
    caixa_ativos = sum(v(f"F{n}") * v(f"G{n}") for n in range(23, 28))
    caixa_saida = caixa_ativos + v("H28") + v("H29")
    # 2) alvos: receita = volume × preço; EBITDA = receita × (margem da Tigre no país − desconto de segunda marca)
    receitas = {c: v(f"{c}35") * v(f"{c}41") for c in "EFG"}
    ebitdas = {c: receitas[c] * (v(f"{c}49") - v(f"{c}50")) for c in "EFG"}
    precos = {c: ebitdas[c] * v(f"{c}64") for c in "EFG"}
    compras = sum(precos.values())
    # 3) sinergia: ganho de margem observado na Amanco (Mexichem, 2007) sobre a receita dos alvos
    sinergia = v("E76") * sum(receitas.values())
    ebitda_add = sum(ebitdas.values()) + sinergia - v("E14")
    investimento = compras - caixa_saida
    valor_ebitda = ebitda_add * float(p.v("Deal e Retornos", "E12"))
    return [
        ("Caixa da saída do Peru", caixa_saida, v("H30"), "LATAM Contas!H30"),
        ("Receita dos três alvos", sum(receitas.values()), v("H45"), "LATAM Contas!H45"),
        ("EBITDA dos três alvos", sum(ebitdas.values()), v("H47"), "LATAM Contas!H47"),
        ("Preço das três compras", compras, v("H65"), "LATAM Contas!H65"),
        ("Múltiplo médio pago (x)", compras / sum(ebitdas.values()), v("H64"), "LATAM Contas!H64"),
        ("% das compras pago pelo Peru", caixa_saida / compras, None, "derivado: H30 / H65 (slide 14: 92%)"),
        ("Sinergia anual", sinergia, v("E78"), "LATAM Contas!E78"),
        ("EBITDA adicionado (alvos + sinergia − Peru)", ebitda_add, v("E85"), "LATAM Contas!E85"),
        ("Caixa próprio do grupo", investimento, v("E89"), "LATAM Contas!E89"),
        ("Valor do EBITDA adicionado a 8,4x", valor_ebitda, v("E90"), "LATAM Contas!E90"),
        ("Valor criado", valor_ebitda - investimento, v("E91"), "LATAM Contas!E91"),
    ]


def tese_eua(p: Planilha) -> list[Linha]:
    """Tese II: quatro alavancas de execução na Tigre USA (slide 19). Ponte do EBITDA em US$ mi e R$ mi."""
    A = "EUA Contas"
    v = lambda ref: float(p.v(A, ref))  # noqa: E731
    usd = v("E42") + v("E43") + v("E44") + v("E45")
    brl = v("F42") + v("F43") + v("F44") + v("F45")
    perdidos = v("E16") * v("E22")
    return [
        ("EBITDA depois das alavancas (US$ mi)", usd, v("E46"), "EUA Contas!E46"),
        ("EBITDA depois das alavancas (R$ mi)", brl, v("F46"), "EUA Contas!F46"),
        ("Câmbio implícito na ponte (R$/US$)", v("F46") / v("E46"), None, "derivado: F46 / E46"),
        ("Pedidos perdidos por atraso (US$ mi)", perdidos, None, "derivado: E16 × E22"),
        ("Parcela recuperada pela produção no prazo", v("E34") / perdidos, None, "derivado: E34 / (E16 × E22)"),
        ("Portfólio: economia − contribuição perdida (US$ mi)", v("E36") + v("E37"), v("E43"), "EUA Contas!E43"),
    ]


def breakeven_corte_preco(corte: float, margem_contribuicao: float) -> float:
    """Ganho de volume que mantém o lucro bruto constante depois de um corte de preço.

    Com preço P, custo variável c e volume Q, a margem de contribuição é m = (P − c)/P. Depois de cortar o preço em
    `corte`, o lucro bruto fica igual se Q'·(P(1 − corte) − c) = Q·(P − c), ou seja,
    Q'/Q − 1 = corte / (m − corte).

    Args:
        corte: corte de preço (0,06 = 6%).
        margem_contribuicao: margem depois dos custos variáveis, antes do corte.

    Returns:
        O ganho de volume necessário (0,128 = +12,8%).
    """
    if margem_contribuicao <= corte:
        raise ValueError("o corte consome toda a margem: nenhum ganho de volume compensa")
    return corte / (margem_contribuicao - corte)


def tese_brasil(p: Planilha) -> list[Linha]:
    """Tese III: corte de 6% de preço em saneamento e incorporadoras (slides 21 a 23)."""
    A = "Ganho de Share Brasil"
    v = lambda ref: float(p.v(A, ref))  # noqa: E731
    be = breakeven_corte_preco(v("E12"), v("E54"))
    supreme_por_ponto = v("E11") / v("E10")
    return [
        ("Volume necessário para o corte se pagar", be, v("E55"), "Ganho de Share Brasil!E55"),
        ("Volume premissa do caso base", v("E29"), v("F73"), "Ganho de Share Brasil!F73"),
        ("Folga: premissa ÷ breakeven (x)", v("E29") / be, None, "derivado: premissa ÷ breakeven"),
        ("Supreme: volume por ponto de preço cedido (x)", supreme_por_ponto, None, "derivado: E11 / E10"),
        ("Volume Supreme escalado para corte de 6%", supreme_por_ponto * v("E12"), None, "derivado: (E11 / E10) × E12"),
        ("Share da Tigre nos pregões depois do corte", v("E73"), None, "premissa: Ganho de Share Brasil!E73"),
    ]


def grade_breakeven(p: Planilha) -> tuple[list[float], list[float], list[list[float]], list[list[float]]]:
    """Grade corte × margem de contribuição: recalculada e a do Excel (`D80:I84`)."""
    A = "Ganho de Share Brasil"
    cortes = [float(p.v(A, f"D{n}")) for n in range(80, 85)]
    margens = [float(p.v(A, f"{c}79")) for c in "EFGHI"]
    calc = [[breakeven_corte_preco(c, mg) for mg in margens] for c in cortes]
    xl = p.grade(A, "E80", 5, 5)
    return cortes, margens, calc, xl
