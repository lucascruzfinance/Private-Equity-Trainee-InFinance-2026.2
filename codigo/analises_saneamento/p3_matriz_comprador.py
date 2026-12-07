"""P3 (Fase 29) - onde a Tigre tem direito de ganhar: matriz UF x comprador, com peso declarado, teste de sensibilidade do ranking ao
peso, contas-alvo e ondas. Tudo [est]: vai em tabela, nunca em grafico.

Linhas = os 20 compradores do P2 (dados/p2_funding_uf.csv). Criterios (nota 1 a 5):
 1 volume      kt de PVC 2026-2033 no cenario base (dados/demanda_tubo_uf_ano.csv), escala log entre o menor e o maior
 2 funding     certeza do dinheiro e credito do comprador (P2 §2 e §6; nota com o porque na coluna 'porque_funding')
 3 acesso      privado que pode fazer contrato-quadro = 5; estatal com portal proprio = 3; pregao municipal pulverizado = 2;
               concessao ainda nao leiloada = 2
 4 direito     distancia ponderada da fabrica da Tigre (dados/p3_distancias_uf.csv) - 1 se a Amanco Wavin esta >= 150 km mais
               perto; +1 se a Tigre tem >= 5% do valor das compras publicas da UF (dados/licitacoes_saneamento_sse.csv)
 5 margem      frete da Tigre em % do preco liquido (R$ 1,00/t.km x km / R$ 9,14 por kg): <= 2% = 5; <= 3,5% = 4; <= 5% = 3; <= 6,5% = 2
 6 relogio     anos de demanda de expansao: ano de chegada da coleta e tratamento (P1, dados/p1_relogio_2033.csv, limitado a 2040)
               menos 2026; ate 3 anos = 2; 4-8 = 3; 9-13 = 4; >= 14 = 5
Pesos-base: 30/20/15/15/10/10. Sensibilidade: pesos iguais; volume 50%; sem volume; acesso + funding 60%.
Saidas: dados/p3_matriz_uf_comprador.csv e dados/p3_matriz_sensibilidade.csv. Uso: python -I p3_matriz_comprador.py"""
import csv, math, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

D = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
CRIT = ["volume", "funding", "acesso", "direito", "margem", "relogio"]
PESOS = {"base": [.30, .20, .15, .15, .10, .10], "iguais": [1 / 6] * 6, "volume_50": [.50, .15, .10, .10, .075, .075],
         "sem_volume": [0, .30, .20, .20, .15, .15], "acesso_funding_60": [.15, .30, .30, .10, .075, .075]}
PRECO_LIQ_KG = 9.14

# (nota funding, porque, nota acesso, como compra) por prefixo do nome do comprador no P2
QUALI = {
    "Sabesp": (5, "DL/EBITDA 2,4x; caixa R$ 17,4 bi; backlog > R$ 40 bi até 2029", 5, "privada desde 2024; homologação técnica (NTS) e compra corporativa"),
    "Universaliza SP": (2, "leilão previsto no 2S26, adiado para depois da eleição; R$ 29 bi na concessão", 2, "concessão ainda não leiloada; antes dela, EPC por lote"),
    "municipais e privadas fora da Sabesp": (3, "SINISA 2024: R$ 1,33 bi/ano; caixa municipal", 2, "pregão (Lei 14.133) e SPEs privadas pequenas"),
    "Águas do Rio": (2, "Aegea: dívida bruta R$ 63,5 bi, corte de R$ 0,5 bi/ano de capex em 2026-27; 5,8x no ativo", 5, "privada; portal AE Fornecedores; testa importar tubo"),
    "Iguá Rio": (2, "~7,5x DL/EBITDA (S&P 2026E); pleitos de reequilíbrio", 5, "privada"),
    "Rio+": (3, "R$ 333,7 mm/ano; Vinci 40%", 5, "privada"),
    "Cedae": (3, "R$ 5 bi até 2029 no Novo Guandu; estatal de produção", 3, "estatal (Lei 13.303), portal próprio; adução e grande diâmetro"),
    "Prolagos, BRK Macaé, autarquias": (3, "SINISA 2024", 3, "misto: privadas pequenas e pregão"),
    "Copasa": (4, "privatizada em 16/06/2026 (Equatorial); 2,8x; plano refeito", 4, "privada recente; regras de compra em transição"),
    "autarquias e privadas municipais (DMAE Uberlândia": (3, "SINISA 2024: ~R$ 0,3 bi/ano", 2, "pregão"),
    "Cesan": (3, "R$ 1,7 bi até 2029; estatal", 3, "estatal, portal próprio"),
    "PPPs de esgoto da Cesan": (3, "PPP 2025 de R$ 6,7 bi em 25 anos", 4, "privadas (GS Inima, Acciona, Aegea)"),
    "SAAEs e BRK Cachoeiro": (2, "pequenos", 2, "pregão"),
    "Sanepar": (5, "1,0x; 65% capital próprio; plano 2026-30 de R$ 13,1 bi", 3, "estatal listada, portal próprio e licitação"),
    "Paranaguá (Iguá) e autarquias": (3, "SINISA 2024", 3, "misto"),
    "Casan": (2, "dívida R$ 2,1 bi; ~R$ 600 mm/ano; sem plano de universalização", 3, "estatal, portal próprio"),
    "Águas de Joinville, SAMAEs": (3, "CAJ: R$ 801 mm até 2028 com BID", 2, "pregão municipal; CAJ é empresa pública"),
    "Corsan": (3, "Aegea alavancada; 1,5x no ativo; aditivos com metas de 2033", 5, "privada (Aegea)"),
    "DMAE Porto Alegre": (2, "leilão previsto no 1S27; R$ 3,2 bi para universalizar o esgoto", 2, "concessão ainda não leiloada"),
    "autarquias e privadas municipais (BRK Uruguaiana": (2, "SINISA 2024: ~R$ 0,2 bi/ano", 2, "pregão"),
}


def quali(nome):
    for k, v in QUALI.items():
        if nome.startswith(k):
            return v
    raise KeyError(nome)


def main():
    kt = defaultdict(float)
    kt_ano = defaultdict(float)
    for r in csv.DictReader(open(D / "demanda_tubo_uf_ano.csv", encoding="utf-8")):
        if r["cenario"] == "base" and r["material"] == "PVC" and int(r["ano"]) <= 2033:
            kt[(r["uf"], r["comprador"])] += float(r["kt"])
            if int(r["ano"]) == 2030:
                kt_ano[(r["uf"], r["comprador"])] += float(r["kt"])
    dist = {x["uf"]: x for x in csv.DictReader(open(D / "p3_distancias_uf.csv", encoding="utf-8"))}
    rel = {}
    for x in csv.DictReader(open(D / "p1_relogio_2033.csv", encoding="utf-8")):
        if x["indicador"] in ("coleta_e_tratamento", "coleta_tratamento", "coleta e tratamento") or "trat" in x["indicador"]:
            rel[x["uf"]] = x
    lic_v, lic_t = defaultdict(float), defaultdict(float)
    for r in csv.DictReader(open(D / "licitacoes_saneamento_sse.csv", encoding="utf-8")):
        if r["uf"] in UFS:
            lic_v[r["uf"]] += float(r["valor_total_est"])
            if r["marca"] == "Tigre":
                lic_t[r["uf"]] += float(r["valor_total_est"])
    vmin, vmax = min(kt.values()), max(kt.values())
    linhas = []
    for (uf, comp), v in kt.items():
        nf, pf, na, como = quali(comp)
        nv = 1 + 4 * (math.log(v) - math.log(vmin)) / (math.log(vmax) - math.log(vmin))
        d = dist[uf]
        km = float(d["km_tigre_pop"])
        nd = 5 if km <= 200 else 4 if km <= 350 else 3 if km <= 500 else 2 if km <= 650 else 1
        if float(d["km_amanco_pop"]) <= km - 150:
            nd -= 1
        share = lic_t[uf] / lic_v[uf] * 100 if lic_v[uf] else 0
        if share >= 5 and lic_v[uf] >= 2e6:   # so conta UF com amostra de pelo menos R$ 2 mi
            nd += 1
        nd = max(1, min(5, nd))
        frete_pct = km * 1.0 / (PRECO_LIQ_KG * 1000) * 100
        nm = 5 if frete_pct <= 2 else 4 if frete_pct <= 3.5 else 3 if frete_pct <= 5 else 2 if frete_pct <= 6.5 else 1
        rx = rel.get(uf, {})
        try:
            ano = min(float(rx.get("ano_chegada_max") or 2100), 2040)
        except ValueError:
            ano = 2040
        anos = ano - 2026
        nr = 2 if anos <= 3 else 3 if anos <= 8 else 4 if anos <= 13 else 5
        notas = [nv, nf, na, nd, nm, nr]
        lin = {"uf": uf, "comprador": comp, "kt_pvc_2026_2033": round(v, 1), "kt_pvc_2030": round(kt_ano[(uf, comp)], 2),
               "nota_volume": round(nv, 2), "nota_funding": nf, "nota_acesso": na, "nota_direito": nd, "nota_margem": nm, "nota_relogio": nr,
               "km_tigre": km, "km_amanco": float(d["km_amanco_pop"]), "frete_pct_preco": round(frete_pct, 1),
               "tigre_pct_valor_compras_publicas_uf": round(share, 1), "ano_chegada_ct_max": ano,
               "porque_funding": pf, "como_compra": como}
        for nome, p in PESOS.items():
            lin[f"score_{nome}"] = round(sum(a * b for a, b in zip(notas, p)), 3)
        linhas.append(lin)
    for nome in PESOS:
        for i, l in enumerate(sorted(linhas, key=lambda x: -x[f"score_{nome}"])):
            l[f"rank_{nome}"] = i + 1
    for l in linhas:
        rs = [l[f"rank_{n}"] for n in PESOS]
        l["rank_min"], l["rank_max"] = min(rs), max(rs)
    linhas.sort(key=lambda x: x["rank_base"])
    tot = sum(l["kt_pvc_2026_2033"] for l in linhas)
    acum = 0
    for l in linhas:
        acum += l["kt_pvc_2026_2033"]
        l["pct_kt"] = round(l["kt_pvc_2026_2033"] / tot * 100, 1)
        l["pct_kt_acumulado"] = round(acum / tot * 100, 1)
        alvo = l["rank_base"] <= 12 and l["rank_max"] <= 15
        l["conta_alvo"] = "sim" if alvo else "não"
    # ondas: 1 (2027) = funding >= 4, ou privada (acesso 5) com funding >= 3 e obra em curso; 2 (2028-2029) = privada alavancada
    # (depende de reequilibrio) ou concessao a leiloar; canal = conta-alvo pulverizada em pregao (distribuidor tecnico, sem equipe
    # dedicada); 3 (2030+) = estatal sem plano ou de grande diametro
    for l in linhas:
        if l["conta_alvo"] != "sim":
            l["onda"] = "fora (oportunista, via distribuidor)"
        elif l["nota_funding"] >= 4 or (l["nota_acesso"] == 5 and l["nota_funding"] >= 3):
            l["onda"] = "1 (2027)"
        elif l["nota_acesso"] == 5 or l["comprador"].startswith(("Universaliza", "DMAE")):
            l["onda"] = "2 (2028–2029)"
        elif l["nota_acesso"] == 2:
            l["onda"] = "canal (distribuidor técnico)"
        else:
            l["onda"] = "3 (2030+)"
    campos = list(linhas[0].keys())
    with open(D / "p3_matriz_uf_comprador.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)
    sens = [{"cenario_pesos": n, "pesos_volume_funding_acesso_direito_margem_relogio": "/".join(f"{x:.2f}" for x in p),
             "top5": " · ".join(f"{l['uf']} {l['comprador'][:22]}" for l in sorted(linhas, key=lambda x: -x[f"score_{n}"])[:5]),
             "contas_alvo_base_no_top12": sum(1 for l in linhas if l["conta_alvo"] == "sim" and l[f"rank_{n}"] <= 12)} for n, p in PESOS.items()]
    with open(D / "p3_matriz_sensibilidade.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sens[0].keys()))
        w.writeheader()
        w.writerows(sens)
    for l in linhas:
        print(l["rank_base"], l["uf"], l["comprador"][:40], l["kt_pvc_2026_2033"], l["pct_kt_acumulado"], [l[f"nota_{c}"] for c in CRIT],
              l["score_base"], f"{l['rank_min']}-{l['rank_max']}", l["conta_alvo"], l["onda"])
    for s in sens:
        print(s)
    alvo_kt = sum(l["kt_pvc_2026_2033"] for l in linhas if l["conta_alvo"] == "sim")
    print("contas-alvo:", sum(1 for l in linhas if l["conta_alvo"] == "sim"), "kt", round(alvo_kt), "de", round(tot), round(alvo_kt / tot * 100, 1), "%")


if __name__ == "__main__":
    main()
