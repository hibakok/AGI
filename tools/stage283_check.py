# -*- coding: utf-8 -*-
"""Проверки этапа 283: честность генерационной сверки (шаг 5 — песчаный час).

Этап родила живая проба ДО кода (tools/probe283_before.py, заморожена
той же сессией): сверка поколений tools/gencmp.py НИКОГДА не импорти-
ровала «прошлую версию» — дочерний процесс импортировал checklib
первым, а checklib вставлял корень ТЕКУЩЕГО репозитория в начало
sys.path (гигиена этапа 9); cwd в путь не входит вовсе. Маркер
импорта прошлей версии не появлялся, ответы сторон были дословно
равны — сверка молча сравнивала код сам с собой (docstring обещал
«код импортирован из распакованной папки, никакой симуляции» —
симуляция и была; все прошлые полные прогоны фиктивны).

Закрыто этапом 283 (0.274.0), шаг 5 столпа «Поглощение порождением»:
дочерний процесс gencmp ставит СВОЮ папку кода (os.getcwd() — корень
прошлой версии или текущий репозиторий, его назначил родитель) в
sys.path НА ВТОРУЮ позицию и импортирует agi ПЕРВЫМ (кэш sys.modules
держит подмодули того же пакета); папка скрипта (tools/ текущего
кода) остаётся ПЕРВОЙ для checklib и fuzz — генератор реплик один
на обе стороны. Честный итог песчаного часа (полная сверка с этапом
276 — 0.267.0, последняя версия без поглощения): 600 реплик совпали,
падений нет, потерянных ответов нет, время 6.47 с -> 6.61 с (в норме);
на корпусе порождением отвечено 111 из 600 реплик (у прошлей — ноль:
механизма не было).

Что проверяется:

1. ИМПОРТ ПРОШЛОЙ ВЕРСИИ: фальшивая прошлая версия (копия текущего
   agi/ с маркером-следом в state.py) — после прогона сверкой маркер
   ЕСТЬ: её agi импортировался (до этапа — не появлялся вовсе).
2. ПОВЕДЕНИЕ ПРОШЛОЙ ВЕРСИИ: реплика-маркер, перекрывающая turn
   в конце repl.py, звучит ВСЕМИ ответами «прошлой» стороны — работает
   именно её код (до этапа — 0 из 12, ответы были дословно текущими).
3. ГЕНЕРАТОР РЕПЛИК ОДИН НА ОБОИХ: реплики сторон совпадают дословно
   (одно зерно — одинаковые фразы; сверять можно только это).
4. ПОЛОВИННЫЙ РЕЖИМ ЖИВ: текущий код без --past замеряется как прежде
   (реплики есть, падений нет).

Запуск: python tools/stage283_check.py (или из selfcheck).
"""
from __future__ import annotations

import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import expect  # noqa: E402
from gencmp import _run_side, _unpack_past  # noqa: E402

# Реплика-маркер фальшивой прошлей версии: перекрывает turn в конце
# repl.py (последнее определение побеждает) — дочерний процесс обязан
# отвечать ею, если импортирован ИМЕННО её agi.
MARK_REPLY = "маркер прошлой версии"

COUNT = 10
SEED = 283


def _fake_past(work: Path) -> Path:
    """Фальшивая прошлая версия: копия текущего agi/ с двумя маркерами.

    Маркеры честны: (1) конец state.py пишет файл-след при ИМПОРТЕ;
    (2) конец repl.py перекрывает turn репликой-маркером. Архив —
    как GitHub (папка с agi/ внутри zip).
    """
    fake = work / "fakepast"
    fake.mkdir(parents=True)
    shutil.copytree(ROOT / "agi", fake / "agi")
    marker = work / "marker.txt"
    state = fake / "agi" / "core" / "state.py"
    state.write_text(
        state.read_text(encoding="utf-8")
        + "\n\n# МАРКЕР ПРОВЕРКИ 283: след импорта\n"
        "open({!r}, 'w').write('past agi imported')\n".format(str(marker)),
        encoding="utf-8")
    repl = fake / "agi" / "console" / "repl.py"
    repl.write_text(
        repl.read_text(encoding="utf-8")
        + "\n\n# МАРКЕР ПРОВЕРКИ 283: перекрывает turn репликой-маркером\n"
        "def turn(text, state):\n    return {!r}\n".format(MARK_REPLY),
        encoding="utf-8")
    archive = work / "fakepast.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        for one in fake.rglob("*"):
            if one.is_file():
                zf.write(one, one.relative_to(work))
    return archive


def check_past_imported() -> None:
    """1–3: импорт, поведение и один генератор — сверка честна."""
    work = Path(tempfile.mkdtemp(prefix="stage283_"))
    try:
        archive = _fake_past(work)
        marker = work / "marker.txt"
        marker.unlink(missing_ok=True)
        current = _run_side("текущий код", None, COUNT, SEED)
        past_dir = _unpack_past(archive)
        past = _run_side("прошлый код", past_dir, COUNT, SEED)
        expect("283-честность: обе стороны без падений",
               not current.get("падения") and not past.get("падения"),
               "{}/{}".format(current.get("падения"), past.get("падения")))
        expect("283-честность: маркер импорта прошлей версии появился",
               marker.exists(), "аги прошлей версии не импортировался")
        marked = sum(1 for one in past.get("ответы", [])
                     if MARK_REPLY in one)
        expect("283-честность: «прошлая» отвечает репликой-маркером",
               past.get("ответы") and marked == len(past.get("ответы", [])),
               "{} из {}".format(marked, len(past.get("ответы", []))))
        expect("283-честность: реплики сторон совпадают (одно зерно)",
               past.get("реплики") == current.get("реплики"),
               "зёрна разошлись")
        expect("283-честность: ответы сторон различны (код разный)",
               past.get("ответы") != current.get("ответы"),
               "обе стороны крутили один код")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def check_half_mode() -> None:
    """4: половинный режим — текущий код меряется без --past."""
    current = _run_side("текущий код", None, COUNT, SEED)
    expect("283-половинный: текущий код отвечает без прошлей стороны",
           current.get("реплик", 0) == COUNT and not current.get("падения"),
           "реплик {}, падений {}".format(current.get("реплик", 0),
                                          current.get("падения")))


def run_all() -> None:
    """Все проверки этапа 283 (порядок — как в докстринге)."""
    check_past_imported()
    check_half_mode()


if __name__ == "__main__":
    run_all()
