"""Põe analise_reproduzivel/ no caminho de import, para rodar `pytest` de qualquer pasta."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
