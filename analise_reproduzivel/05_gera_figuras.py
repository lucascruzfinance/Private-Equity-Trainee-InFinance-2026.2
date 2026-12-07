"""05 · Gera as imagens do README: os slides do deck e os gráficos da análise reproduzível.

Tudo sai dos dois arquivos publicados na raiz (o PDF e o Excel). Os gráficos usam a paleta do próprio deck.

Saídas em docs/img/:
    slides/slide_01.jpg ... slide_29.jpg   páginas do PDF
    g01_cascata_tir.png                    TIR standalone → teses → TIR final
    g02_ponte_valor.png                    de R$ 1,6 bi a R$ 3,6 bi recebidos, por alavanca
    g03_grade_tir.png                      TIR por ano × múltiplo de saída, com e sem as teses
    g04_football_field.png                 valor standalone por método contra o preço de entrada
    g05_estresse.png                       execução parcial e atraso das teses
    g06_monte_carlo.png                    distribuição da TIR com execução, atraso e múltiplo incertos
    g07_advent.png                         TIR da Advent se recusar, contra os 19,9% da proposta
    g08_ebitda_teses.png                   EBITDA standalone e incremental por tese
    g09_corte_preco.png                    economia do corte de preço da Tese Brasil

Uso:
    python analise_reproduzivel/05_gera_figuras.py [--sem-slides]
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from tigre_pe import carrega  # noqa: E402
from tigre_pe import retornos as R  # noqa: E402
from tigre_pe import teses as T  # noqa: E402
from tigre_pe.modelo import RAIZ, TESES  # noqa: E402

PDF = RAIZ / "Tigre l Trainee Private Equity l 2026.2.pdf"
IMG = RAIZ / "docs" / "img"

# paleta extraída do deck (desenhos vetoriais dos slides 2, 24 e 27)
FUNDO, AZUL, AZUL_CLARO, AZUL_ESCURO, CIANO = "#01042d", "#4269ec", "#8a9ef9", "#071673", "#86eaf8"
TEXTO, GRADE, NEGATIVO = "#e8ecff", "#2a2f66", "#f2777a"
FONTE = "Fonte: modelo do grupo (Tigre l Trainee Private Equity l 2026.2.xlsx); recálculo em Python deste repositório."

plt.rcParams.update({
    "figure.facecolor": FUNDO, "axes.facecolor": FUNDO, "savefig.facecolor": FUNDO,
    "text.color": TEXTO, "axes.labelcolor": TEXTO, "xtick.color": TEXTO, "ytick.color": TEXTO,
    "axes.edgecolor": GRADE, "axes.grid": False, "font.family": "DejaVu Sans", "font.size": 10.5,
    "axes.titleweight": "bold", "axes.titlesize": 13, "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False,
})
MAPA = LinearSegmentedColormap.from_list("deck", [AZUL_ESCURO, AZUL, AZUL_CLARO, CIANO])


def br(x: float, casas: int = 1, suf: str = "") -> str:
    return f"{x:,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".") + suf


def _fecha(fig: plt.Figure, nome: str, titulo: str, subtitulo: str, fonte: str = FONTE) -> None:
    fig.suptitle(titulo, x=0.012, y=0.985, ha="left", fontsize=15, fontweight="bold", color="white")
    fig.text(0.012, 0.925, subtitulo, ha="left", fontsize=10.5, color=AZUL_CLARO)
    fig.text(0.012, 0.012, fonte, ha="left", fontsize=8, color="#9aa3d6")
    fig.savefig(IMG / nome, dpi=170)
    plt.close(fig)
    print("gravado", IMG / nome)


def _cascata(ax: plt.Axes, rotulos: list[str], valores: list[float], fmt, totais: set[int]) -> None:
    base = 0.0
    for i, (r, v) in enumerate(zip(rotulos, valores)):
        if i in totais:
            ax.bar(i, v, color=AZUL, width=0.62, edgecolor=AZUL_CLARO)
            ax.text(i, v, fmt(v), ha="center", va="bottom", fontweight="bold", fontsize=11)
            base = v
        else:
            ax.bar(i, v, bottom=base if v >= 0 else base + v, color=CIANO if v >= 0 else NEGATIVO, width=0.62)
            topo = base + max(v, 0)
            ax.text(i, topo, ("+" if v > 0 else "") + fmt(v), ha="center", va="bottom", fontsize=10.5)
            if i + 1 < len(valores):
                ax.plot([i + 0.31, i + 0.69], [base + v] * 2, color=AZUL_CLARO, lw=0.8, ls=":")
            base += v
    ax.set_xticks(range(len(rotulos)), rotulos)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)


# Pessoas físicas citadas como fonte de conversa não aparecem nas imagens públicas: o nome é capturado pelo contexto (sem
# ficar gravado aqui) e coberto com a cor do fundo, e a foto da chamada de vídeo do slide de entrevista é pixelada. Tudo é
# feito na cópia em memória: o PDF da raiz nunca é alterado.
REDIGIR = [r"Ex-CFO,\s*([^\[\n]+?)\s*\[", r"conversa com\s+([^,\n]+),"]
SLIDES_COM_FOTO_DE_TERCEIROS = {18}


def _redige(pagina) -> int:
    """Cobre com a cor do fundo os nomes de pessoas que casam com `REDIGIR`.

    Args:
        pagina: página do pymupdf (da cópia em memória).

    Returns:
        Quantos trechos foram cobertos.
    """
    import re

    import pymupdf

    antes = pagina.get_pixmap(dpi=72)
    n = 0
    for padrao in REDIGIR:
        for m in re.finditer(padrao, pagina.get_text()):
            for r in pagina.search_for(m.group(1).strip()):
                # fundo = mediana de pontos logo acima e logo abaixo da caixa do nome (fora das letras)
                ys = (max(int(r.y0) - 2, 0), min(int(r.y1) + 1, antes.height - 1))
                xs = [int(r.x0 + f * r.width) for f in (0.1, 0.3, 0.5, 0.7, 0.9)]
                amostras = sorted((antes.pixel(x, y)[:3] for x in xs for y in ys), key=sum)
                fundo = tuple(c / 255 for c in amostras[len(amostras) // 2])
                texto = (0.9, 0.92, 1.0) if sum(fundo) < 1.5 else (0.35, 0.35, 0.35)
                pagina.add_redact_annot(r, text="[nome omitido]", fill=fundo, text_color=texto, fontsize=7,
                                        align=pymupdf.TEXT_ALIGN_LEFT)
                n += 1
    if n:
        pagina.apply_redactions(images=0)
    return n


def _pixela_fotos(pagina, imagem: "Image.Image", dpi: int) -> int:
    """Pixela as fotografias da página (imagens com 2% a 10% da área e proporção de foto).

    Args:
        pagina: página do pymupdf.
        imagem: a página já renderizada, em PIL.
        dpi: resolução da renderização, para converter pontos em pixels.

    Returns:
        Quantas fotos foram pixeladas.
    """
    from PIL import Image

    k, area, n = dpi / 72, pagina.rect.width * pagina.rect.height, 0
    for info in pagina.get_image_info():
        x0, y0, x1, y1 = info["bbox"]
        w, h = x1 - x0, y1 - y0
        if h > 0 and 0.02 <= w * h / area <= 0.10 and 1.2 <= w / h <= 3:
            caixa = tuple(int(v * k) for v in (x0, y0, x1, y1))
            trecho = imagem.crop(caixa)
            miudo = trecho.resize((max(trecho.width // 24, 1), max(trecho.height // 24, 1)), Image.BILINEAR)
            imagem.paste(miudo.resize(trecho.size, Image.NEAREST), caixa)
            n += 1
    return n


def slides() -> None:
    import pymupdf
    from PIL import Image

    destino = IMG / "slides"
    destino.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    total = min(doc.page_count, 29)
    for i in range(total):
        pagina = doc[i]
        nomes = _redige(pagina)
        pix = pagina.get_pixmap(dpi=120)
        imagem = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        fotos = _pixela_fotos(pagina, imagem, 120) if i + 1 in SLIDES_COM_FOTO_DE_TERCEIROS else 0
        if nomes or fotos:
            print(f"slide {i + 1}: {nomes} nome(s) omitido(s), {fotos} foto(s) pixelada(s)")
        imagem.save(destino / f"slide_{i + 1:02d}.jpg", quality=88)
    doc.close()
    print(f"gravados {total} slides em {destino}")


def figuras() -> None:
    m = carrega()
    ref = m.referencias
    T_ = m.ano_saida

    # g01 cascata da TIR por tese
    c = R.cascata_por_tese(m)
    nomes = ["TIR\nstandalone", "Tese LATAM", "Tese EUA", "Tese Brasil", "Dividendo\nincremental¹", "TIR do fundo"]
    acum = list(c.values())
    vals = [acum[0] * 100] + [(acum[i] - acum[i - 1]) * 100 for i in range(1, len(acum))] + [acum[-1] * 100]
    fig, ax = plt.subplots(figsize=(11, 5.6))
    fig.subplots_adjust(top=0.82, bottom=0.17, left=0.03, right=0.99)
    _cascata(ax, nomes, vals, lambda v: br(v, 1, "%"), {0, len(vals) - 1})
    fig.text(0.012, 0.045, "¹ Dividendos incrementais pagos com as teses, líquidos da dívida incremental na saída.",
             fontsize=8, color="#9aa3d6")
    _fecha(fig, "g01_cascata_tir.png", "A Tigre sozinha entrega 16,4% ao ano; as três teses somam 9,0 p.p.",
           f"TIR do fundo, saída em {T_} a {br(m.multiplo_saida, 1)}x EV/EBITDA, R$ nominais [% a.a.]")

    # g02 ponte do valor por alavanca (R$ mi)
    p = R.ponte_por_alavanca(m)
    nomes = ["Equity de\nentrada", "Crescimento\ndo EBITDA", "Dívida\nlíquida", "Expansão\nde múltiplo", "Dividendos\nrecebidos", "Total\nrecebido"]
    vals = [v / 1000 for v in p.values()] + [sum(p.values()) / 1000]
    fig, ax = plt.subplots(figsize=(11, 5.6))
    fig.subplots_adjust(top=0.82, bottom=0.14, left=0.03, right=0.99)
    _cascata(ax, nomes, vals, lambda v: br(v, 0), {0, len(vals) - 1})
    _fecha(fig, "g02_ponte_valor.png", "O retorno vem do EBITDA, não do múltiplo: a saída repete os 8,4x da entrada",
           f"Ponte do valor dos 25% do fundo, de 2026 a {T_} [R$ mi] · MOIC de {br(sum(p.values()) / m.cheque, 2)}x")

    # g03 grade com e sem teses
    anos, mults = ref["grade_anos"], ref["grade_multiplos"]
    com, _ = R.grade_saida(m, anos, mults)
    sem = np.array([[R.tir(R.fluxos_fundo(m, m.ebitda_sa, m.nd_sa, m.div_sa, a, x)) for x in mults] for a in anos])
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.8))
    fig.subplots_adjust(top=0.8, bottom=0.12, left=0.05, right=0.99, wspace=0.12)
    for ax, g, tit in ((axs[0], com, "Com as três teses"), (axs[1], sem, "Sem as teses, pagando o mesmo preço")):
        ax.imshow(g, cmap=MAPA, vmin=-0.05, vmax=0.45, aspect="auto")
        for i in range(len(anos)):
            for j in range(len(mults)):
                v = g[i, j]
                peso = "bold" if (anos[i] == T_ and abs(mults[j] - m.multiplo_saida) < 1e-6) else "normal"
                ax.text(j, i, br(v * 100, 1), ha="center", va="center", fontsize=9, fontweight=peso,
                        color=FUNDO if v > 0.3 else "white")
        ax.set_xticks(range(len(mults)), [f"{br(x, 1)}x" for x in mults])
        ax.set_yticks(range(len(anos)), anos)
        ax.set_title(tit, fontsize=11.5, color=AZUL_CLARO)
        ax.set_xlabel("EV/EBITDA de saída")
    axs[0].set_ylabel("Ano de saída")
    _fecha(fig, "g03_grade_tir.png", "Sem as teses, saindo em 2030 o fundo só passa de 20% a 10,4x; com elas, 7,4x já basta",
           "TIR do fundo por ano e múltiplo de saída [% a.a.] · em negrito, o caso base (2030, 8,4x)")

    # g04 football field
    ff = ref["football_field"]
    nomes_ff = {"DCF FCFF Standalone": "DCF FCFF standalone\nWACC 15,8% ± 1 p.p.",
                "FCFE Standalone": "DCF FCFE standalone\nKe 17,1% ± 1 p.p.",
                "Comparable companies - EV/EBITDA 2026E": "Comparáveis\nEV/EBITDA 2026E (tropicalizado)",
                "Comparable companies - EV/EBITDA 2025": "Comparáveis\nEV/EBITDA 2025 (tropicalizado)",
                "Precedent transactions - EV/EBITDA LTM": "Transações precedentes\nEV/EBITDA LTM",
                "Média (todas as metodologias)": "Média dos métodos"}
    itens = list(ff.items())[::-1]
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    fig.subplots_adjust(top=0.82, bottom=0.12, left=0.25, right=0.97)
    for i, (k, (mn, mx, ce)) in enumerate(itens):
        ax.barh(i, (mx - mn) / 1e6, left=mn / 1e6, color=AZUL if "Média" not in k else AZUL_CLARO, height=0.55)
        ax.text(mn / 1e6 - 0.05, i, br(mn / 1e6, 2), ha="right", va="center", fontsize=9.5)
        ax.text(mx / 1e6 + 0.05, i, br(mx / 1e6, 2), ha="left", va="center", fontsize=9.5)
    ent = m.equity_100 / 1e6
    ax.axvline(ent, color=CIANO, lw=2)
    ax.text(ent - 0.05, len(itens) - 0.45, f"Preço de entrada\nR$ {br(ent, 2)} bi (8,4x)", color=CIANO, ha="right",
            va="top", fontsize=10, fontweight="bold")
    ax.set_yticks(range(len(itens)), [nomes_ff.get(k, k) for k, _ in itens])
    ax.set_xlim(2.8, 7.0)
    ax.set_xlabel("Equity value de 100% da Tigre [R$ bi]")
    _fecha(fig, "g04_football_field.png",
           f"Pagamos {br(ref['premio_football_field'] * 100, 0)}% acima do valor justo standalone: o prêmio é a aposta nas teses",
           "Football field do equity value standalone (sem as teses) contra o preço implícito da oferta [R$ bi]")

    # g05 estresse: execução e atraso
    xs = np.linspace(0, 1, 21)
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.6), gridspec_kw={"width_ratios": [1.5, 1]})
    fig.subplots_adjust(top=0.8, bottom=0.13, left=0.06, right=0.99, wspace=0.2)
    estilos = {"Bear": (NEGATIVO, "--"), "Base": (CIANO, "-"), "Bull": (AZUL_CLARO, "--")}
    for cen, mu in m.multiplos_cenario.items():
        y = [R.tir_cenario(m, {t: x for t in TESES}, multiplo=mu)[0] * 100 for x in xs]
        cor, ls = estilos[cen]
        axs[0].plot(xs * 100, y, color=cor, ls=ls, lw=2.2, label=f"{cen} · saída a {br(mu, 2)}x")
    axs[0].axhline(20, color="white", lw=0.8, ls=":")
    axs[0].text(42, 19.35, "TIR-alvo de referência: 20%", fontsize=9)
    axs[0].set_xlabel("Execução uniforme das três teses [% do plano]")
    axs[0].set_ylabel("TIR do fundo [% a.a.]")
    axs[0].legend(frameon=False, loc="upper left")
    axs[0].set_title("Execução parcial", fontsize=11.5, color=AZUL_CLARO)
    cheio = {t: 1.0 for t in TESES}
    for k, (cen, mu) in enumerate(m.multiplos_cenario.items()):
        ys = [R.tir_cenario(m, cheio, atraso=d, multiplo=mu)[0] * 100 for d in (0, 1, 2)]
        pos = np.arange(3) + (k - 1) * 0.27
        axs[1].bar(pos, ys, width=0.25, color=estilos[cen][0], label=cen)
        for xpos, yv in zip(pos, ys):
            axs[1].text(xpos, yv + 0.3, br(yv, 1), ha="center", fontsize=8.5)
    axs[1].axhline(20, color="white", lw=0.8, ls=":")
    axs[1].set_xticks(range(3), ["no prazo", "1 ano de atraso", "2 anos de atraso"])
    axs[1].set_ylim(0, 33)
    axs[1].legend(frameon=False, ncol=3, loc="upper right", fontsize=9)
    axs[1].set_title("Teses 100% executadas, com atraso", fontsize=11.5, color=AZUL_CLARO)
    _fecha(fig, "g05_estresse.png", "O bear do deck só reduz o múltiplo; com a saída do bear, nem 75% de execução chega a 20%",
           "Estresse das teses no modelo reduzido (reproduz exatamente o standalone e o caso base) · saída em 2030 [% a.a.]",
           "Fonte: recálculo em Python deste repositório (analise_reproduzivel/03_estresse_das_teses.py); análise feita depois da banca.")

    # g06 Monte Carlo
    spec = importlib.util.spec_from_file_location("estresse", AQUI / "03_estresse_das_teses.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    P = mod.PREMISSAS
    s = R.monte_carlo(m, P["n_cenarios"], P["beta_execucao"], tuple(m.multiplos_cenario.values()), P["prob_atraso"], P["semente"])
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    fig.subplots_adjust(top=0.8, bottom=0.15, left=0.06, right=0.98)
    ax.hist(s["tir"] * 100, bins=70, color=AZUL, edgecolor=FUNDO)
    marcas = [(np.median(s["tir"]) * 100, f"Mediana {br(np.median(s['tir']) * 100, 1)}%", CIANO),
              (ref["tir"] * 100, "Caso base do deck 25,4%", "white"),
              (ref["tir_cascata"]["Standalone"] * 100, "Standalone 16,4%", NEGATIVO),
              (P["tir_alvo"] * 100, "TIR-alvo 20%", AZUL_CLARO)]
    topo = ax.get_ylim()[1]
    ax.set_ylim(0, topo * 1.42)
    for k, (x, rot, cor) in enumerate(marcas):
        ax.axvline(x, color=cor, lw=1.6, ls="-" if k == 0 else "--")
        ax.text(x + 0.12, topo * (1.36 - 0.075 * k), rot, color=cor, fontsize=9.5)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("TIR do fundo [% a.a.]")
    prob = (s["tir"] < P["tir_alvo"]).mean() * 100
    _fecha(fig, "g06_monte_carlo.png",
           f"Execução e prazo incertos: TIR mediana de {br(np.median(s['tir']) * 100, 1)}% e {br(prob, 0)}% dos cenários abaixo de 20%",
           f"{P['n_cenarios']:,} cenários".replace(",", ".") + " · execução ~ Beta(4, 2), média 67% · atraso 0/1/2 anos (50/35/15%) · "
           "múltiplo entre o bear e o bull do modelo",
           "Fonte: recálculo em Python deste repositório; as premissas da simulação são desta análise, não do deck (ver Tese.md, seção 10).")

    # g07 Advent
    a_anos, a_mults = ref["grade_advent_anos"], ref["grade_advent_multiplos"]
    g = np.array([[R.retorno_advent(m, R.fluxos_advent_recusa(m, a, x))["tir"] for x in a_mults] for a in a_anos])
    aceita = R.retorno_advent(m, R.fluxos_advent_aceita(m))["tir"]
    fig, ax = plt.subplots(figsize=(11, 5.6))
    fig.subplots_adjust(top=0.8, bottom=0.13, left=0.08, right=0.98)
    ax.imshow(g - aceita, cmap=LinearSegmentedColormap.from_list("adv", [AZUL_ESCURO, AZUL, "#f7c873"]), vmin=-0.07, vmax=0.03, aspect="auto")
    for i in range(len(a_anos)):
        for j in range(len(a_mults)):
            acima = g[i, j] > aceita
            ax.text(j, i, br(g[i, j] * 100, 1), ha="center", va="center", fontsize=9.5,
                    fontweight="bold" if acima else "normal", color=FUNDO if acima else "white")
    ax.set_xticks(range(len(a_mults)), [f"{br(x, 1)}x" for x in a_mults])
    ax.set_yticks(range(len(a_anos)), a_anos)
    ax.set_xlabel("EV/EBITDA em que a Advent venderia sozinha")
    ax.set_ylabel("Ano da venda")
    _fecha(fig, "g07_advent.png", f"Recusar só vence aceitar ({br(aceita * 100, 1)}%) se a Advent vender sozinha a 9,4x ou mais",
           "TIR da Advent desde 2022 se recusar a proposta e vender os 25% depois, sem as teses [% a.a.] · em amarelo, acima da proposta")

    # g08 EBITDA standalone e incremental por tese
    anos_e = list(range(2022, 2033))
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    fig.subplots_adjust(top=0.8, bottom=0.12, left=0.06, right=0.98)
    sa = np.array([m.ebitda_sa[a] / 1000 for a in anos_e])
    ax.bar(anos_e, sa, color=AZUL_ESCURO, edgecolor=AZUL, label="Standalone")
    base = sa.copy()
    for t, cor in zip(TESES, (AZUL, AZUL_CLARO, CIANO)):
        inc = np.array([m.delta_ebitda[t].get(a, 0.0) / 1000 for a in anos_e])
        ax.bar(anos_e, inc, bottom=base, color=cor, label=f"Tese {t}")
        base += inc
    for a, v in zip(anos_e, base):
        ax.text(a, v + 20, br(v, 0), ha="center", fontsize=8.5)
    ax.axvspan(2025.5, 2032.5, color="white", alpha=0.04)
    ax.text(2025.6, base.max() * 1.07, "projeção", fontsize=9, color=AZUL_CLARO)
    ax.set_xticks(anos_e, [f"{a}{'E' if a > 2025 else ''}" for a in anos_e])
    ax.set_ylim(0, base.max() * 1.15)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.legend(frameon=False, ncol=4, loc="upper left")
    e30 = m.ebitda_if[T_] / 1000
    _fecha(fig, "g08_ebitda_teses.png", f"As teses levam o EBITDA de 2030E a R$ {br(e30, 0)} mi, 1,8x o de 2026E",
           "EBITDA consolidado da Tigre: Modelo Standalone e incremental de cada tese [R$ mi nominais]")

    # g09 economia do corte de preço
    pl = m.planilha
    mg = float(pl.v("Ganho de Share Brasil", "E54"))
    cortes = np.linspace(0.01, 0.10, 100)
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    fig.subplots_adjust(top=0.8, bottom=0.13, left=0.07, right=0.98)
    for marg, cor, ls in ((mg - 0.1, AZUL, "--"), (mg, CIANO, "-"), (mg + 0.1, AZUL_CLARO, "--")):
        ax.plot(cortes * 100, [T.breakeven_corte_preco(c_, marg) * 100 for c_ in cortes], color=cor, ls=ls, lw=2,
                label=f"margem de contribuição {br(marg * 100, 1)}%")
    pontos = [(6, float(pl.v("Ganho de Share Brasil", "E29")) * 100, "Premissa do caso base: −6% de preço, +50% de volume", "white"),
              (5, float(pl.v("Ganho de Share Brasil", "E11")) * 100, "Supreme (Índia): −5%, +18,5%", "#f7c873"),
              (6, T.breakeven_corte_preco(0.06, mg) * 100, f"Breakeven no corte de 6%: +{br(T.breakeven_corte_preco(0.06, mg) * 100, 1)}%", CIANO)]
    for (x, y, rot, cor), desloc in zip(pontos, ((10, 6), (10, 6), (14, -18))):
        ax.scatter([x], [y], s=70, color=cor, zorder=5)
        ax.annotate(rot, (x, y), xytext=desloc, textcoords="offset points", color=cor, fontsize=9.5)
    ax.set_xlabel("Corte de preço em saneamento e incorporadoras [%]")
    ax.set_ylabel("Ganho de volume para manter o lucro bruto [%]")
    ax.set_ylim(0, 56)
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    _fecha(fig, "g09_corte_preco.png", "O corte de 6% se paga com +12,8% de volume; a premissa usa +50%, quase 4x o necessário",
           "Breakeven do corte de preço da Tese Brasil: volume = corte ÷ (margem − corte) · a premissa de volume é o risco a diligenciar")


if __name__ == "__main__":
    IMG.mkdir(parents=True, exist_ok=True)
    if "--sem-slides" not in sys.argv:
        slides()
    figuras()
