"""Fase 29 - conferencia da aba Saneamento_SSE contra o motor (p1_relogio_2033.py) e regressao das outras abas.

1. Bloco E (relogio): ritmo por SLOPE, ano linear e ritmo necessario do Excel = CSV do motor (tolerancia 0,01 p.p. / 0,1 ano).
2. Bloco F (gap fisico): pessoas a ganhar, ligacoes e km do Excel = CSV do motor (tolerancia 0,5%).
3. Regressao: todas as celulas das abas antigas iguais as do backup antes da F29; numero de graficos preservado.
4. Numeros citados no P1_marco_passado_e_relogio_2033.md (linha 'CONFERE:') batem com o CSV.
Uso: python -I f29_confere_saneamento.py  -> imprime confere/diverge e sai com codigo 1 se houver divergencia."""
import csv, json, re, sys, zipfile
from pathlib import Path
import openpyxl

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
D = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados"
XL = RAIZ / "Excel_Trainee_Tigre.xlsx"
BK = RAIZ / "_arquivo/backups_excel/2026-10-14_f29/Excel_Trainee_Tigre_antes_F29_P1.xlsx"
MAPA = RAIZ / "_arquivo/tmp_f29_saneamento/mapa_linhas.json"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
falhas, ok = [], 0


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def confere(rotulo, a, b, tol, rel=False):
    global ok
    if a is None or b is None:
        if a == b or (isinstance(a, str) and b is None):
            ok += 1
            return
        falhas.append(f"{rotulo}: excel={a} motor={b}")
        return
    d = abs(a - b) / max(abs(b), 1e-9) if rel else abs(a - b)
    if d <= tol:
        ok += 1
    else:
        falhas.append(f"{rotulo}: excel={a} motor={b}")


def main():
    m = json.load(open(MAPA, encoding="utf-8"))
    wb = openpyxl.load_workbook(XL, data_only=True)
    ws = wb["Saneamento_SSE"]
    # 1. relogio
    for x in csv.DictReader(open(D / "p1_relogio_2033.csv", encoding="utf-8")):
        r = m["LE"][f"{x['uf']}|{x['indicador']}"]
        rot = f"E {x['uf']} {x['indicador']}"
        confere(rot + " ritmo12", f(ws[f"D{r}"].value), f(x["ritmo_pp_ano_2012_2022"]), 0.01)
        confere(rot + " ritmo17", f(ws[f"E{r}"].value), f(x["ritmo_pp_ano_2017_2022"]), 0.01)
        confere(rot + " necessario", f(ws[f"J{r}"].value), f(x["ritmo_necessario_pp_ano"]), 0.01)
        xl_lin = ws[f"F{r}"].value
        mo_lin = f(x["ano_linear_2012_2022"])
        if xl_lin == ">2100" and mo_lin is None:
            globals()["ok"] += 1
        else:
            confere(rot + " ano linear", f(xl_lin), mo_lin, 0.1)
    # 2. gap fisico
    g = {x["uf"]: x for x in csv.DictReader(open(D / "p1_gap_fisico.csv", encoding="utf-8"))}
    pares = [("gag", "pessoas_a_ganhar_agua_ate_2033"), ("gcol", "pessoas_a_ganhar_coleta_ate_2033"),
             ("gct", "pessoas_a_ganhar_coleta_e_tratamento_ate_2033"), ("lga", "ligacoes_novas_agua_est"),
             ("lge", "ligacoes_novas_esgoto_est"), ("kma", "km_rede_nova_agua_est"), ("kme", "km_rede_nova_esgoto_est")]
    for chave, campo in pares:
        r = m["LF"][chave]
        for j, uf in enumerate(UFS):
            confere(f"F {chave} {uf}", f(ws.cell(r, 2 + j).value), f(g[uf][campo]), 0.005 if f(g[uf][campo]) else 1, rel=bool(f(g[uf][campo])))
    # 3. regressao das outras abas
    bk = openpyxl.load_workbook(BK, data_only=False)
    wf = openpyxl.load_workbook(XL, data_only=False)
    n_cel = 0
    for nome in bk.sheetnames:
        a, b = bk[nome], wf[nome]
        for row in a.iter_rows():
            for c in row:
                if c.value is not None:
                    n_cel += 1
                    if b[c.coordinate].value != c.value:
                        falhas.append(f"regressao {nome}!{c.coordinate}: antes={c.value!r} depois={b[c.coordinate].value!r}")
    extras = set(wf.sheetnames) - set(bk.sheetnames)
    graf = lambda p: sum(1 for n in zipfile.ZipFile(p).namelist() if re.match(r"xl/(drawings/)?charts/chart\d+\.xml", n))  # noqa: E731
    gb, ga = graf(BK), graf(XL)
    if gb != ga:
        falhas.append(f"graficos: antes={gb} depois={ga}")
    print(f"regressao: {n_cel} celulas de {len(bk.sheetnames)} abas antigas; abas novas: {sorted(extras)}; graficos {gb}->{ga}")
    # 2b. P2: matriz (bloco L) e componentes (bloco I) do Excel contra o motor
    if "LL" in m:
        mat = {x["uf"]: x for x in csv.DictReader(open(D / "p2_matriz_uf.csv", encoding="utf-8"))}
        for uf, r in m["LL"].items():
            confere(f"L indice {uf}", f(ws[f"L{r}"].value), f(mat[uf]["indice_cobertura_funding"]), 0.01, rel=True)
            confere(f"L dinheiro baixo {uf}", f(ws[f"G{r}"].value), f(mat[uf]["dinheiro_planejado_rs_bi_baixo"]), 0.06)
            confere(f"L dinheiro alto {uf}", f(ws[f"H{r}"].value), f(mat[uf]["dinheiro_planejado_rs_bi_alto"]), 0.06)
        comp = {x["uf"]: x for x in csv.DictReader(open(D / "p2_investimento_componentes_uf.csv", encoding="utf-8"))}
        for uf, r in m["LI"].items():
            confere(f"I rede {uf}", f(ws[f"M{r}"].value), f(comp[uf]["pct_rede_no_classificado"]), 0.06)
    # 2c. P3: blocos M, N, Q e R contra o motor (p3_*.py)
    if "LN" in m:
        par = json.load(open(D / "p3_parametros.json", encoding="utf-8"))
        confere("M intensidade", f(ws[f"B{m['LM']['int']}"].value), par["intensidade_kt_por_rs_bi_2024"]["base"], 0.002, rel=True)
        confere("M preço líquido", f(ws[f"B{m['LM']['pl']}"].value), par["rs_kg_liquido_sse"], 0.002, rel=True)
        tot = {}
        for x in csv.DictReader(open(D / "demanda_tubo_uf_ano.csv", encoding="utf-8")):
            if x["material"] == "PVC" and x["cenario"] == "base" and int(x["ano"]) <= 2033:
                tot[x["uf"]] = tot.get(x["uf"], 0.0) + float(x["kt"])
        for uf in UFS:
            confere(f"N {uf} 2026-33", f(ws[f"L{m['LN'][uf]}"].value), tot[uf], 0.002, rel=True)
        confere("N 7 UF base 2026-33", f(ws[f"L{m['LN']['tot_base']}"].value), par["kt_7uf_base_2026_2033"], 0.003, rel=True)
        for x in csv.DictReader(open(D / "p3_matriz_uf_comprador.csv", encoding="utf-8")):
            confere(f"Q score {x['uf']} {x['comprador'][:20]}", f(ws[f"L{m['LQ'][x['uf'] + '|' + x['comprador']]}"].value), float(x["score_base"]), 0.002)
        rg = json.load(open(D / "p3_regua_slide20.json", encoding="utf-8"))
        confere("R margem de contribuição", f(ws[f"B{m['LR']['cm']}"].value), rg["parametros"]["cm_v3_pct"], 0.12)
        for v in rg["variantes"]:
            confere(f"R VPL {v['variante']}", f(ws[f"H{m['LR'][v['variante']]}"].value), v["vpl_16_8"], 0.05)
        v0 = next(v for v in rg["variantes"] if v["variante"] == "V0")
        confere("R V0 reproduz o slide 20 (VPL 5,4)", v0["vpl_16_8"], 5.4, 0.05)
    # 2d. P4: bloco S contra p4_alavancas.json
    if "LS" in m:
        a4 = json.load(open(D / "p4_alavancas.json", encoding="utf-8"))
        for x in a4["alavancas"]:
            if x.get("vpl_16_8") is not None:
                confere(f"S VPL {x['alavanca']}", f(ws[f"G{m['LS'][x['alavanca']]}"].value), x["vpl_16_8"], 0.05)
        rg0 = next(x for x in a4["alavancas"] if x["alavanca"] == "régua")
        confere("S régua = slide 20", rg0["vpl_16_8"], 5.4, 0.05)
    # 4. numeros citados nos documentos (marcadores <!-- CONFERE: arq|chave|campo|valor -->)
    fontes_doc = {"gap": "p1_gap_fisico.csv", "rel": "p1_relogio_2033.csv", "prest": "p2_prestadores_uf.csv",
                  "comp": "p2_investimento_componentes_uf.csv", "mat": "p2_matriz_uf.csv",
                  "rec": "p3_reconciliacao_uf.csv", "dist": "p3_distancias_uf.csv", "alav": "p4_alavancas.csv"}
    pasta = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste"
    for doc in (pasta / "P1_marco_passado_e_relogio_2033.md", pasta / "P2_operadoras_planos_e_funding.md",
                pasta / "P3_demanda_de_tubo_e_direito_de_ganhar.md", pasta / "F29_tese_saneamento_sul_sudeste.md"):
        if not doc.exists():
            continue
        for linha in doc.read_text(encoding="utf-8").splitlines():
            mm = re.match(r"<!-- CONFERE: (\w+)\|([^|]+)\|([\w_]+)\|([\d.\-]+) -->", linha.strip())
            if not mm:
                continue
            arq, chave, campo, val = mm.groups()
            partes = chave.split(":")  # rel|UF:indicador ; prest|UF:servico:grupo
            uf = partes[0]
            linhas = [x for x in csv.DictReader(open(D / fontes_doc[arq], encoding="utf-8")) if x.get("uf", x.get("alavanca")) == uf]
            if arq == "rel" and len(partes) > 1:
                linhas = [x for x in linhas if x.get("indicador") == partes[1]]
            if arq == "prest":
                linhas = [x for x in linhas if x["servico"] == partes[1] and x["grupo"] == partes[2]]
            v = next((f(x[campo]) for x in linhas if campo in x and x[campo] != ""), None)
            confere(f"doc {doc.stem[:3]} {chave} {campo}", float(val), v, 0.006, rel=True)
    print(f"confere: {ok} · diverge: {len(falhas)}")
    for x in falhas[:40]:
        print("  DIVERGE", x)
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
