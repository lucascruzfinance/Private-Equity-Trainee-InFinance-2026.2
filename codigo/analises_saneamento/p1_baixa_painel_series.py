"""P1 (Fase 29) - baixa as series anuais 2010-2024 por UF do Painel Saneamento Brasil (Instituto Trata Brasil,
a partir do SNIS/SINISA) e grava CSV longo. Fonte publica; o JSON do grafico de cada pagina 'evolucao' e lido como dado.
Uso: python -I p1_baixa_painel_series.py"""
import csv, json, re, sys, time, urllib.request, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

OUT = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados/painel_trata_brasil_uf_2010_2024.csv"
UFS = {"SP": 35, "RJ": 33, "MG": 31, "ES": 32, "PR": 41, "SC": 42, "RS": 43}
IND = ["POP", "POP_SNIS", "MORADIA", "POP_COM_AG", "POP_SEM_AG", "POP_COM_ES", "POP_SEM_ES", "POP_URB_SEM_ES",
       "VOL_ES_AG", "VOL_ES_COL", "VOL_ES_TRATA", "IN_PERDA", "EXTENS_AG", "EXTENS_ES", "EXTENS_AG_VAR",
       "EXTENS_ES_VAR", "INV_TOT_CTE", "INV_PREST_CTE", "INV_MUN_CTE", "INV_EST_CTE", "INV_PC_CTE"]
URL = "https://www.painelsaneamento.org.br/localidade/evolucao?id={id}&L%5Bi%5D={ind}"


def baixa(uid, ind):
    req = urllib.request.Request(URL.format(id=uid, ind=ind), headers={"User-Agent": "Mozilla/5.0 (pesquisa academica)"})
    h = urllib.request.urlopen(req, timeout=90).read().decode("utf-8", "ignore")
    out = []
    for m in re.finditer(r'<script type="text/json">(.*?)</script>', h, re.S):
        try:
            j = json.loads(m.group(1))
        except ValueError:
            continue
        cats = j.get("xAxis", {}).get("categories") or []
        unid = (j.get("yAxis", {}).get("title") or {}).get("text", "")
        for s in j.get("series", []):
            if len(s.get("data", [])) == len(cats):
                out += [(j.get("title", {}).get("text", ""), s["name"], unid, c, v) for c, v in zip(cats, s["data"])]
    return out


def main():
    hoje = datetime.date.today().isoformat()
    linhas = []
    for uf, uid in UFS.items():
        for ind in IND:
            try:
                for t, nome, unid, ano, v in baixa(uid, ind):
                    linhas.append([uf, uid, ind, t, nome, unid, ano, v, URL.format(id=uid, ind=ind), hoje])
            except Exception as e:  # registra e segue
                print("falhou", uf, ind, e)
            time.sleep(0.5)
        print(uf, "ok", len(linhas))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["uf", "id_painel", "indicador", "titulo", "serie", "unidade", "ano", "valor", "url", "acesso"])
        w.writerows(linhas)
    print(OUT, len(linhas))


if __name__ == "__main__":
    main()
