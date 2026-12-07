"""Recálculo independente, em Python, do modelo da tese de Private Equity na Tigre (Trainee InFinance PE 2026.2).

Módulos:
    modelo   — lê o Excel publicado (somente leitura) e expõe as âncoras com a célula de origem.
    financas — TIR, MOIC e TIR real, sem dependências externas.
    retornos — fluxos do fundo e da Advent, cascata por tese, ponte por alavanca, grades e robustez do retorno.
    teses    — as contas das teses LATAM, EUA e Brasil refeitas a partir das premissas da planilha.
"""
from .modelo import ModeloTigre, Planilha, carrega

__all__ = ["ModeloTigre", "Planilha", "carrega"]
