"""P4 (Fase 29) - quatro mapas municipais do Sul e Sudeste, so com dado publicado, na mesma moldura do mapa de esgoto do P1:
 1 p4_mapa_sem_agua_sse.png         % de domicilios sem ligacao a rede geral de agua (Censo 2022, SIDRA 6803)
 2 p4_mapa_sem_coleta_sse.png       % de domicilios sem rede geral/pluvial nem fossa ligada a rede (Censo 2022, SIDRA 6805)
 3 p4_mapa_sem_tratamento_sse.png   % de domicilios SEM coleta e tratamento de esgoto (100 - IES0007, SINISA 2024; municipio sem
                                    prestador de esgoto = 0% atendido)
 4 p4_mapa_tratamento_agua_sse.png  % do volume de agua produzido que passa por ETA (GTA1002 / GTA1001, SINISA 2024); o resto e so
                                    desinfeccao (tipico de poco) - nao e falta de agua tratada, e tipo de tratamento
Saida tambem: dados/p4_cobertura_municipios.csv e o resumo por UF em dados/p4_cobertura_uf.csv. Uso: python -I p4_mapas_cobertura.py"""
import csv, glob, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mapas"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, coropleta_municipios, desenha_uf_contorno  # noqa: E402
from p1_mapas_sse import plantas  # noqa: E402

B = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
CORES = {"Tigre": "#c8102e", "Amanco Wavin": "#1f4e9c", "Krona": "#2e7d32"}


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def tecnica_agua():
    import openpyxl
    a = glob.glob(str(B / "fontes/sinisa_ref2024/agua/**/*Base Municipal/*Técnica*.xlsx"), recursive=True)[0]
    wb = openpyxl.load_workbook(a, read_only=True, data_only=True)
    cods, out = None, {}
    for r in wb.worksheets[0].iter_rows(values_only=True):
        if cods is None:
            if r and r[0] == "cod_IBGE":
                cods = [str(c) if c is not None else "" for c in r]
            continue
        if not r or r[0] is None:
            continue
        d = dict(zip(cods, r))
        if d.get("UF") in UFS:
            out[str(d["cod_IBGE"])[:7]] = {k: fnum(d.get(k)) for k in ("GTA1001", "GTA1002", "GTA1003", "GTA1009")}
    return out


def desenha(val, cmap, titulo, sub, cb_rot, fonte, nome, plt, vmax=100):
    import matplotlib.cm as cm
    import matplotlib.colors as mcolors
    fig, ax = plt.subplots(figsize=(9, 9))
    norm = mcolors.Normalize(vmin=0, vmax=vmax)
    coropleta_municipios(ax, val, cmap, norm)
    desenha_uf_contorno(ax)
    vistos = set()
    for g, cid, la, lo in plantas():
        if g not in CORES or cid.strip() == "Blumenau":
            continue
        ax.scatter(lo, la, c=CORES[g], s=80 if g == "Tigre" else 45, marker="s" if g == "Tigre" else "o", edgecolors="white", linewidths=0.8,
                   zorder=6, label=g if g not in vistos else None)
        vistos.add(g)
        ax.annotate(cid, (lo, la), xytext=(4, 3), textcoords="offset points", fontsize=7, color=CORES[g], zorder=7)
    ax.set_xlim(-58.5, -38.5)
    ax.set_ylim(-34, -14)
    ax.set_aspect(1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    fig.suptitle(titulo, fontsize=12, y=0.97, x=0.12, ha="left")
    ax.set_title(sub, fontsize=8.5, loc="left", color="#333", pad=6)
    cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax, shrink=0.45, pad=0.01)
    cb.set_label(cb_rot, fontsize=8)
    fig.text(0.01, 0.02, fonte, fontsize=6.5, color="#555", wrap=True)
    out = B / "mapas" / nome
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("[PNG]", out)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    censo = {x["cod_ibge"]: x for x in csv.DictReader(open(B / "dados/p1_municipios_gap.csv", encoding="utf-8"))}
    sinisa = {x["cod_ibge"]: x for x in csv.DictReader(open(B / "dados/p2_municipios_prestadores.csv", encoding="utf-8"))}
    tec = tecnica_agua()
    linhas, uf = [], defaultdict(lambda: defaultdict(float))
    v_ag, v_col, v_trat, v_eta = {}, {}, {}, {}
    for cod, s in sinisa.items():
        c = censo.get(cod)
        u = s["uf"]
        dom = fnum(c["domicilios_2022"]) if c else None
        sem_ag = 100 - fnum(c["pct_agua_rede_geral"]) if c and fnum(c["pct_agua_rede_geral"]) is not None else None
        sem_col = 100 - fnum(c["pct_rede_mais_fossa_ligada"]) if c and fnum(c["pct_rede_mais_fossa_ligada"]) is not None else None
        ies7 = fnum(s.get("IES0007"))
        if ies7 is None and not (s.get("esg_prestador") or "").strip():
            ies7 = 0.0                                    # sem prestador de esgoto: ninguem atendido
        sem_trat = 100 - ies7 if ies7 is not None else None
        t = tec.get(cod, {})
        prod = (t.get("GTA1001") or 0)
        eta = 100 * (t.get("GTA1002") or 0) / prod if prod > 0 else None
        if eta is not None:
            eta = min(eta, 100.0)
        for dic, v in ((v_ag, sem_ag), (v_col, sem_col), (v_trat, sem_trat), (v_eta, eta)):
            if v is not None:
                dic[cod] = v
        linhas.append({"cod_ibge": cod, "municipio": s["municipio"], "uf": u, "domicilios_2022": dom, "pct_sem_rede_agua_censo22": sem_ag,
                       "pct_sem_coleta_censo22": sem_col, "pct_sem_coleta_e_tratamento_sinisa24": sem_trat, "pct_agua_tratada_em_eta_sinisa24": eta})
        if dom:
            if sem_ag is not None:
                uf[u]["dom_sem_agua"] += dom * sem_ag / 100
            if sem_col is not None:
                uf[u]["dom_sem_coleta"] += dom * sem_col / 100
            if sem_trat is not None:
                uf[u]["dom_sem_trat"] += dom * sem_trat / 100
                uf[u]["dom_trat_base"] += dom
            uf[u]["dom"] += dom
        if prod > 0:
            uf[u]["prod"] += prod
            uf[u]["eta"] += min(t.get("GTA1002") or 0, prod)
    with open(B / "dados/p4_cobertura_municipios.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    res = []
    for u in UFS:
        d = uf[u]
        res.append({"uf": u, "domicilios_2022_mil": round(d["dom"] / 1e3, 0), "dom_sem_rede_agua_mil": round(d["dom_sem_agua"] / 1e3, 0),
                    "dom_sem_coleta_mil": round(d["dom_sem_coleta"] / 1e3, 0), "dom_sem_coleta_e_tratamento_mil": round(d["dom_sem_trat"] / 1e3, 0),
                    "pct_agua_produzida_em_eta": round(100 * d["eta"] / d["prod"], 1) if d["prod"] else None})
    tot = {k: sum(r[k] for r in res) for k in res[0] if k not in ("uf", "pct_agua_produzida_em_eta")}
    tot["uf"] = "7 UF"
    tot["pct_agua_produzida_em_eta"] = round(100 * sum(uf[u]["eta"] for u in UFS) / sum(uf[u]["prod"] for u in UFS), 1)
    res.append(tot)
    with open(B / "dados/p4_cobertura_uf.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(res[0].keys()))
        w.writeheader()
        w.writerows(res)
    for r in res:
        print(r)
    R = {r["uf"]: r for r in res}

    fm = lambda x: f"{x:,.0f}".replace(",", ".")  # noqa: E731

    def top(k):
        o = sorted((r for r in res if r["uf"] != "7 UF"), key=lambda x: -x[k])
        return f"{o[0]['uf']} ({fm(o[0][k])} mil) e {o[1]['uf']} ({fm(o[1][k])} mil)", (o[0][k] + o[1][k]) / R["7 UF"][k] * 100

    fc = ("Fonte: IBGE, Censo 2022, Resultados do Universo, SIDRA {t}, via API (acesso 14/10/2026). Fábricas: possivel_ma/dados/fabricas.csv. "
          "Municípios das 7 UF; o resto do Brasil em branco.")
    desenha(v_ag, "Blues", "Domicílios sem ligação à rede geral de água por município, Sul e Sudeste [% dos domicílios, Censo 2022]",
            f"{fm(R['7 UF']['dom_sem_rede_agua_mil'])} mil domicílios sem rede geral de água; {top('dom_sem_rede_agua_mil')[0]} somam "
            f"{top('dom_sem_rede_agua_mil')[1]:.0f}%. Rede de água é diâmetro pequeno (DN 50–100): pouco PVC por domicílio",
            "% de domicílios sem ligação à rede geral de água", fc.format(t="6803 (forma de abastecimento de água)"), "p4_mapa_sem_agua_sse.png", plt)
    desenha(v_col, "YlOrBr", "Domicílios sem rede de esgoto por município, Sul e Sudeste [% dos domicílios, Censo 2022]",
            f"{fm(R['7 UF']['dom_sem_coleta_mil'])} mil domicílios sem rede de esgoto; {top('dom_sem_coleta_mil')[0]} lideram, mas SC tem a maior "
            "fração: 46% dos domicílios",
            "% de domicílios sem rede geral/pluvial nem fossa ligada à rede", fc.format(t="6805 (tipo de esgotamento sanitário); 'rede geral ou pluvial' "
            "inclui galeria pluvial e superestima a coleta"), "p4_mapa_sem_coleta_sse.png", plt)
    desenha(v_trat, "OrRd", "Domicílios sem coleta e tratamento de esgoto por município, Sul e Sudeste [% dos domicílios, SINISA 2024]",
            f"{fm(R['7 UF']['dom_sem_coleta_e_tratamento_mil'])} mil domicílios sem coleta e tratamento (% do SINISA × domicílios do Censo); "
            f"{top('dom_sem_coleta_e_tratamento_mil')[0]} lideram. Tratar é ETE e interceptor: menos PVC por real",
            "% de domicílios sem coleta e tratamento (100 − IES0007)",
            "Fonte: SINISA 2025 (ano de referência 2024), base municipal, indicador IES0007 (atendimento dos domicílios totais com coleta e tratamento), "
            "Ministério das Cidades; município sem prestador de esgoto = 0% atendido; sem dado = em branco. Domicílios: Censo 2022.",
            "p4_mapa_sem_tratamento_sse.png", plt)
    desenha(v_eta, "Greens", "Água produzida que passa por estação de tratamento (ETA) por município, Sul e Sudeste [% do volume, SINISA 2024]",
            f"Nas 7 UF, {R['7 UF']['pct_agua_produzida_em_eta']:.1f}".replace(".", ",") + "% da água produzida passa por ETA; o resto é só desinfecção "
            "(poço). Não é falta de água tratada: é captação subterrânea",
            "% do volume produzido tratado em ETA (GTA1002 ÷ GTA1001)",
            "Fonte: SINISA 2025 (ano de referência 2024), base municipal, informações de gestão técnica de água: GTA1001 (volume produzido) e GTA1002 "
            "(volume tratado em ETAs); município que importa água tratada e não produz fica em branco.", "p4_mapa_tratamento_agua_sse.png", plt)


if __name__ == "__main__":
    main()
