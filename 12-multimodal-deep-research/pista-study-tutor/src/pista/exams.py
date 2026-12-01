"""Fictional 1º ESO exam calendar (brief §6.5).

Read-only data for the future `get_exam` tool (Fase 3, `tools.py`), which
will validate ids against the pattern ``^(GH|BG|MAT|LEN|ING)-T\\d{1,2}$``
and look them up here. This module only holds the data.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import NamedTuple


class ExamEntry(NamedTuple):
    date: str  # ISO 8601
    topics: tuple[str, ...]
    question_types: tuple[str, ...]


EXAM_CALENDAR: MappingProxyType[str, ExamEntry] = MappingProxyType(
    {
        # Demo exam-prep question (Fase 3, R10):
        # "¿Cuándo es el examen de Geografía del tema 3 y qué entra?"
        "GH-T3": ExamEntry(
            date="2027-02-16",
            topics=("Las vertientes hidrográficas de España", "El relieve peninsular"),
            question_types=("mapa mudo", "preguntas cortas"),
        ),
        "BG-T5": ExamEntry(
            date="2027-03-02",
            topics=("La célula animal y vegetal", "La nutrición celular"),
            question_types=("relacionar conceptos", "dibujo esquemático"),
        ),
        "LEN-T4": ExamEntry(
            date="2027-01-19",
            topics=("El sustantivo y el adjetivo", "Tipos de textos"),
            question_types=("análisis morfológico", "redacción breve"),
        ),
        "ING-T1": ExamEntry(
            date="2026-12-15",
            topics=("Present simple vs. present continuous", "Vocabulary: family"),
            question_types=("fill in the gaps", "short listening"),
        ),
        # Deliberately no MAT-* entry: gives Fase 3 a real "valid id format,
        # not found" case without having to invent one.
    }
)
