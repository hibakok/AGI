# -*- coding: utf-8 -*-
"""Проверки этапа 307 (0.298.0): ЁМКОСТЬ — ДАННЫЕ (символьный субстрат).

Столп «Порождение смыслом», оставшийся шаг (5) «ЁМКОСТЬ И ДАЛЬНИЙ
ПЕРЕНОС» (планы, часть 11; живая проба ДО кода — tools/
probe307_before.py, заморожена той же сессией). Сцена А пробы:
ёмкость модели была КОНСТАНТАМИ КОДА (HIDDEN=40/EMB=10/CONTEXT=12),
и читатель файла при любом несовпадении формы весов выбрасывал
модель ЦЕЛИКОМ — живой замер: модель, выучившая имя «мороз»
(пары 240, «моро» -> «з»), после смены HIDDEN 40 -> 64 читалась
ПУСТОЙ (пары 0). Тот же разрыв, что у embed до этапа 239, тем же
решением: НОВЫЙ модуль agi/core/neurosize.py — ёмкость (hidden/
emb/context) несёт ФАЙЛ, смена ёмкости — МИГРАЦИЕЙ весов (копия
начала + малый симметричный шум; укорачивание — начало), а не
выбрасыванием; словарь символов, счётчики и пары переживают ЦЕЛИКОМ.

Что проверяется:

1. ЁМКОСТЬ — ДАННЫЕ: новая модель рождается со стартовой
   (neurosize.defaults — поведение до первого файла побитово
   прежнее), файл несёт поля hidden/emb/context.
2. ПОДЪЁМ ПЕРЕЖИВАЕТ ОПЫТ (ГЛАВНОЕ, замыкание сцены А пробы):
   выученное имя ПОРОЖДАЕТСЯ и после смены hidden 40 -> 64 —
   пары, символы, счётчики целы, обучение продолжается на новой
   ёмкости.
3. СМЕНА emb/context ТОЖЕ: вложения и глубина окна мигрируют,
   знание живо, обучение продолжается.
4. УМЕНЬШЕНИЕ: hidden 64 -> 32 — опыт переживает и уменьшение.
5. СТАРЫЙ ФАЙЛ без полей ёмкости читается стартовой ёмкостью —
   эволюция формата, не слом.
6. БИТЫЙ ФАЙЛ (мусор в весах) — пустая модель, программа не
   падает (прежняя честность жива).
7. ДЕТЕРМИНИЗМ МИГРАЦИИ: один файл, две миграции — веса побитово
   равны (свой конгруэнтный генератор, как у embedsize).
8. ЧУЖАЯ ЁМКОСТЬ (ноль/минус в полях) — честный сброс, не падает.
9. ДВИГАТЕЛЬ ЧИТАЕТ ЁМКОСТЬ МОДЕЛИ: learn_chain режет окно
   глубиной МОДЕЛИ (не константой) — мигрированная модель живёт
   своей ёмкостью и в учёбе, и в порождении.

Запуск: python tools/stage307_check.py (или из selfcheck).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from checklib import expect, isolated_data_dir

# Кормлений имени до живого порождения (замер 306/307: 40 — argmax
# держит; та же цифра, что у пробы 307 сцены А — сравнимость).
LEARN_MEETS = 40


class _Wrap:
    """Обёртка состояния для нейро-порождения без AppState."""

    def __init__(self, model):
        self.neurogen = model


def _teach_name(model):
    """Кормит модель увиденным именем «мороз» до живого порождения."""
    for _ in range(LEARN_MEETS):
        model.hear_stream("мороз")


def _repaired(data, **fields):
    """Файл с заменённой ёмкостью (подъём/уменьшение — владелец)."""
    data.update(fields)
    return data


def check_capacity_in_file() -> None:
    """1: стартовая ёмкость новой модели; файл несёт поля."""
    from agi.core import neurogen, neurosize

    data = isolated_data_dir()
    try:
        model = neurogen.NeuroGen(path=Path(data) / "neurogen.json")
        hidden, emb, context = neurosize.defaults()
        expect("307-ёмкость: новая модель — стартовая (как до этапа)",
               (model._hidden, model._emb, model._context)
               == (hidden, emb, context),
               "{}/{}/{}".format(model._hidden, model._emb,
                                 model._context))
        model.hear_stream("мороз")
        model.flush()
        raw = json.loads((Path(data) / "neurogen.json").read_text(
            encoding="utf-8"))
        expect("307-ёмкость: файл несёт свою ёмкость",
               (raw.get("hidden"), raw.get("emb"), raw.get("context"))
               == (hidden, emb, context), str(raw.get("hidden")))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_raise_keeps_experience() -> None:
    """2: подъём hidden переживает опыт (замыкание сцены А пробы)."""
    from agi.core import neurogen, neurospeak

    data = isolated_data_dir()
    try:
        path = Path(data) / "neurogen.json"
        one = neurogen.NeuroGen(path=path)
        _teach_name(one)
        made = neurospeak.generate("моро", _Wrap(one))
        expect("307-подготовка: имя выучено («моро» -> «з»)",
               made == "з", str(made))
        one.flush()
        raw = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(
            _repaired(raw, hidden=64), ensure_ascii=False),
            encoding="utf-8")
        two = neurogen.NeuroGen(path=path)
        made2 = neurospeak.generate("моро", _Wrap(two))
        expect("307-подъём: hidden 40 -> 64 — опыт ЦЕЛ (до этапа — "
               "пустая модель, проба 307 сцена А)",
               two.pairs() == one.pairs() and two.chars() == one.chars()
               and two.streamed() == one.streamed() and made2 == "з",
               "пары {}/{}, генерация {!r}".format(
                   two.pairs(), one.pairs(), made2))
        expect("307-подъём: веса выросли (64 нейрона)",
               len(two._w1) == 64 and len(two._w2[0]) == 64,
               "{}/{}".format(len(two._w1), len(two._w2[0])))
        two.hear_stream("мороз")
        expect("307-подъём: обучение продолжается на новой ёмкости",
               two.pairs() > one.pairs(), "{}/{}".format(
                   two.pairs(), one.pairs()))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_emb_context_change() -> None:
    """3–4: смена emb/context мигрирует; уменьшение переживает."""
    from agi.core import neurogen, neurospeak

    data = isolated_data_dir()
    try:
        path = Path(data) / "neurogen.json"
        one = neurogen.NeuroGen(path=path)
        _teach_name(one)
        one.flush()
        raw = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(
            _repaired(raw, emb=14, context=16), ensure_ascii=False),
            encoding="utf-8")
        two = neurogen.NeuroGen(path=path)
        made = neurospeak.generate("моро", _Wrap(two))
        expect("307-формы: смена emb 10 -> 14 и context 12 -> 16 — "
               "опыт цел, порождение живо",
               two.pairs() == one.pairs() and made == "з",
               "пары {}/{}, генерация {!r}".format(
                   two.pairs(), one.pairs(), made))
        two.hear_stream("мороз")
        expect("307-формы: обучение продолжается на новой глубине",
               two.pairs() > one.pairs(), "{}/{}".format(
                   two.pairs(), one.pairs()))
        two.flush()
        raw = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(
            _repaired(raw, hidden=32, emb=10, context=12),
            ensure_ascii=False), encoding="utf-8")
        three = neurogen.NeuroGen(path=path)
        expect("307-уменьшение: hidden 64 -> 32 — опыт цел",
               three.pairs() == two.pairs() and len(three._w1) == 32,
               "пары {}/{}".format(three.pairs(), two.pairs()))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_old_and_broken_files() -> None:
    """5–6, 8: старый файл без полей; битый; чужая ёмкость."""
    from agi.core import neurogen, neurosize

    data = isolated_data_dir()
    try:
        path = Path(data) / "neurogen.json"
        one = neurogen.NeuroGen(path=path)
        _teach_name(one)
        one.flush()
        raw = json.loads(path.read_text(encoding="utf-8"))
        hidden, emb, context = neurosize.defaults()
        for field in ("hidden", "emb", "context"):
            raw.pop(field, None)
        path.write_text(json.dumps(raw, ensure_ascii=False),
                        encoding="utf-8")
        old = neurogen.NeuroGen(path=path)
        expect("307-старый-файл: без полей — стартовая ёмкость, "
               "модель жива",
               (old._hidden, old._emb, old._context)
               == (hidden, emb, context) and old.pairs() > 0,
               "{}/{}".format(old.pairs(), old._context))
        # Битые веса — пустая модель, не падает (прежняя честность).
        raw["w1"] = [["мусор"]]
        path.write_text(json.dumps(raw, ensure_ascii=False),
                        encoding="utf-8")
        broken = neurogen.NeuroGen(path=path)
        expect("307-битый: мусор в весах — пустая модель",
               broken.pairs() == 0 and broken.chars() == 0,
               "{}/{}".format(broken.pairs(), broken.chars()))
        # Чужая ёмкость (ноль/минус) — честный сброс, не падает.
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw.pop("w1", None)
        raw["hidden"] = 0
        path.write_text(json.dumps(raw, ensure_ascii=False),
                        encoding="utf-8")
        zero = neurogen.NeuroGen(path=path)
        expect("307-чужая: нулевая ёмкость — пустая модель",
               zero.pairs() == 0 and zero.chars() == 0,
               "{}/{}".format(zero.pairs(), zero.chars()))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_migration_determinism() -> None:
    """7: одна миграция — одни веса (конгруэнтный пересев)."""
    from agi.core import neurogen

    data = isolated_data_dir()
    try:
        path = Path(data) / "neurogen.json"
        one = neurogen.NeuroGen(path=path)
        _teach_name(one)
        one.flush()
        made = []
        for _ in range(2):
            raw = json.loads(path.read_text(encoding="utf-8"))
            raw["hidden"] = 64
            path.write_text(json.dumps(raw, ensure_ascii=False),
                            encoding="utf-8")
            model = neurogen.NeuroGen(path=path)
            made.append((model._w1, model._b1, model._table, model._w2))
        expect("307-детерминизм: две миграции — веса побитово равны",
               made[0] == made[1], "различаются")
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_engine_reads_capacity() -> None:
    """9: двигатель и порождение живут ёмкостью МОДЕЛИ."""
    from agi.core import neurogen, neurosize

    data = isolated_data_dir()
    try:
        path = Path(data) / "neurogen.json"
        one = neurogen.NeuroGen(path=path)
        _teach_name(one)
        one.flush()
        raw = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(
            _repaired(raw, context=8), ensure_ascii=False),
            encoding="utf-8")
        shallow = neurogen.NeuroGen(path=path)
        expect("307-двигатель: окно модели — 8 (не константа)",
               shallow._context == 8 and len(shallow._table) == 8,
               str(shallow._context))
        before = shallow.pairs()
        shallow.hear_stream("мороз")
        expect("307-двигатель: учёба идёт окном МОДЕЛИ",
               shallow.pairs() > before, "{}/{}".format(
                   shallow.pairs(), before))
        hidden, emb, context = neurosize.defaults()
        expect("307-двигатель: стартовая ёмкость прежним числом",
               (hidden, emb, context) == (40, 10, 12),
               "{}/{}/{}".format(hidden, emb, context))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 307 (порядок — как в докстринге модуля)."""
    check_capacity_in_file()
    check_raise_keeps_experience()
    check_emb_context_change()
    check_old_and_broken_files()
    check_migration_determinism()
    check_engine_reads_capacity()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    import sys

    sys.exit(1 if FAIL else 0)
