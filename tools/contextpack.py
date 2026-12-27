# -*- coding: utf-8 -*-
"""СТАРТ-пак сессии: живой срез состояния проекта одной командой (этап 426).

Инфраструктурное лекарство от «налога ориентации»: методика
предлагает новой сессии прочитать девять документов ДО первого
решения (~полчаса чтения и десятки тысяч токенов). Этот скрипт
собирает КОНТРАКТНОЕ состояние из первичных файлов: версия — из
identity.py (не из текстов), текущая ступень — из лестницы,
свежайшие этапы — из CHANGELOG, фронты уровня 10 — из части 11
планов, Наработки — из её README; и печатает готовую выжимку.
Читает ТОЛЬКО нужные срезы файлов (первые ~40 строк каждого) —
не гигабайт целиком. Никаких догадок: чего нет в первоисточнике —
честно «не найдено».

Запуск: python tools/contextpack.py  (мастерская: не часть
программы; код из agi/ её не импортирует).
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX = 40  # строк среза на файл — потолок чтения


def _head(path: Path, lines: int = MAX) -> str:
    """Первые строки файла одной строкой (файла нет — "")."""
    try:
        text = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    return " ".join(" ".join(text[:lines]).split()[:400])


def _between(text: str, first: str, second: str) -> str:
    """Подстрока между двумя маркерами (маркеры включены)."""
    start = text.find(first)
    if start < 0:
        return ""
    end = text.find(second, start + len(first))
    return text[start:end] if end > start else text[start:]


def main() -> None:
    """Печатает СТАРТ-пак: цель, версия, ступень, этапы, фронты."""
    print("=" * 78)
    print("СТАРТ-ПАК СЕССИИ (этап 426; правила — docs/СТАРТ.md)")
    print("=" * 78)
    identity = (ROOT / "agi" / "core" / "identity.py").read_text(
        encoding="utf-8")
    name = re.search(r'NAME = "([^"]+)"', identity)
    version = re.search(r'VERSION = "([^"]+)"', identity)
    kind = re.search(r'KIND = "([^"]+)"', identity)
    print("ПРОГРАММА: {} {} — {}".format(
        name.group(1) if name else "?",
        version.group(1) if version else "?",
        kind.group(1) if kind else "?"))
    # Цель: сама конституция живёт НИЖЕ архива достижений — берём
    # абзац «Верховная цель» (первичный текст, не пересказ).
    goal_full = (ROOT / "docs" / "Цель AGI.md").read_text(
        encoding="utf-8")
    goal = _between(goal_full, "## Верховная цель", "## Двенадцать")
    print()
    print("ЦЕЛЬ (docs/Цель AGI.md, «Верховная цель»):")
    print("  " + (" ".join(goal.split())[:600] if goal else "не найдено"))
    ladder = _head(ROOT / "docs" / "Лестница AGI.md", 12)
    step = re.search(r"Текущая ступень — ([^\n(]+)", ladder)
    print()
    print("ЛЕСТНИЦА: текущая ступень — {}".format(
        step.group(1).strip() if step else "не найдено"))
    changelog = _head(ROOT / "CHANGELOG.md", 14)
    fresh = re.findall(r"## ([0-9.]+) — ([^\n(]+)", changelog)
    print()
    print("СВЕЖАЙШИЕ ЭТАПЫ (CHANGELOG):")
    for one, title in fresh[:3]:
        print("  {} — {}".format(one, title.strip()[:90]))
    # Живая часть планов — самая старшая по номеру (коррекция курса
    # 254: главный фронт переехал из части 11 в часть 15; читаем
    # свежайшую, чтобы срез всегда показывал живой фронт).
    parts = sorted((ROOT / "docs" / "части").glob(
        "Глобальные_планы_*.md"),
        key=lambda p: int(re.search(r"_(\d+)\.md$", p.name).group(1)))
    plans = _head(parts[-1], 60) if parts else ""
    print()
    print("ФРОНТЫ УРОВНЯ 10 (часть {}, срез):".format(
        parts[-1].stem.rsplit("_", 1)[-1] if parts else "?"))
    print("  " + (plans or "не найдено")[:900])
    drafts = _head(ROOT / "Наработки" / "README.md", 30)
    print()
    print("НАРАБОТКИ (продолжаемая задача, срез README):")
    print("  " + (drafts or "папка пуста")[:500])
    tools = _head(ROOT / "docs" / "СТАРТ.md", 30)
    print()
    print("ПЕРВЫЕ ШАГИ СЕССИИ (docs/СТАРТ.md, срез):")
    print("  " + tools[:600])
    print()
    print("БАЗА ЗЕЛЁНАЯ?  python tools/selfcheck.py   (экспресс, секунды)")
    print("ОКНО КОНТРОЛЯ: python tools/selfcheck.py --stages <N-M>")
    print("=" * 78)


if __name__ == "__main__":
    main()
