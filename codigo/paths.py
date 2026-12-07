# -*- coding: utf-8 -*-
"""Caminhos centrais do repositório (P2 da Fase 14, 08/10/2026).

A raiz é achada subindo as pastas até o Tese.md, então o script funciona de qualquer subpasta e continua funcionando se
a pasta dele mudar de lugar. Os scripts existentes usam a mesma busca numa linha
(`RAIZ = str(next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists()))`); scripts novos podem
importar daqui: `sys.path.insert(0, <raiz>/codigo); from paths import RAIZ, EXCEL, STORY_ATIVO, APENDICES`.
"""
from pathlib import Path

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
EXCEL = RAIZ / "Excel_Trainee_Tigre.xlsx"
STORY_ATIVO = RAIZ / "_arquivo/storytelling/storytelling_entrega7_final.md"  # F74 (04/11/2026): a E7 é o ativo
STORY_E6 = RAIZ / "_arquivo/storytelling/storytelling_entrega6_final.md"  # registro, base da E7
APENDICES = RAIZ / "apendices.md"
STORY_E3_FINAL = RAIZ / "_arquivo" / "storytelling" / "storytelling_entrega3_final.md"  # arquivado na Fase 38 (17/10/2026)
STORY_E4_FINAL = RAIZ / "_arquivo" / "storytelling" / "storytelling_entrega4_final.md"  # arquivado na F63 (30/10/2026)
STORY_E5 = RAIZ / "_arquivo" / "storytelling" / "storytelling_entrega5_final.md"
ENTREGA_6 = RAIZ / "01_entregas" / "entrega_6"  # PDF e Excel do grupo de 30/10/2026 (cópias fiéis)
ENTREGAS = RAIZ / "01_entregas"
TIGRE = RAIZ / "02_tigre"
FILINGS = TIGRE / "filings"
SETOR = RAIZ / "03_setor"
CONCORRENTES = RAIZ / "04_concorrentes"
ANALISES = RAIZ / "05_analises_e_teses"
DADOS = RAIZ / "06_dados"
BASE_TRAINEE = DADOS / "base_trainee"
REFERENCIAS = RAIZ / "07_referencias"
CODIGO = RAIZ / "codigo"
GUIDANCE_E3 = ENTREGAS / "entrega_3" / "guidance"
ARQUIVO = RAIZ / "_arquivo"
BACKUPS_EXCEL = ARQUIVO / "backups_excel"
