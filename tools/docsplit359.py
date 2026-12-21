# -*- coding: utf-8 -*-
"""Гигиена потолка README (этап 359): свежие записи этапов 348–344
переезжают из шапки README в НОВУЮ часть 4 истории
(docs/части/README_история_4.md) — канон «новее — выше»: часть 4
принимает самые свежие записи истории, часть 3 (150–178) и ниже
не трогаются вовсе. Запуск: python tools/docsplit359.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "README.md"
PART4 = ROOT / "docs/части/README_история_4.md"

lines = MAIN.read_text(encoding="utf-8").split("\n")
start = next(i for i, l in enumerate(lines)
             if "Прошлый этап — 348" in l)
end = next(i for i, l in enumerate(lines)
           if l.startswith("## Быстрый старт"))
moved = lines[start:end]
kept = lines[:start] + lines[end:]
MAIN.write_text("\n".join(kept), encoding="utf-8")

header = [
    "# Агни — история взятия ступеней, часть 4 (этапы 348–344)",
    "",
    "(открыта гигиеной ЭТАПА 359: шапка README переросла потолок 500",
    "строк записью этапа 359; записи этапов 348–344 перевезены сюда",
    "дословно — новее выше; шапка и правила — docs/README.md. Полные",
    "детали каждого этапа — docs/ROADMAP.md и CHANGELOG.md.)",
    "",
]
PART4.write_text("\n".join(header + moved).rstrip() + "\n",
                 encoding="utf-8")
print("README:", len(kept), "строк; часть 4:", len(header) + len(moved))
