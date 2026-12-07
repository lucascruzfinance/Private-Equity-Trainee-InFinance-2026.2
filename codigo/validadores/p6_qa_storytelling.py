# -*- coding: utf-8 -*-
"""
P6 - QA do _arquivo/storytelling/storytelling_entrega3_consertado.md (atualizado na v6.0, P4 da Fase 12, 02/10/2026).
Verifica: contagem de slides e graficos, blocos obrigatorios por slide, limite de 118 caracteres nos subtitulos,
fonte no rodape, regra dos graficos (com as excecoes declaradas listadas), unidade no titulo, numeracao e as linhas
**Excel:** e **Como fica:** de todo grafico do corpo.
Uso: python p6_qa_storytelling.py [caminho do .md]   (padrao: o storytelling ativo, _arquivo/storytelling/storytelling_entrega7_final.md)
Fase 14 (07/10/2026): o caminho e argumento; o fim do corpo sai do slide de Q&A (CORPO_MAX = Q&A - 1), nao do 36 fixo;
um arquivo de registro (ex.: storytelling_entrega3_final.md, congelado) pode declarar desvios estruturais numa linha
<!-- QA-DESVIOS: corpo; visuais; subtitulos; excecoes; titulos --> — os itens dessas categorias sao listados como
DESVIO DECLARADO e nao contam como falha. Arquivo so de apendice (apendices.md, sem "## Slide N"): as regras do corpo
nao se aplicam; valem as dos graficos, subtitulos e o maximo de 4 graficos por slide de apendice.
Projecoes so podem ser plotadas quando o arquivo declarar <!-- QA-PROJECOES: permitidas --> e a fonte do grafico contiver [est].
F43 (18/10/2026): grafico [est] (retorno, ganho ou perda por decisao, cenario) e aceito sem limite quando a Fonte tem [est] e a linha **Excel:** aponta as celulas que provam a conta.
"""
import io, os, re, sys
sys.stdout.reconfigure(encoding="utf-8")
RAIZ = str(next(p for p in __import__("pathlib").Path(__file__).resolve().parents if (p / "Tese.md").exists()))  # raiz do repo (P2, 08/10/2026)
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "_arquivo/storytelling/storytelling_entrega7_final.md")
t = io.open(P, encoding="utf-8").read()
falhas, avisos, desvios = [], [], []
m_dev = re.search(r"<!-- QA-DESVIOS: ([^>]*?) -->", t)
DESVIOS = {x.strip() for x in m_dev.group(1).split(";")} if m_dev else set()
PROJECOES_PERMITIDAS = bool(re.search(r"<!-- QA-PROJECOES:\s*permitidas\s*-->", t, re.I))


def falha(cat, msg):
    """Falha normal, ou desvio declarado quando a categoria esta na linha QA-DESVIOS do arquivo."""
    (desvios if cat in DESVIOS else falhas).append(msg)


print("=" * 76 + f"\nQA DO {os.path.basename(P)}\n" + "=" * 76)
if DESVIOS:
    print(f"    Desvios declarados no arquivo: {', '.join(sorted(DESVIOS))}")

# ---- [1] contagem
slides = re.findall(r"^## Slide (\d+) — (.+)$", t, re.M)
graficos = re.findall(r"^### Gráfico ([\d.]+) — \[(.+?)\]", t, re.M)
visuais = re.findall(r"^### Visual ([\d.]+) — ", t, re.M)
falas = re.findall(r"^\*\*FALA:\*\*", t, re.M)
print(f"\n[1] CONTAGEM")
print(f"    Slides ................. {len(slides)}")
print(f"    Graficos do corpo ...... {len(graficos)}")
print(f"    Visuais do corpo ....... {len(visuais)}  (nao sao graficos de dados)")
print(f"    Blocos de FALA ......... {len(falas)}")
# v6.3 (04/10/2026): capa (1), agenda (2) e Q&A (38) ficam fora do corpo; o fundador foi para o Apêndice FU;
# regra do autor (02/10/2026): 25 a 40 de corpo
# Fase 14 (07/10/2026): o corpo vai do 3 ao slide anterior ao Q&A (antes: 36 fixo, v6.5)
_qa = [int(n) for n, tit in slides if re.match(r"\s*Q&A", tit)]
CORPO_MAX = _qa[0] - 1 if _qa else 36
corpo = [n for n, _ in slides if 3 <= int(n) <= CORPO_MAX]
print(f"    Slides de CORPO (3-{CORPO_MAX}) . {len(corpo)}  (meta: 25 a 40)")
SO_APENDICE = not slides and "## Apêndice " in t
if SO_APENDICE:
    print("    Arquivo so de apendice: regras do corpo nao se aplicam")
elif not (25 <= len(corpo) <= 40):
    falha("corpo", f"slides de corpo fora da meta: {len(corpo)}")

# ---- [2] visuais por slide de corpo (graficos + visuais + tabelas numeradas; quadro de texto nao conta)
# v6.0: sem excecao de estrutura — todo slide de corpo tem 3 ou 4 (regra do autor, 02/10/2026)
EXCECAO_SLIDE = {}
print(f"\n[2] VISUAIS POR SLIDE DE CORPO (meta: 3 a 4; graficos + visuais + tabelas)")
blocos = re.split(r"^## Slide ", t, flags=re.M)[1:]
fora = []
for b in blocos:
    num = b.split(" ")[0]
    if not num.isdigit() or not (3 <= int(num) <= CORPO_MAX):
        continue
    n = len(re.findall(r"^### (?:Gráfico|Visual|Tabela) \d+\.\d+ ", b, re.M))
    if not (3 <= n <= 4):
        if num in EXCECAO_SLIDE:
            print(f"    Slide {num}: {n} visual(is) — excecao declarada ({EXCECAO_SLIDE[num]})")
        else:
            fora.append((num, n))
if fora:
    for num, n in fora:
        print(f"    Slide {num}: {n} visuais")
        falha("visuais", f"slide {num} com {n} visuais (regra: 3 a 4)")
else:
    print("    OK - todos os slides de corpo tem 3 ou 4 visuais")
# v6.0: apendice sem limite de slides, com no maximo 4 graficos por slide (cada "## Apêndice" e um slide)
print("\n[2b] GRAFICOS POR SLIDE DE APENDICE (maximo 4)")
gordos = []
for a in re.split(r"^## Apêndice ", t, flags=re.M)[1:]:
    a = re.split(r"^# ", a, flags=re.M)[0]
    ng = len(re.findall(r"^### Gráfico ", a, re.M))
    if ng > 4:
        gordos.append((a.split(" ")[0], ng))
if gordos:
    for x, ng in gordos:
        print(f"    Apendice {x}: {ng} graficos")
        falhas.append(f"apendice {x} com {ng} graficos (maximo 4)")
else:
    print("    OK - nenhum slide de apendice passa de 4 graficos")

# ---- [3] limite de 118 caracteres nos subtitulos
print(f"\n[3] SUBTITULOS COM ATE 118 CARACTERES")
subs = re.findall(r"\*\*Subtítulo(?: do slide)?:\*\* `([^`]+)`", t)
longos = [(len(s), s) for s in subs if len(s) > 118]
print(f"    Subtitulos verificados . {len(subs)}")
if longos:
    for n, s in longos:
        print(f"    {n} caracteres: {s[:70]}...")
        falha("subtitulos", f"subtitulo com {n} caracteres")
else:
    print("    OK - nenhum subtitulo acima de 118 caracteres")

# ---- [4] blocos obrigatorios por slide de corpo (regra do roteiro: inclui contraponto e transicao)
print(f"\n[4] BLOCOS OBRIGATORIOS POR SLIDE DE CORPO")
OBRIG = ["Subtítulo do slide", "Mensagem única", "**FALA:**", "**Contraponto:**", "**Transição:**", "Fontes do rodapé"]
faltando = {}
for b in blocos:
    num = b.split(" ")[0]
    if not num.isdigit() or not (3 <= int(num) <= CORPO_MAX):
        continue
    falta = [o for o in OBRIG if o not in b]
    if falta:
        faltando[num] = falta
if faltando:
    for num, falta in faltando.items():
        print(f"    Slide {num}: falta {', '.join(falta)}")
        falhas.append(f"slide {num} sem {falta}")
else:
    print("    OK - todos tem subtitulo, mensagem unica, FALA, contraponto, transicao e fontes")

# ---- [5] todo grafico tem titulo, subtitulo, dados e fonte
print(f"\n[5] ESTRUTURA DE CADA GRAFICO")
# v6.0: cada bloco termina no proximo cabecalho ### (antes ia ate o proximo grafico e arrastava as tabelas
# seguintes para dentro do grafico anterior). Mesmo criterio, sem falso positivo.
gblocos = [re.split(r"^#{1,3} ", g, flags=re.M)[0] for g in re.split(r"^### Gráfico ", t, flags=re.M)[1:]]
incompletos = []
for g in gblocos:
    ident = g.split("\n")[0][:34]
    falta = [k for k in ("**Título:**", "**Subtítulo:**", "**Dados:**", "**Fonte:**") if k not in g]
    if falta:
        incompletos.append((ident, falta))
if incompletos:
    for ident, falta in incompletos[:10]:
        print(f"    {ident}: falta {', '.join(falta)}")
        avisos.append(f"grafico {ident} incompleto")
else:
    print(f"    OK - os {len(gblocos)} graficos (corpo e apendices) tem titulo, subtitulo, dados e fonte")

# ---- [6] regra dos graficos v1.1 (ajustada na v5.0): so dado publicado e verificavel
# Olha apenas o TIPO, o TITULO e os DADOS de cada grafico (notas e correcoes podem citar o que saiu).
# v5.0: grafico com "excecao" no cabecalho e excecao declarada pelo autor (01/10/2026) — e listado, nao escondido.
print("\n[6] REGRA DOS GRAFICOS - nada de qualitativo, [est], premissa ou cenario plotado sem excecao declarada")
PROIBIDO = ["[est]", "qualitativ", "síntese", "sintese", "premissa", "cenário", "cenario", "n.d.",
            "estimativa", "projeção", "projecao", "semáforo", "semaforo", "veredito"]
TIPO_PROIBIDO = ["diagrama", "tabela", "ficha", "matriz", "organograma"]
MAX_EXCECOES = 3
violacoes, excecoes = [], []
for g in gblocos:
    linhas = g.split("\n")
    ident, tipo = linhas[0][:60], linhas[0].lower()
    alvo, dentro = [], False
    for ln in linhas[1:]:
        if ln.startswith("- **Título:**") or ln.startswith("- **Dados:**"):
            dentro = True
            alvo.append(ln)
            continue
        if ln.startswith("- **") or ln.startswith("**") or ln.startswith("#") or not ln.strip():
            dentro = False
        elif dentro:
            alvo.append(ln)
    texto = " ".join(alvo).lower()
    achados = [p for p in PROIBIDO if p in texto] + [p for p in TIPO_PROIBIDO if p in tipo]
    fonte_estimada = bool(re.search(r"^- \*\*Fonte:\*\*.*\[est\]", g, re.M | re.I))
    # F43 (autor, 18/10/2026): estimativa, projeção, cenário ou tabela de retorno pode ser plotada quando é confiável e provada no Excel:
    # rotulada [est] na Fonte e com a linha **Excel:** apontando as células (a conta e cada proxy); valida_story_excel.py confere as células.
    tem_excel = bool(re.search(r"^- \*\*Excel:\*\*\s*`[^`]+![A-Z]+\d+", g, re.M))
    if fonte_estimada and tem_excel and achados:
        excecoes.append((ident + " · estimativa [est] provada no Excel", achados))
        continue
    if PROJECOES_PERMITIDAS and fonte_estimada and achados:
        excecoes.append((ident + " · projeção [est] autorizada", achados))
        continue
    if "exceção" in tipo:
        excecoes.append((ident, achados))
        continue
    if achados:
        violacoes.append((ident, achados))
for ident, ach in excecoes:
    print(f"    EXCECAO DECLARADA {ident[:44]} {('(' + ', '.join(ach) + ')') if ach else ''}")
n_excecao_sem_excel = sum(1 for i_, _ in excecoes if "provada no Excel" not in i_ and "autorizada" not in i_)
if n_excecao_sem_excel > MAX_EXCECOES and not PROJECOES_PERMITIDAS:
    falha("excecoes", f"{len(excecoes)} excecoes declaradas (maximo {MAX_EXCECOES})")
if violacoes:
    for ident, ach in violacoes:
        print(f"    FALHA {ident}: {', '.join(ach)}")
        falhas.append(f"grafico nao verificavel: {ident[:20]} {ach}")
else:
    print(f"    OK - nenhum outro dos {len(gblocos)} graficos tem eixo qualitativo, [est], premissa ou cenario")

# ---- [7] titulo do grafico tem unidade entre colchetes (obrigatorio na v1.1)
print("\n[7] TITULO DO GRAFICO COM UNIDADE ENTRE COLCHETES")
titulos = re.findall(r"\*\*Título:\*\* `([^`]+)`", t)
sem_unid = [x for x in titulos if "[" not in x]
print(f"    Titulos verificados .... {len(titulos)}")
if sem_unid:
    for x in sem_unid:
        print(f"      FALHA {x[:66]}")
        falha("titulos", f"titulo sem unidade: {x[:40]}")
else:
    print("    OK - todos com unidade")

# ---- [8] numeracao sequencial dentro de cada slide (graficos, visuais e tabelas numerados)
print("\n[8] NUMERACAO DOS GRAFICOS, VISUAIS E TABELAS")
erros_num = []
for b in blocos:
    num = b.split(" ")[0]
    ids = re.findall(r"^### (?:Gráfico|Visual|Tabela) (\d+)\.(\d+)", b, re.M)
    esperado = [(num, str(i + 1)) for i in range(len(ids))]
    if ids != esperado:
        erros_num.append((num, ids))
if erros_num:
    for num, ids in erros_num:
        print(f"    FALHA slide {num}: {ids}")
        falhas.append(f"numeracao do slide {num}")
else:
    print("    OK - numerados N.1, N.2... em todos os slides")

# ---- [9] linhas **Excel:** e **Como fica:** em todo grafico do corpo (regra do roteiro)
print("\n[9] LINHAS EXCEL E COMO FICA NOS GRAFICOS DO CORPO")
sem = []
for g in gblocos:
    ident = g.split("\n")[0]
    if not re.match(r"\d+\.\d+ ", ident):
        continue
    falta = [k for k in ("**Excel:**", "**Como fica:**") if k not in g]
    if falta:
        sem.append((ident[:34], falta))
if sem:
    for ident, falta in sem:
        print(f"    {ident}: falta {', '.join(falta)}")
        falhas.append(f"grafico {ident[:12]} sem {falta}")
else:
    print("    OK - todo grafico do corpo tem as linhas Excel e Como fica")

# ---- [10] padrao de titulos e subtitulos (regra do autor, 14/10/2026; molde Constellation/RBI) — so slides de corpo
# limites com espacos: titulo do slide 51, subtitulo do slide 110, titulo do grafico 62, subtitulo do grafico 110 (skill /legenda, 15/10/2026);
# sem ".", ":", ";", "p.p.", parenteses, travessao, "vs." e abreviacoes; titulo do grafico sem ano/periodo e com [unidade]
print("\n[10] PADRAO DE TITULOS E SUBTITULOS DO CORPO (51 / 110 / 62 / 110; pontuacao; periodo)")
LIM = {"Título do slide": 51, "Subtítulo do slide": 110, "Título": 62, "Subtítulo": 110}  # subtítulos pela skill /legenda (15/10/2026)
RUIM = [(r"(?<!\d)\.|\.(?!\d)", "ponto"), (r":", "dois-pontos"), (r";", "ponto e vírgula"), (r"p\.p", "p.p."),
        (r"[()]", "parênteses"), (r"[—–]", "travessão"), (r"\bvs\b", "vs"), (r"\b(mm|bi|est|F\d+)\b", "abreviação"), (r"×", "×")]
pad = []
for b in blocos:
    num = b.split(" ")[0]
    if not num.isdigit() or not (3 <= int(num) <= CORPO_MAX):
        continue
    for m in re.finditer(r"^- \*\*(Título do slide|Subtítulo do slide|Título|Subtítulo):\*\* (.+)$", b, re.M):
        campo, txt = m.group(1), m.group(2).strip().strip("`").strip()
        prob = []
        if len(txt) > LIM[campo]:
            prob.append(f"{len(txt)} > {LIM[campo]} caracteres")
        sem_unid = re.sub(r"\[[^\]]*\]", "", txt) if campo == "Título" else txt
        prob += [n for rx, n in RUIM if re.search(rx, sem_unid)]
        if campo == "Título":
            if "[" not in txt:
                prob.append("sem [unidade]")
            if re.search(r"\b(19|20)\d{2}[AE]?\b", txt):
                prob.append("período no título")
        if prob:
            pad.append((num, campo, txt, prob))
for num, campo, txt, prob in pad:
    print(f"    slide {num} · {campo}: {', '.join(prob)} | {txt[:70]}")
    falha("padrao_titulos", f"slide {num} {campo}: {', '.join(prob)}")
if not pad:
    print("    OK - todos os titulos e subtitulos do corpo seguem o padrao")

# ---- [10b] regras da skill /legenda nos subtitulos do corpo (regra do autor, 15/10/2026; .claude/skills/legenda/SKILL.md):
# 90 a 110 caracteres, no maximo um numero (a ancora do insight) e nenhuma palavra inflada. Aviso ate a reescrita do deck.
print("\n[10b] SUBTITULOS PELA SKILL /legenda (90 a 110 caracteres; um numero; sem palavra inflada)")
INFLADAS = ["alavancar", "impulsion", "potencializ", "desbloque", "robust", "jornada", "cenário", "revolucion",
            "transformador", "sólid", "destac", "evidenci"]
leg = []
for b in blocos:
    num = b.split(" ")[0]
    if not num.isdigit() or not (3 <= int(num) <= CORPO_MAX):
        continue
    for m in re.finditer(r"^- \*\*(Subtítulo do slide|Subtítulo):\*\* (.+)$", b, re.M):
        campo, txt = m.group(1), m.group(2).strip().strip("`").strip()
        prob = []
        if len(txt) < 90:
            prob.append(f"{len(txt)} < 90 caracteres")
        nums = re.findall(r"\d+(?:[.,]\d+)?", txt)
        if len(nums) > 1:
            prob.append(f"{len(nums)} números")
        prob += [f"palavra inflada '{w}'" for w in INFLADAS if w in txt.lower()]
        if prob:
            leg.append((num, campo, txt, prob))
for num, campo, txt, prob in leg:
    print(f"    slide {num} · {campo}: {', '.join(prob)} | {txt[:70]}")
if leg:
    avisos.append(f"{len(leg)} subtítulo(s) fora do padrão /legenda (reescrever com a skill)")
else:
    print("    OK - todos os subtitulos do corpo seguem a /legenda")

print("\n" + "=" * 76)
print(f"RESULTADO: {len(falhas)} falha(s), {len(avisos)} aviso(s)"
      + (f", {len(desvios)} desvio(s) declarado(s)" if desvios else ""))
for x in falhas:
    print(f"  FALHA  {x}")
for x in desvios:
    print(f"  DESVIO DECLARADO  {x}")
for x in avisos[:12]:
    print(f"  AVISO  {x}")
print("=" * 76)
sys.exit(1 if falhas else 0)
