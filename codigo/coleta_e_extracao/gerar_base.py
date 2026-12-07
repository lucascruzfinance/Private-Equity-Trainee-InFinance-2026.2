#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gerar_base.py — gera a base de dados unica do 06_dados/base_trainee/.

FONTE DE VERDADE: os dados estao INLINE neste script (versionado, reproduzivel).
Rodar este script (sem argumentos) escreve, em 06_dados/base_trainee/:
  - csv/<bloco>.csv        (um por bloco; espelho de leitura rapida)
  - BASE_DADOS_TRAINEE.xlsx (uma sheet por topico, layout A1='Ano'/'Categoria')
  - roda a validacao e imprime o relatorio
  - gera 2 graficos de teste em <scratch>/ (se --charts <dir>)

Layout de cada bloco (regra do autor):
  linha 1: cabecalho  (A='Ano' ou 'Categoria'; B.. = series)
  linhas de dados     (1 casa decimal, como numero; celula vazia p/ ano sem dado)
  1 linha vazia
  Fonte / Base / Nota (uma entrada por coluna, alinhada a serie)
Blocos multiplos por sheet: separados por 3 linhas vazias; blocos apos o 1o levam
titulo em A, negrito, '>> <nome> (<unidade>, <periodo>)'.
"""
import os, csv, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                    # 06_dados/base_trainee/
CSVDIR = os.path.join(ROOT, "csv")
XLSX = os.path.join(ROOT, "BASE_DADOS_TRAINEE.xlsx")

# ----------------------------------------------------------------------------
# CATALOGO DE FONTES (ids usados nos blocos; espelhado em FONTES.md)
# ----------------------------------------------------------------------------
FONTES = {
    "tigre_dfp", "tigre_consolidado", "dados_tigre", "krona_balanco", "ibpvc",
    "abcon", "trata_brasil", "fjp", "cbic", "secovi_sp", "bcb", "fgv", "ana", "abramat",
    "anamaco", "abiplast", "picplast_maxiquim", "orbia", "relatorio_reservado", "brazil_journal", "bloomberg_linea",
    "calculo_analista",
}

# ----------------------------------------------------------------------------
# BLOCOS (dados). x = ano (int) ou categoria (str); None = celula vazia.
# fonte/base/nota: uma entrada por SERIE (colunas B..), alinhadas a 'series'.
# ----------------------------------------------------------------------------
BLOCKS = [
 # ---------------- Tigre DRE ----------------
 dict(id="tigre_dre", sheet="tigre_dre", title=None, unit="R$ mm", period="2021-2025",
   xh="Ano", series=["ROL","Lucro bruto","EBITDA","EBITDA aj.","Lucro liq."],
   rows=[[2021,5653.7,1989.2,994.0,None,569.2],
         [2022,5880.8,2351.0,1051.3,None,612.4],
         [2023,4899.7,1794.2,529.3,None,272.5],
         [2024,4823.2,1857.9,579.0,614.2,-186.0],
         [2025,4928.5,2059.0,818.4,819.5,192.5]],
   fonte=["[tigre_consolidado]"]*5,
   base=["consolidado auditado, R$ mm"]*5,
   nota=["","","EBITDA 2023 c/ ajuste","aj. adotado desde 3T24 (CVM 156)","2024 = prejuizo de reestruturacao"]),

 # ---------------- Tigre margens ----------------
 dict(id="tigre_margens", sheet="tigre_margens", title=None, unit="%", period="2021-2025",
   xh="Ano", series=["Margem bruta","Margem EBITDA","Margem EBITDA aj.","Margem liq."],
   rows=[[2021,35.2,17.6,None,10.1],
         [2022,40.0,17.9,None,10.4],
         [2023,36.6,10.8,None,5.6],
         [2024,38.5,12.0,13.0,None],
         [2025,41.8,16.6,17.0,3.9]],
   fonte=["[calculo_analista]","[tigre_consolidado]","[tigre_consolidado]","[calculo_analista]"],
   base=["% da ROL","% da ROL","% da ROL","% da ROL"],
   nota=["margem bruta = lucro bruto / ROL","","","margem liq = LL / ROL; 2024 n/m (prejuizo)"]),

 # ---------------- Tigre balanco / divida ----------------
 dict(id="tigre_divida", sheet="tigre_balanco", title=None, unit="R$ mm; x", period="2024-2T26",
   xh="Ano", series=["Divida bruta","Caixa+aplic","Divida liquida","DL/EBITDA"],
   rows=[[2024,2049.3,548.5,1501.0,2.59],
         [2025,1476.2,542.7,997.8,1.22]],
   fonte=["[tigre_consolidado]"]*4,
   base=["R$ mm","R$ mm","R$ mm","x (sobre EBITDA)"],
   nota=["","","DL reportada != bruta-caixa por ~64 (provavel arrendamento/IFRS16) - conferir","FY; em 2T26 = 0,96x (ver dados_tigre)"]),

 # ---------------- Tigre volume ----------------
 dict(id="tigre_volume", sheet="tigre_volume_preco", title=None, unit="kt", period="2021-2025",
   xh="Ano", series=["Volume"],
   rows=[[2021,300.8],[2022,None],[2023,None],[2024,285.2],[2025,246.0]],
   fonte=["[tigre_consolidado]"],
   base=["mil toneladas, consolidado"],
   nota=["2022/2023 nao legiveis no consolidado (vazio, nao plotar como firme)"]),

 dict(id="tigre_receita_regiao", sheet="tigre_volume_preco",
   title=">> tigre_receita_regiao (% da receita, 2025)", unit="%", period="2025",
   xh="Categoria", series=["% da receita"],
   rows=[["Brasil",60.0],["LATAM",26.0],["EUA",12.0],["Outros",2.0]],
   fonte=["[dados_tigre]"],
   base=["% da receita liquida consolidada, 2025"],
   nota=["unico corte de receita divulgado (geografia)"]),

 # ---------------- Tigre custos ----------------
 dict(id="tigre_custos", sheet="tigre_custos", title=None, unit="%", period="2025",
   xh="Categoria", series=["% da receita","% do CPV"],
   rows=[["Resina (materia-prima)",43.5,75.0]],
   fonte=["[tigre_dfp]","[tigre_dfp]"],
   base=["Nota 25 da DFP 2025","Nota 25 da DFP 2025"],
   nota=["o driver de margem; o '59%' do deck da Entrega 1 e erro","abertura completa por natureza/funcao na DFP Nota 25"]),

 # ---------------- Concorrentes: margem comparada ----------------
 dict(id="margem_bruta_comparada", sheet="concorrentes", title=None, unit="%", period="2021-2025",
   xh="Ano", series=["Tigre","Amanco","Krona"],
   rows=[[2021,35.2,None,None],
         [2022,40.0,None,29.8],
         [2023,36.6,None,39.0],
         [2024,38.5,None,37.9],
         [2025,41.8,None,37.8]],
   fonte=["[tigre_consolidado]","[calculo_analista]","[krona_balanco]"],
   base=["margem bruta % consolidado","sem serie publica","margem bruta % consolidado"],
   nota=["","Amanco/Orbia nao divulga Brasil isolado (privada)","balanco publicado em jornal"]),

 dict(id="concorrentes_perfil", sheet="concorrentes",
   title=">> concorrentes_perfil (R$ mm / %, atual)", unit="R$ mm; %", period="2024-2025",
   xh="Categoria", series=["Receita","Margem bruta","Share estrita [est]"],
   rows=[["Tigre",4928.5,41.8,42.5],
         ["Krona",1895.6,37.8,None],
         ["Amanco/Orbia (Brasil)",None,None,None],
         ["Aliaxis (Brasil)",None,None,7.0]],
   fonte=["[tigre_consolidado]","[tigre_consolidado]","[relatorio_reservado]"],
   base=["R$ mm 2025","% 2025","% [est] - NAO PLOTAR"],
   nota=["","","share e estimativa; Amanco-BR nao divulgado; Aliaxis teto ~7%"]),

 # ---------------- Krona demonstracoes ----------------
 dict(id="krona_dre", sheet="krona_demonstracoes", title=None, unit="R$ mm", period="2022-2025",
   xh="Ano", series=["ROL","Lucro bruto","EBIT","Lucro liq."],
   rows=[[2022,1507.0,449.6,None,39.4],
         [2023,1658.3,646.9,162.9,54.5],
         [2024,1637.8,621.4,142.8,15.0],
         [2025,1895.6,715.9,182.7,81.3]],
   fonte=["[krona_balanco]"]*4,
   base=["consolidado, R$ mm (balanco publicado A Noticia)"]*4,
   nota=["","","EBIT 2022 ilegivel na extracao (vazio)","conferido por script; balanco 2025 fecha"]),

 dict(id="krona_indicadores", sheet="krona_demonstracoes",
   title=">> krona_indicadores (%, 2022-2025)", unit="%", period="2022-2025",
   xh="Ano", series=["Cresc. receita","Margem bruta","Margem liq.","ROE"],
   rows=[[2022,None,29.8,2.6,11.1],
         [2023,10.0,39.0,3.3,15.4],
         [2024,-1.2,37.9,0.9,4.1],
         [2025,15.7,37.8,4.3,19.2]],
   fonte=["[calculo_analista]"]*4,
   base=["% a/a","% da ROL","% da ROL","LL / PL"],
   nota=["conferido por script (CAGR 2022-25 = 7,9%)","","","vale de 2024 = ciclo setorial"]),

 # ---------------- Setor PVC ----------------
 dict(id="pvc_capacidade_producao_consumo", sheet="setor_pvc", title=None, unit="kt", period="2016-2024",
   xh="Ano", series=["Capacidade","Producao","Consumo aparente","Importacao"],
   rows=[[2016,1009.0,842.0,998.0,291.0],
         [2017,1009.0,853.0,1028.0,302.0],
         [2018,1009.0,793.0,1078.0,338.0],
         [2019,1009.0,652.0,1030.0,410.0],
         [2020,1009.0,686.0,1031.0,391.0],
         [2021,1009.0,684.0,1221.0,571.0],
         [2022,1009.0,722.0,1024.0,330.0],
         [2023,1009.0,739.0,1122.0,403.0],
         [2024,1009.0,712.0,1261.0,554.0]],
   fonte=["[ibpvc]"]*4,
   base=["kt/ano","kt","kt (prod+imp-exp)","kt"],
   nota=["congelada desde 2016","AAGR -2,1%","AAGR +3,0%; consumo (base web) = 1307 em 2024","AAGR +8,4%; ~44% do consumo em 2024"]),

 dict(id="pvc_demanda_segmento", sheet="setor_pvc",
   title=">> pvc_demanda_segmento (kt / %, 2024)", unit="kt; %", period="2024",
   xh="Categoria", series=["Volume","Var. a/a","% do total"],
   rows=[["Construcao civil",807.0,7.0,62.0],
         ["Infraestrutura",133.0,15.3,10.0],
         ["Agropecuario",67.0,-5.0,5.0],
         ["Calcados",65.0,3.0,5.0],
         ["Transportes",55.0,10.0,4.0]],
   fonte=["[ibpvc]"]*3,
   base=["kt","% a/a","% do consumo"],
   nota=["","infra = a que mais cresce; agro = unica em contracao",""]),

 dict(id="pvc_importacao_origem", sheet="setor_pvc",
   title=">> pvc_importacao_origem (kt / %, 2024)", unit="kt; %", period="2024",
   xh="Categoria", series=["Volume","% do total","Var. a/a"],
   rows=[["Colombia",232.4,42.0,19.9],
         ["EUA",123.7,22.0,55.0],
         ["Egito",71.8,13.0,824.9],
         ["Outros",126.1,23.0,None]],
   fonte=["[ibpvc]"]*3,
   base=["kt","% da importacao","% a/a"],
   nota=["","","Egito +824,9% - atipico (dumping/rota?) a investigar"]),

 dict(id="plasticos_resinas_consumidas", sheet="setor_pvc",
   title=">> plasticos_resinas_consumidas (% do consumo, 2024)", unit="%", period="2024",
   xh="Categoria", series=["% do consumo"],
   rows=[["PP",21.0],
         ["PEBDL",16.0],
         ["PVC",15.0],
         ["PEAD",15.0],
         ["Plasticos reciclados",11.0],
         ["PET",7.0],
         ["PEBD",7.0],
         ["PS",5.0],
         ["EPS",3.0]],
   fonte=["[abiplast]"],
   base=["% das principais resinas plasticas consumidas no Brasil, 2024"],
   nota=["PVC e 15% do consumo de resinas; plasticos reciclados sao 11%; nao confundir com tubos/PVC"]),

 dict(id="plasticos_pcr_resina", sheet="setor_pvc",
   title=">> plasticos_pcr_resina (kt, 2024)", unit="kt", period="2024",
   xh="Categoria", series=["PCR"],
   rows=[["PET",397.0],
         ["PEAD",204.0],
         ["PP",179.0],
         ["PEBD/PELBD",152.0],
         ["PS",27.0],
         ["PVC",18.0],
         ["EPS",14.0],
         ["XPS",6.0],
         ["Outros tipos",15.0]],
   fonte=["[picplast_maxiquim]"],
   base=["mil toneladas de resina reciclada pos-consumo (PCR), 2024"],
   nota=["PVC e pequeno no PCR (~18 kt); baixa reciclagem depende de aplicacao/durabilidade/coleta, nao prova ESG generico"]),

 dict(id="plasticos_pcr_destino", sheet="setor_pvc",
   title=">> plasticos_pcr_destino (kt, 2024)", unit="kt", period="2024",
   xh="Categoria", series=["PCR vendido"],
   rows=[["Alimentos e bebidas",167.0],
         ["Higiene, cosmeticos e limpeza",132.0],
         ["Construcao civil e infraestrutura",130.0],
         ["Agroindustria",92.0],
         ["Utilidades domesticas",81.0],
         ["Textil",68.0],
         ["Automotivo",67.0],
         ["Industrial",54.0],
         ["Eletroeletronicos/eletrodomesticos",54.0],
         ["Moveis",50.0],
         ["Descartaveis",40.0],
         ["Brinquedos",11.0],
         ["Calcados",5.0],
         ["Outros",61.0]],
   fonte=["[picplast_maxiquim]"],
   base=["mil toneladas de plasticos PCR comercializados por destino, 2024"],
   nota=["130 kt para construcao/infra sao PCR total, nao PVC nem venda da Tigre"]),

 # ---------------- Saneamento ----------------
 dict(id="san_investimento", sheet="saneamento", title=None, unit="R$ bi", period="2007-2024",
   xh="Ano", series=["Investimento"],
   rows=[[2007,11.0],[2008,13.8],[2009,18.3],[2010,19.6],[2011,17.5],[2012,19.3],
         [2013,19.4],[2014,21.4],[2015,18.0],[2016,17.1],[2017,15.8],[2018,18.2],
         [2019,20.9],[2020,17.4],[2021,20.0],[2022,24.6],[2023,26.8],[2024,29.1]],
   fonte=["[abcon]"],
   base=["R$ bi constantes (deflacionado IPCA)"],
   nota=["necessario ~R$45,1 bi/ano; gap R$454 bi ate 2033 (nao plotado)"]),

 dict(id="san_cobertura", sheet="saneamento",
   title=">> san_cobertura (milhoes de domicilios, 2019-2025)", unit="mi domic.", period="2019-2025",
   xh="Ano", series=["Agua","Esgoto"],
   rows=[[2019,59.7,47.2],[2020,None,None],[2021,None,None],
         [2022,62.1,50.1],[2023,65.3,52.7],[2024,66.7,54.2],[2025,68.3,56.4]],
   fonte=["[abcon]","[abcon]"],
   base=["milhoes de domicilios (PNAD-C)","milhoes de domicilios (PNAD-C)"],
   nota=["2020/2021 sem PNAD (pandemia) - vazio","esgoto cresce mais rapido (+20% vs +14%)"]),

 # ---------------- Construcao civil ----------------
 dict(id="cc_inadequacao_regiao", sheet="construcao_civil", title=None, unit="mi; %", period="2023",
   xh="Categoria", series=["Domicilios inadequados","% da regiao"],
   rows=[["Nordeste",8.71,58.8],["Norte",3.41,76.5]],
   fonte=["[fjp]","[fjp]"],
   base=["milhoes de domicilios","% dos domicilios da regiao"],
   nota=["demais regioes no _RESUMO_inadequacao.md",""]),

 dict(id="cc_pib_brasil_construcao", sheet="construcao_civil",
   title=">> cc_pib_brasil_construcao (% a/a, 2015-2025)", unit="% a/a", period="2015-2025",
   xh="Ano", series=["PIB Brasil","PIB construcao"],
   rows=[[2015,-3.5,-9.0],
         [2016,-3.3,-10.0],
         [2017,1.3,-9.2],
         [2018,1.8,-3.0],
         [2019,1.2,1.9],
         [2020,-3.3,-2.1],
         [2021,4.8,12.6],
         [2022,3.0,6.8],
         [2023,3.2,-0.3],
         [2024,3.4,4.4],
         [2025,2.3,0.5]],
   fonte=["[secovi_sp] [calculo_analista]","[secovi_sp] [calculo_analista]"],
   base=["variacao real anual, IBGE/Secovi-SP, Anuario 2025, pp. 16-18","variacao real anual, IBGE/Secovi-SP, Anuario 2025, pp. 16-18"],
   nota=["serie extraida de grafico e conferida visualmente; usar com locator no resumo individual",
         "2025 realizado substitui projecao anterior de +1,3%; nao usar estimativa antiga como fato fechado"]),

 # ---------------- Agro ----------------
 dict(id="agro_irrigacao", sheet="agro", title=None, unit="milhoes ha", period="Atlas 2a ed.",
   xh="Categoria", series=["Area (Mha)"],
   rows=[["Area irrigada atual",8.2],["Potencial efetivo",16.7],["Potencial total teorico",55.0]],
   fonte=["[ana]"],
   base=["milhoes de hectares (ANA Atlas Irrigacao 2a ed.)"],
   nota=["relatorio Entrega 1 usou 11,2 Mha (recorte ate 2030?) - conferir edicao/recorte"]),

 # ---------------- Macro ----------------
 dict(id="macro_cambio_igpdi", sheet="macro", title=None, unit="% a/a", period="2021-2025",
   xh="Ano", series=["Dolar","IGP-DI"],
   rows=[[2021,7.4,17.7],[2022,-6.5,5.1],[2023,-7.2,-3.3],[2024,27.9,6.9],[2025,-11.1,-1.2]],
   fonte=["[bcb]","[fgv]"],
   base=["variacao % a/a (PTAX fim de ano)","variacao % a/a"],
   nota=["choque de 2024 (+27,9%) encareceu a resina","alivio de 2025"]),

 dict(id="plasticos_producao_industrial_2025", sheet="macro",
   title=">> plasticos_producao_industrial_2025 (% a/a)", unit="% a/a", period="2025",
   xh="Categoria", series=["Var. 2025"],
   rows=[["Transformados plasticos",1.5],
         ["Industria geral",0.6],
         ["Industria de transformacao", -0.2],
         ["Embalagens",0.5],
         ["Laminados",-0.9],
         ["Acessorios para construcao",-1.6]],
   fonte=["[abiplast]"],
   base=["variacao da producao industrial em 2025; Preview Perfil ABIPLAST 2026, p. 2"],
   nota=["dado macro de plasticos; nao confundir com PVC/tubos; expectativas 2026 nao entram como realizado"]),

 # ---------------- Advent (fatos; MOIC/IRR = [est], nao plotar) ----------------
 dict(id="advent_transacao", sheet="advent", title=None, unit="R$ mm; x; %", period="2022-2026",
   xh="Categoria", series=["Valor"],
   rows=[["Aporte de entrada (25%, primario)",1350.0],
         ["Equity value de entrada [est]",5400.0],
         ["EBITDA de entrada 9M21 anualiz. [est]",882.0],
         ["Equity alvo de saida [nao confirmado]",7000.0],
         ["MOIC [est]",1.3],
         ["IRR (% a.a.) [est]",6.5]],
   fonte=["[brazil_journal] [bloomberg_linea] [calculo_analista]"],
   base=["R$ mm (exceto MOIC=x, IRR=%)"],
   nota=["fonte por linha: aporte=[brazil_journal] 18/02/2022 (fato); equity/EBITDA/MOIC/IRR=[calculo_analista] [est]; saida=[bloomberg_linea] [nao confirmado]. So o aporte e fato - o resto e [est] - NAO PLOTAR (ver resumo_advent.md)"]),

 # ---------------- Share e mercado ----------------
 dict(id="mercado_tamanho", sheet="share_e_mercado", title=None, unit="R$ bi", period="2024-2025",
   xh="Categoria", series=["Valor"],
   rows=[["Materiais de construcao (2024)",318.6],
         ["Varejo de material de constr. (2025)",238.9]],
   fonte=["[abramat] [anamaco]"],
   base=["R$ bi"],
   nota=["Materiais=[abramat] 2024 (+4,4% real; -0,5% em 2025); Varejo=[anamaco] 2025 (158 mil lojas; 84% vendido a PF)"]),

 dict(id="plasticos_setores_consumo", sheet="share_e_mercado",
   title=">> plasticos_setores_consumo (% valor, 2023)", unit="%", period="2023",
   xh="Categoria", series=["% valor consumo"],
   rows=[["Construcao civil",28.3],
         ["Alimentos",19.0],
         ["Comercio atacado/varejo",7.9],
         ["Automoveis e autopecas",7.2],
         ["Produtos de metal",5.8],
         ["Maquinas e equipamentos",5.3],
         ["Bebidas",5.1],
         ["Moveis",4.2],
         ["Agricultura",3.2],
         ["Quimicos",2.9],
         ["Perfumaria/higiene/limpeza",2.6],
         ["Papel/celulose/impressao",2.5],
         ["Descartaveis",1.8],
         ["Eletronicos",1.7],
         ["Outros",0.7],
         ["Farmaceutico",0.7],
         ["Texteis e vestuario",0.6],
         ["Outros equip. transporte",0.4]],
   fonte=["[abiplast]"],
   base=["% do valor de consumo de transformados plasticos, 2023"],
   nota=["construcao civil e 28,3% do valor de consumo de plasticos, nao share de tubos/PVC"]),

 dict(id="share_estimado", sheet="share_e_mercado",
   title=">> share_estimado (%, [est] - NAO PLOTAR)", unit="%", period="atual",
   xh="Categoria", series=["Tigre","Amanco","Krona","Fortlev"],
   rows=[["Estrita (tubos PVC pressao)",42.5,None,None,None],
         ["Ampla (todo plastico constr.)",30.0,18.0,19.0,14.0]],
   fonte=["[calculo_analista]"]*4,
   base=["% [est]","% [est]","% [est]","% [est]"],
   nota=["[est] - NAO PLOTAR; Tigre+Amanco >80% na estrita","","",""]),
]

SHEET_ORDER = ["INDICE","tigre_dre","tigre_margens","tigre_balanco","tigre_volume_preco",
   "tigre_custos","concorrentes","krona_demonstracoes","setor_pvc","saneamento",
   "construcao_civil","agro","macro","advent","share_e_mercado"]

SHEET_DESC = {
 "tigre_dre":"DRE consolidada da Tigre","tigre_margens":"Margens da Tigre",
 "tigre_balanco":"Balanco/divida da Tigre","tigre_volume_preco":"Volume e receita por regiao",
 "tigre_custos":"Estrutura de custo (resina)","concorrentes":"Comparativo de concorrentes",
 "krona_demonstracoes":"Krona - demonstracoes 2022-2025","setor_pvc":"Setor de PVC (IBPVC)",
 "saneamento":"Saneamento (ABCON)","construcao_civil":"Construcao civil","agro":"Agro/irrigacao",
 "macro":"Macro (cambio, IGP-DI)","advent":"Transacao Advent","share_e_mercado":"Tamanho e share",
}

# ----------------------------------------------------------------------------
def blocks_of(sheet): return [b for b in BLOCKS if b["sheet"] == sheet]

def write_csvs():
    os.makedirs(CSVDIR, exist_ok=True)
    for b in BLOCKS:
        p = os.path.join(CSVDIR, b["id"] + ".csv")
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow([b["xh"]] + b["series"])
            for r in b["rows"]:
                w.writerow(["" if v is None else v for v in r])
            w.writerow([])
            w.writerow(["Fonte"] + b["fonte"])
            w.writerow(["Base"] + b["base"])
            w.writerow(["Nota"] + b["nota"])
    return len(BLOCKS)

def build_xlsx():
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook()
    meta_fill = PatternFill("solid", fgColor="EEEEEE")
    hdr_font = Font(bold=True)
    title_font = Font(bold=True, color="1F4E79")
    # INDICE
    idx = wb.active; idx.title = "INDICE"
    idx.append(["Sheet","O que tem","Periodo","Nº blocos","Fonte principal","Atualizacao"])
    for c in idx[1]: c.font = hdr_font
    for s in SHEET_ORDER[1:]:
        bs = blocks_of(s)
        per = "/".join(sorted({b["period"] for b in bs}))
        fs = sorted({f.strip("[]") for b in bs for f in b["fonte"] if f})
        idx.append([s, SHEET_DESC.get(s,""), per, len(bs), ", ".join(fs[:3]), "set/2026"])
    idx.freeze_panes = "A2"
    for col,wdt in zip("ABCDEF",[22,34,14,9,34,12]): idx.column_dimensions[col].width = wdt
    # sheets por topico
    for s in SHEET_ORDER[1:]:
        ws = wb.create_sheet(s)
        row = 1
        for i, b in enumerate(blocks_of(s)):
            if b.get("title"):
                ws.cell(row=row, column=1, value=b["title"]).font = title_font
                row += 1
            # cabecalho
            ws.cell(row=row, column=1, value=b["xh"]).font = hdr_font
            for j, h in enumerate(b["series"]):
                ws.cell(row=row, column=2+j, value=h).font = hdr_font
            row += 1
            # dados
            for r in b["rows"]:
                x = r[0]
                ws.cell(row=row, column=1, value=x)
                for j, v in enumerate(r[1:]):
                    if v is not None:
                        c = ws.cell(row=row, column=2+j, value=v)
                        c.number_format = "0.0"
                row += 1
            row += 1  # linha vazia
            for label, arr in (("Fonte", b["fonte"]),("Base", b["base"]),("Nota", b["nota"])):
                lc = ws.cell(row=row, column=1, value=label); lc.font = hdr_font; lc.fill = meta_fill
                for j, v in enumerate(arr):
                    cc = ws.cell(row=row, column=2+j, value=v); cc.fill = meta_fill
                    cc.alignment = Alignment(wrap_text=True, vertical="top")
                row += 1
            row += 3  # separacao entre blocos
        ws.freeze_panes = "A2"
        ws.column_dimensions["A"].width = 30
        for col in "BCDEF": ws.column_dimensions[col].width = 20
    wb.save(XLSX)
    return XLSX

# ----------------------------------------------------------------------------
def validate():
    import re as _re
    errs, flags, oks = [], [], []
    # 1) ids de fonte existem (extrai todos os tokens [id] de cada entrada)
    for b in BLOCKS:
        for f in b["fonte"]:
            for fid in _re.findall(r"\[([a-z_]+)\]", f or ""):
                if fid not in FONTES: errs.append(f"{b['id']}: fonte '{fid}' fora do catalogo")
    if not errs: oks.append("todos os ids de fonte existem no catalogo")
    # 2) toda serie tem Fonte/Base/Nota alinhadas ao nº de series
    for b in BLOCKS:
        n = len(b["series"])
        for k in ("fonte","base","nota"):
            if len(b[k]) != n: errs.append(f"{b['id']}: {k} tem {len(b[k])} entradas, esperado {n}")
        if any(not x for x in b["fonte"]): errs.append(f"{b['id']}: ha coluna sem Fonte")
    # 3) dados numericos (exceto coluna X categorica) e anos continuos/crescentes
    for b in BLOCKS:
        yrs = [r[0] for r in b["rows"]]
        if b["xh"] == "Ano":
            if yrs != sorted(yrs): errs.append(f"{b['id']}: anos fora de ordem")
            if any((yrs[i+1]-yrs[i])!=1 for i in range(len(yrs)-1)):
                flags.append(f"{b['id']}: anos nao contiguos (ok se intencional)")
        for r in b["rows"]:
            for v in r[1:]:
                if v is not None and not isinstance(v,(int,float)):
                    errs.append(f"{b['id']}: valor nao-numerico {v!r}")
    # 4) reconciliacao: margem bruta = lucro bruto / ROL (Tigre e Krona)
    def recon_mb(dre_id, mb_id, mb_col):
        dre = {r[0]: r for r in next(b for b in BLOCKS if b["id"]==dre_id)["rows"]}
        mb  = next(b for b in BLOCKS if b["id"]==mb_id)
        col = mb["series"].index(mb_col)+1
        for r in mb["rows"]:
            y=r[0]; got=r[col]
            if got is None or y not in dre: continue
            rol, lb = dre[y][1], dre[y][2]
            calc = round(100*lb/rol,1)
            if abs(calc-got)>0.15: errs.append(f"recon margem bruta {mb_id} {y}: tabela {got} vs calc {calc}")
        oks.append(f"recon margem bruta {mb_id}: bate (tol 0,15 p.p.)")
    recon_mb("tigre_dre","margem_bruta_comparada","Tigre")
    recon_mb("krona_dre","margem_bruta_comparada","Krona")
    # 5) DL = bruta - caixa (flag, nao erro - pode haver arrendamento)
    d = next(b for b in BLOCKS if b["id"]=="tigre_divida")
    for r in d["rows"]:
        y=r[0]; bruta,caixa,dl=r[1],r[2],r[3]
        calc=round(bruta-caixa,1)
        if abs(calc-dl)>0.5:
            flags.append(f"DL {y}: reportada {dl} vs bruta-caixa {calc} (Δ{round(dl-calc,1)}; provavel arrendamento/IFRS16)")
        else:
            oks.append(f"DL {y}: bate (bruta-caixa)")
    return errs, flags, [o for o in oks if o]

def make_test_charts(outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(outdir, exist_ok=True)
    # linhas: margem bruta Tigre x Krona
    mb = next(b for b in BLOCKS if b["id"]=="margem_bruta_comparada")
    yrs=[r[0] for r in mb["rows"]]
    tig=[r[1] for r in mb["rows"]]; kro=[r[3] for r in mb["rows"]]
    fig,ax=plt.subplots(figsize=(6,3.5))
    ax.plot(yrs,tig,marker="o",label="Tigre")
    ax.plot([y for y,k in zip(yrs,kro) if k is not None],[k for k in kro if k is not None],marker="s",label="Krona")
    ax.set_title("Margem bruta Tigre x Krona (%, 2021-2025)"); ax.set_xlabel("Ano"); ax.set_ylabel("%")
    ax.legend(); fig.tight_layout(); p1=os.path.join(outdir,"teste_margem_bruta.png"); fig.savefig(p1,dpi=110); plt.close(fig)
    # barras: consumo de PVC por ano
    pv=next(b for b in BLOCKS if b["id"]=="pvc_capacidade_producao_consumo")
    ci=pv["series"].index("Consumo aparente")+1
    yrs=[r[0] for r in pv["rows"]]; cons=[r[ci] for r in pv["rows"]]
    fig,ax=plt.subplots(figsize=(6,3.5))
    ax.bar(yrs,cons)
    ax.set_title("Consumo aparente de PVC no Brasil (kt, 2016-2024)"); ax.set_xlabel("Ano"); ax.set_ylabel("kt")
    fig.tight_layout(); p2=os.path.join(outdir,"teste_consumo_pvc.png"); fig.savefig(p2,dpi=110); plt.close(fig)
    return p1,p2

if __name__ == "__main__":
    n = write_csvs(); print(f"[ok] {n} CSVs escritos em {CSVDIR}")
    build_xlsx(); print(f"[ok] planilha gerada: {XLSX}")
    errs, flags, oks = validate()
    print("\n=== VALIDACAO ===")
    for o in oks: print("  PASS:", o)
    for f in flags: print("  FLAG:", f)
    for e in errs: print("  ERRO:", e)
    print(f"\nResultado: {len(errs)} erros, {len(flags)} flags.")
    if "--charts" in sys.argv:
        outdir = sys.argv[sys.argv.index("--charts")+1]
        p1,p2 = make_test_charts(outdir); print(f"[ok] graficos de teste: {p1} | {p2}")
    sys.exit(1 if errs else 0)
