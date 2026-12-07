# -*- coding: utf-8 -*-
"""
P13 · P1 (04/10/2026) — Krona Participações S.A.: demonstrações publicadas em jornal, 2020–2025.

O que faz:
1. Guarda, publicação por publicação, os números do quadro CONSOLIDADO (BP, DRE, DFC, DMPL e Nota 2), transcritos da
   camada de texto do PDF e conferidos na imagem a 200 dpi (recortes em tmp do scratchpad).
2. Confere por script que cada número existe, no formato publicado ("1.895.571.840" ou "(1.179.654.598)"), no texto do
   PDF citado.
3. Monta a série 2020–2025 pela regra "vale a apresentação mais recente" (o comparativo do ano seguinte), com as
   exceções documentadas, e registra o original × reapresentado.
4. Fecha as identidades contábeis (ativo = passivo + PL; DRE soma; DFC soma e o caixa rola; DMPL = PL do BP).
5. Grava 01_entregas/entrega_3/guidance/dados/p13_krona.json (insumo do patch _patch_p13a_krona.py).

Uso: python codigo/coleta_e_extracao/p13_extrai_krona.py
Fonte: pasta Krona/ (arquivos-fonte; só leitura).
"""
import json
import os
import re
import sys

import pymupdf

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))  # raiz do repo (P2, 08/10/2026)
PASTA = os.path.join(RAIZ, "04_concorrentes", "krona")
SAIDA = os.path.join(RAIZ, "01_entregas/entrega_3/guidance", "dados", "p13_krona.json")

# publicação → arquivo, data e página do jornal, parecer
PUB = {
    2021: dict(arq="kronaparticipacoessa_ano2021.pdf", jornal="A Notícia, 16/04/2022, p.3",
               parecer="Martinelli Auditores, sem ressalvas, 04/02/2022"),
    "2021r": dict(arq="kronaparticipacoessa_ano2021_republicacao.pdf", jornal="A Notícia, 30/04/2022, p.4",
                  parecer="idem (republicação)"),
    2022: dict(arq="kronaparticipacoes_ano2022.pdf", jornal="A Notícia, 29/04/2023, p.2 (página dividida com Unimed SC e Starke Securitizadora)",
               parecer="Martinelli Auditores, sem ressalvas, 20/02/2023"),
    2023: dict(arq="kronaparticipacoes_ano2023.pdf", jornal="A Notícia, 27/04/2024, p.6",
               parecer="Martinelli Auditores, sem ressalvas, 20/03/2024"),
    2024: dict(arq="kronaparticipacoes_ano2024.pdf", jornal="A Notícia, 26/04/2025, p.4 (página dividida com a Portonave)",
               parecer="Martinelli Auditores, sem ressalvas, 20/03/2025"),
    2025: dict(arq="kronaparticipacoessa07655523_31122025.pdf", jornal="A Notícia, 25/04/2026, p.2 (DF + notas)",
               parecer="Martinelli Auditores, parecer de 11/03/2026 (a publicação NÃO diz 'sem ressalvas')"),
}

# Quadro e linha publicados de cada chave (para o mapa de rastreio)
LINHA = {
    "ac": ("BP", "CIRCULANTE (ativo)"), "anc": ("BP", "NÃO CIRCULANTE (ativo)"),
    "rlp": ("BP", "Realizável a Longo Prazo"), "du": ("BP", "Ativo de Direito de Uso"),
    "inv": ("BP", "Investimentos"), "imob": ("BP", "Imobilizado"), "intg": ("BP", "Intangível"),
    "at": ("BP", "TOTAL DO ATIVO"), "pc": ("BP", "CIRCULANTE (passivo)"), "pnc": ("BP", "NÃO CIRCULANTE (passivo)"),
    "pl": ("BP", "PATRIMÔNIO LÍQUIDO"), "plc": ("BP", "Atribuído aos acionistas da controladora"),
    "plm": ("BP", "Atribuído aos acionistas minoritários"),
    "rl": ("DRE", "Receita Operacional Líquida"), "cpv": ("DRE", "(-) Custos do Produtos Vendidos"),
    "lb": ("DRE", "Lucro Bruto"), "dop": ("DRE", "Despesas Operacionais"), "eq": ("DRE", "Equivalência Patrimonial"),
    "ebit": ("DRE", "Lucro Antes do Resultado Financeiro"), "rf": ("DRE", "Resultado Financeiro"),
    "lair": ("DRE", "Lucro Antes dos Tributos"), "ir": ("DRE", "IR e CS Correntes e Diferidos"),
    "preaq": ("DRE", "Resultado das empresas investidas antes da aquisição"),
    "ll": ("DRE", "Lucro Líquido do Exercício"), "llm": ("DRE", "Participação dos Minoritários"),
    "llc": ("DRE", "Participação da Controladora"),
    "f_ll": ("DFC", "Lucro Líquido do Exercício"), "f_aj": ("DFC", "Ajustes relativos ao resultado"),
    "f_lla": ("DFC", "Lucro Líquido Ajustado do Exercício"), "f_var": ("DFC", "Variações nos Ativos e Passivos"),
    "f_op": ("DFC", "Caixa Líquido das Atividades Operacionais"), "f_inv": ("DFC", "Caixa Líquido das Atividades Investimento"),
    "f_fin": ("DFC", "Caixa Líquido das Atividades Financiamento"), "f_dcx": ("DFC", "Aumento (diminuição) de Caixa e Equivalentes"),
    "f_ini": ("DFC", "Caixa e Equivalentes no Início do Exercício"), "f_fim": ("DFC", "Caixa e Equivalentes no Final do Exercício"),
    "fc_fin": ("DFC — Controladora", "Caixa Líquido das Atividades Financiamento (holding)"),
    "n_mi": ("Nota 2", "Mercado Interno"), "n_me": ("Nota 2", "Mercado Externo"),
    "n_rb": ("Nota 2", "Receita Operacional Bruta"), "n_imp": ("Nota 2", "(-) Impostos s/ Venda e Devoluções"),
    "n_rl": ("Nota 2", "Receita de Vendas"),
    "m_cap": ("DMPL", "Capital Social"), "m_sub": ("DMPL", "Reserva de Subvenção"), "m_ret": ("DMPL", "Reserva de Retenção"),
    "m_aap": ("DMPL", "Ajuste de Avaliação Patrimonial"), "m_plc": ("DMPL", "Patrimônio Líquido Total (controladora)"),
    "m_min": ("DMPL", "Participação dos não controladores"), "m_pl": ("DMPL", "Patrimônio Líquido Total"),
}

# Valores publicados (R$), consolidado: chave → (ano da publicação, ano anterior/comparativo)
D = {
    2021: {
        "ac": (754219778, 610474197), "anc": (484529981, 354492402), "rlp": (12227079, 11349246),
        "du": (3660713, 0), "inv": (0, 0), "imob": (466223944, 341071938), "intg": (2418245, 2071217),
        "at": (1238749759, 964966599), "pc": (441060469, 333837120), "pnc": (448582095, 335342823),
        "pl": (349107195, 295786656), "plc": (349106979, 295786640), "plm": (216, 16),
        "rl": (1517013265, 859432913), "cpv": (-1073717916, -582784481), "lb": (443295349, 276648433),
        "dop": (-317000021, -164916517), "eq": (0, 0), "ebit": (126295327, 111731916), "rf": (-37897639, -14082748),
        "lair": (88397688, 97649168), "ir": (-15604897, -26510202), "preaq": (0, 0), "ll": (72792790, 71138966),
        "llm": (200, 5), "llc": (72792590, 71138960),
        "f_ll": (72792790, 71138966), "f_aj": (58481162, 41116434), "f_lla": (131273953, 112255400),
        "f_var": (-86233730, -170358544), "f_op": (45040223, -58103144), "f_inv": (-136774790, -41700848),
        "f_fin": (71756918, 185359786), "f_dcx": (-19977650, 85555794), "f_ini": (109967928, 24412134),
        "f_fim": (89990279, 109967928), "fc_fin": (-19472252, -11511178),
        "n_mi": (1925409310, 1082240574), "n_me": (28534477, 15251529), "n_rb": (1953943787, 1097492103),
        "n_imp": (-436930522, -238059189), "n_rl": (1517013265, 859432913),
    },
    2022: {
        "ac": (500211808, 754219778), "anc": (663176933, 484529981), "rlp": (141638553, 12227079),
        "du": (0, 0), "inv": (3073177, 3660713), "imob": (516460321, 466223944), "intg": (2004882, 2418245),
        "at": (1163388741, 1238749759), "pc": (360456673, 441060469), "pnc": (449662182, 448582095),
        "pl": (353269886, 349107195), "plc": (353269851, 349106979), "plm": (35, 216),
        "rl": (1506992195, 1517013265), "cpv": (-1057364012, -1073717916), "lb": (449628183, 443295349),
        "dop": (-332786931, -317000021), "eq": (0, 0), "ebit": (116841252, 126295328), "rf": (-74511876, -37897639),
        "lair": (42329376, 88397689), "ir": (-2974787, -15604897), "preaq": (0, 0), "ll": (39354589, 72792790),
        "llm": (-181, 200), "llc": (39354770, 72792590),
        # DFC 2022 como publicada em 2023: NÃO fecha (o caixa operacional repete o lucro ajustado e investimento e
        # financiamento vêm zerados) — a série usa o comparativo da publicação de 2024 (DF 2023)
        "f_ll": (39354589, 72792790), "f_aj": (100585944, 58481163), "f_lla": (139940533, 131273953),
        "f_var": (0, -86233730), "f_op": (139940533, 45040223), "f_inv": (0, -136774790),
        "f_fin": (0, 71756918), "f_dcx": (139940533, -19977650), "f_ini": (89990279, 109967928),
        "f_fim": (57419517, 89990279), "fc_fin": (-35191898, -19472252),
        "n_mi": (1923551322, 1925409310), "n_me": (14357766, 28534477), "n_rb": (1937909088, 1953943787),
        "n_imp": (-430916892, -436950522), "n_rl": (1506992196, 1517013265),
    },
    2023: {
        "ac": (595999787, 500212765), "anc": (885072406, 663176933), "rlp": (98657331, 141638553),
        "du": (0, 0), "inv": (172902340, 3073177), "imob": (610466507, 516460321), "intg": (3046228, 2004882),
        "at": (1481072193, 1163389698), "pc": (505206298, 360457630), "pnc": (621242758, 449662182),
        "pl": (354623137, 353269886), "plc": (354623939, 353269851), "plm": (-802, 35),
        "rl": (1658344017, 1506992195), "cpv": (-1011444535, -1057364012), "lb": (646899482, 449628183),
        "dop": (-484025014, -332786931), "eq": (0, 0), "ebit": (162874468, 116841252), "rf": (-75149404, -74511876),
        "lair": (87725064, 42329376), "ir": (-13584893, -2974787), "preaq": (-19629677, 0), "ll": (54510494, 39354589),
        "llm": (-837, -181), "llc": (54511331, 39354770),
        "f_ll": (54510494, 39354589), "f_aj": (135974908, 100585944), "f_lla": (190485402, 139940533),
        "f_var": (49656840, -33313735), "f_op": (240142242, 106626798), "f_inv": (-270553847, -73934326),
        "f_fin": (31045857, -65263234), "f_dcx": (634252, -32570762), "f_ini": (57419517, 89990279),
        "f_fim": (58053769, 57419517), "fc_fin": (-53157243, -35191898),
        "n_mi": (2100336744, 1923551322), "n_me": (23124971, 14357766), "n_rb": (2123461714, 1937909088),
        "n_imp": (-465117697, -430916892), "n_rl": (1658344017, 1506992195),
    },
    2024: {
        "ac": (685587967, 595999787), "anc": (934848111, 885072406), "rlp": (75199016, 98657331),
        "du": (0, 0), "inv": (15116857, 19543288), "imob": (688797071, 610466507), "intg": (155735167, 156405280),
        "at": (1620436078, 1481072193), "pc": (534800343, 505206297), "pnc": (722395915, 621242759),
        "pl": (363239820, 354623137), "plc": (363241961, 354623939), "plm": (-2141, -802),
        "rl": (1637815094, 1658344017), "cpv": (-1016377149, -1011444535), "lb": (621437945, 646899482),
        "dop": (-478607450, -484025014), "eq": (0, 0), "ebit": (142830495, 162874468), "rf": (-122779965, -75149404),
        "lair": (20050530, 87725064), "ir": (-6926384, -13584893), "preaq": (1919759, -19629677),
        "ll": (15043905, 54510494), "llm": (-1097, -837), "llc": (15045002, 54511331),
        "f_ll": (15043905, 54510494), "f_aj": (161816716, 135974908), "f_lla": (176860621, 190485402),
        "f_var": (-111553207, 49656840), "f_op": (65307414, 240142242), "f_inv": (-117111555, -270553847),
        "f_fin": (69990278, 31045857), "f_dcx": (18186137, 634252), "f_ini": (58053769, 57419517),
        "f_fim": (76239906, 58053769), "fc_fin": (-6426981, -53157243),
        "n_mi": (2055471950, 2100336744), "n_me": (29593662, 23124970), "n_rb": (2085065612, 2123461714),
        "n_imp": (-447250518, -465117697), "n_rl": (1637815094, 1658344017),
    },
    2025: {
        "ac": (763569972, 685587967), "anc": (959746577, 934848111), "rlp": (41680624, 75199016),
        "du": (0, 0), "inv": (11110452, 15116857), "imob": (750190154, 688797071), "intg": (156765347, 155735167),
        "at": (1723316549, 1620436078), "pc": (613569173, 534800343), "pnc": (686551890, 722395915),
        "pl": (423195486, 363239820), "plc": (423197381, 363241961), "plm": (-1895, -2141),
        "rl": (1895571840, 1637815094), "cpv": (-1179654598, -1016377149), "lb": (715917242, 621437945),
        "dop": (-537302394, -478607450), "eq": (4112496, 0), "ebit": (182727344, 142830495), "rf": (-90998222, -122779965),
        # a publicação de 2025 soma o resultado pré-aquisição de 2024 (+1.919.759) ao IR: −6.926.384 + 1.919.759
        "lair": (91729122, 20050530), "ir": (-10445538, -5006625), "preaq": (0, 0),
        "ll": (81283584, 15043905), "llm": (237, -1097), "llc": (81283347, 15045002),
        "f_ll": (81283584, 15043905), "f_aj": (165829077, 161816716), "f_lla": (247112661, 176860621),
        "f_var": (-116683986, -111553207), "f_op": (130428675, 65307414), "f_inv": (-104057247, -117111555),
        "f_fin": (-31373369, 69990278), "f_dcx": (-5001941, 18186137), "f_ini": (76239906, 58053769),
        "f_fim": (71237965, 76239906), "fc_fin": (-20633876, -6426981),
        "n_mi": (2372642136, 2055471950), "n_me": (30326600, 29593662), "n_rb": (2402968736, 2085065612),
        "n_imp": (-507396896, -447250518), "n_rl": (1895571840, 1637815094),
    },
}
# DMPL (saldo em 31/dez; a publicação de 2025 traz 2021–2025, a de 2021 traz 2019–2021)
DMPL = {  # ano: (capital, subvenção, retenção, AAP, PL controladora, não controladores, PL total), publicação
    2019: ((1500000, 14833753, 203504215, 16307118, 236145087, 11, 236145098), 2021),
    2020: ((1500000, 17041702, 261449571, 15795368, 295786640, 16, 295786656), 2021),
    2021: ((1500000, 18970472, 313385471, 15251036, 349106978, 216, 349107194), 2025),
    2022: ((1500000, 21945126, 315070605, 14754120, 353269851, 35, 353269886), 2025),
    2023: ((1500000, 21945126, 316921609, 14257204, 354623939, -802, 354623137), 2025),
    2024: ((1500000, 21945126, 326081403, 13715432, 363241960, -2141, 363239820), 2025),
    2025: ((1500000, 42794563, 365565978, 13336840, 423197381, -1895, 423195486), 2025),
}


def fmt(v):
    s = f"{abs(v):,}".replace(",", ".")
    return f"({s})" if v < 0 else s


def texto(arq):
    t = pymupdf.open(os.path.join(PASTA, arq))[0].get_text()
    return re.sub(r"\s+", " ", t)


falhas = []
TXT = {k: texto(v["arq"]) for k, v in PUB.items()}

# 1) cada número existe no PDF citado (zero e "-" não se procuram)
n_ok = 0
for pub, linhas in D.items():
    t = TXT[pub]
    for k, (a, b) in linhas.items():
        for v in (a, b):
            if v in (0,):
                continue
            alvos = [fmt(v)]
            if v < 0:
                alvos.append("-" + fmt(-v))          # minoritários negativos às vezes saem "-2.141"
                alvos.append(fmt(v)[:-1] + " ")     # 2020, Nota 2 de 2021: o jornal esqueceu o ")" em "(238.059.189"
            if abs(v) < 1000:
                alvos.append(str(abs(v)))
            if any(x in t for x in alvos):
                n_ok += 1
            else:
                falhas.append(f"pub {pub} {k}: {fmt(v)} não encontrado no texto de {PUB[pub]['arq']}")
for ano, (vals, pub) in DMPL.items():
    for v in vals:
        if not any(x in TXT[pub] for x in (fmt(v), "-" + fmt(-v) if v < 0 else fmt(v), str(abs(v)))):
            falhas.append(f"DMPL {ano}: {fmt(v)} não encontrado em {PUB[pub]['arq']}")
        else:
            n_ok += 1
# republicação = original (texto do quadro da Krona idêntico)
ini_o = TXT[2021].find("BALANÇO PATRIMONIAL")
ini_r = TXT["2021r"].find("BALANÇO PATRIMONIAL")
fim_o = TXT[2021].find("Receita de Vendas 1.517")
fim_r = TXT["2021r"].find("Receita de Vendas 1.517")
republicacao_identica = TXT[2021][ini_o:fim_o] == TXT["2021r"][ini_r:fim_r]

# 2) série: vale a apresentação mais recente (comparativo do ano seguinte), com exceções documentadas
serie, origem, reap = {}, {}, []
for ano in range(2020, 2026):
    serie[ano], origem[ano] = {}, {}
    for k in LINHA:
        if k.startswith("m_"):
            continue
        if ano == 2025:
            v, pub, pos = D[2025][k][0], 2025, "ano"
        else:
            pub = ano + 1
            v, pos = D[pub][k][1], "comparativo"
            # exceções: (a) Nota 2 de 2021 — o comparativo de 2022 tem erro de digitação nos impostos;
            # (b) IR e resultado pré-aquisição de 2024 — a publicação de 2025 agrega as duas linhas (mesma soma)
            if (ano == 2021 and k.startswith("n_")) or (ano == 2024 and k in ("ir", "preaq")):
                v, pub, pos = D[ano][k][0], ano, "ano (exceção)"
            if ano >= 2021 and D[ano][k][0] != v:
                reap.append(dict(ano=ano, chave=k, linha=LINHA[k][1], quadro=LINHA[k][0],
                                 original=D[ano][k][0], pub_original=ano, vigente=v, pub_vigente=pub))
        serie[ano][k], origem[ano][k] = v, f"{PUB[pub]['arq']} · {pos}"

# 3) identidades contábeis
def chk(nome, ano, dif, tol=2):
    if abs(dif) > tol:
        falhas.append(f"{ano} {nome}: diferença {dif:,}")
for ano, s in serie.items():
    chk("AC + ANC − AT", ano, s["ac"] + s["anc"] - s["at"])
    chk("ANC − componentes", ano, s["anc"] - (s["rlp"] + s["du"] + s["inv"] + s["imob"] + s["intg"]))
    chk("AT − (PC + PNC + PL)", ano, s["at"] - (s["pc"] + s["pnc"] + s["pl"]))
    chk("PL − controladora − minoritários", ano, s["pl"] - s["plc"] - s["plm"])
    chk("RL + CPV − LB", ano, s["rl"] + s["cpv"] - s["lb"])
    chk("LB + desp + eq − EBIT", ano, s["lb"] + s["dop"] + s["eq"] - s["ebit"])
    chk("EBIT + RF − LAIR", ano, s["ebit"] + s["rf"] - s["lair"])
    chk("LAIR + IR + pré-aq − LL", ano, s["lair"] + s["ir"] + s["preaq"] - s["ll"])
    chk("LL − controladora − minoritários", ano, s["ll"] - s["llc"] - s["llm"])
    chk("DFC: LL ajustado", ano, s["f_ll"] + s["f_aj"] - s["f_lla"])
    chk("DFC: operacional", ano, s["f_lla"] + s["f_var"] - s["f_op"])
    chk("DFC: op + inv + fin − Δcaixa", ano, s["f_op"] + s["f_inv"] + s["f_fin"] - s["f_dcx"])
    chk("DFC: início + Δ − fim", ano, s["f_ini"] + s["f_dcx"] - s["f_fim"])
    chk("DFC: LL = DRE", ano, s["f_ll"] - s["ll"])
    chk("Nota 2: bruta − impostos − líquida", ano, s["n_rb"] + s["n_imp"] - s["n_rl"])
    chk("Nota 2: líquida − DRE", ano, s["n_rl"] - s["rl"])
    chk("Nota 2: interno + externo − bruta", ano, s["n_mi"] + s["n_me"] - s["n_rb"])
    if ano in DMPL:
        chk("DMPL − BP (PL controladora)", ano, DMPL[ano][0][4] - s["plc"])
        chk("DMPL − BP (PL total)", ano, DMPL[ano][0][6] - s["pl"])
for ano in range(2021, 2026):
    chk("caixa final do ano anterior − caixa inicial", ano, serie[ano - 1]["f_fim"] - serie[ano]["f_ini"])
# a DFC de 2022 como publicada em 2023 (registrada, não usada)
dfc22 = D[2022]
dfc22_fecha = dfc22["f_ini"][0] + dfc22["f_dcx"][0] - dfc22["f_fim"][0]

os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
json.dump(dict(pub=PUB, linha=LINHA, publicado={str(k): v for k, v in D.items()},
               dmpl={str(k): v for k, v in DMPL.items()},
               serie={str(a): s for a, s in serie.items()}, origem={str(a): o for a, o in origem.items()},
               reapresentacoes=reap, republicacao_2021_identica=republicacao_identica,
               dfc_2022_publicada_diferenca_caixa=dfc22_fecha),
          open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"números conferidos no texto dos PDFs: {n_ok}")
print(f"republicação de 2021 idêntica ao original (quadro da Krona): {republicacao_identica}")
print(f"DFC 2022 publicada em 2023: caixa inicial + variação − caixa final = {dfc22_fecha:,} (não fecha → usar comparativo)")
print(f"reapresentações (original ≠ vigente): {len(reap)}")
for x in reap:
    print(f"  {x['ano']} {x['quadro']:<5} {x['linha']:<45} original {x['original']:>16,} (pub {x['pub_original']}) → vigente {x['vigente']:>16,} (pub {x['pub_vigente']})")
print(f"FALHAS: {len(falhas)}")
for f in falhas:
    print("  ", f)
sys.exit(1 if falhas else 0)
