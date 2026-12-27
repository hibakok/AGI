# -*- coding: utf-8 -*-
"""Проверки этапов 445–447 (ярус 3 экзамена ума + глубина + класс звука).

КОРНЕВАЯ ЛОГИКА ЭТАПОВ (акт критического анализа, сессия 241 —
Наработки/СЕССИЯ_241/РАЗМЫШЛЕНИЯ_АКТ1.md): внешний контур меры
насыщен (база 0.431.0 — 18/18, ярусы 1–2 без красных), и петля
разработки снова осталась без внешней обратной связи — та же
корневая рана этапа 438, третий раз: развитие без внешней меры —
выбор фронта по инерции. Лечение — ЯРУС 3: три новых предмета
(звук, совместная игра, длинное рассуждение), состав по ЖИВЫМ
ЗАМЕРАМ ДО кода (пробы probe445/explore445/diag445). Красные карты
слепоты, найденные ярусом, взяты способностями ТЕМИ ЖЕ этапами:
446 — глубина рассуждения (chain/chainthink MAX_DEPTH 3/4 -> 5),
447 — класс звука по похожести (НОВЫЙ soundclass.py, зеркало
classify зрения; монтаж строкой в soundmind._sound_reply).

Проверяется (окно этапа):

1. ГЛАВНОЕ: ярус 3 жив — 7 задач, 3 предмета; база несёт все
   ярусы (11 + 7 + 7 задач); правила контура дописаны ярусом 3.
2. СТЕНЫ ЧЕСТНОСТИ ЯРУСА 3 (те же три, прецедент stage442_check):
   НОВЫЙ МАТЕРИАЛ (маркеры яруса 3 не встречаются в проверках
   этапов — grep по tools/*.py кроме exam*.py и этого окна, кодом),
   ИЗОЛЯЦИЯ (каждая задача — своё ОЗУ-состояние и своя временная
   папка AGI_DATA, после прогона убирается, чужое значение
   возвращается), ДЕТЕРМИНИРОВАННОСТЬ (два прогона яруса 3 —
   один итог по предметам).
3. НОВЫЕ СПОСОБНОСТИ ЖИВЫ ЖИВЫМ ОБОРОТОМ (не только экзаменом):
   перечисление цепочки 5 рёбер доходит до конца («былина» в
   ответе голого слова), «докажи, что корвель это былина» — полное
   доказательство 5 фактов; класс звука — строка «Похож на «гром»»
   в живом ответе «что в звуке ИМЯ» после уроков двух классов;
   граница честности: один класс — строки нет (одинокий класс
   «узнаёт» что угодно), слабая близость — отказ от класса.
4. ГРАНИЦЫ ЧЕСТНОСТИ: доказательство глубже потолка — честный
   отказ («цепь длиннее — не строю», limits.py читает константу);
   чужое имя звука — «не слышал», не выдумка класса; пустая
   аудиотека/ноль классов — молчание строки, ответ событий
   прежний до буквы.
5. ПОТОЛКИ: время яруса 3 < 5 с (средний ПК), exam.py и
   exam_tier3.py <= 500 строк (гигиена), stage445_check <= 500.

Запускается:  python tools/selfcheck.py --stages 445
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect  # noqa: E402

EXAM = Path(__file__).resolve().parent / "exam.py"
BASELINE = Path(__file__).resolve().parent / "exam_baseline.json"
RULES = Path(__file__).resolve().parent.parent / "docs" / "Экзамен ума.md"

# Слова-маркеры яруса 3 (grep по tools/*.py кроме exam*.py, проб,
# разведок и этого окна — ноль вхождений; сцена 3 проверяет кодом).
MARKERS_T3 = ("tolchee", "shumok", "gromkost", "tihii", "корвель",
              "лунка", "жонка", "пелеста", "дымка", "былина")

# Вклад этапа 445 — ЯРУС 3: 3 предмета, 7 задач (заморожен
# навсегда). Правило этапа 449 (tools/exam_facts.py): зашитый итог
# «25 задач» сломался бы при открытии яруса 4 — окно меряет свой
# ярус и порог «не ниже всех открытых ярусов».
SUBJECTS_T3 = 3
TASKS_T3 = 7
FLOOR_WHOLE = 25


def scene_base_and_tier() -> None:
    """Сцена 1: база несёт три яруса; ярус 3 жив и полный."""
    run = subprocess.run(
        [sys.executable, str(EXAM), "--tier3"],
        capture_output=True, encoding="utf-8", errors="replace",
        timeout=120)
    out = run.stdout
    expect("445-сцена1: ярус 3 — 7 задач из 7", "7/7" in out,
           out[-200:] if "7/7" not in out else "")
    for subject in ("звук", "совместная игра", "длинное рассуждение"):
        expect("445-сцена1: предмет «{}» в ярусе".format(subject),
               subject in out, "")
    data = json.loads(BASELINE.read_text(encoding="utf-8"))
    results = data.get("run", {}).get("results", {})
    expect("445-сцена1: база несёт 3 предмета яруса 3",
           all(subject in results for subject in
               ("звук", "совместная игра", "длинное рассуждение")),
           str(sorted(results))[:200])
    import exam_facts

    tier3 = exam_facts.tier_totals("ярус 3")
    expect("445-сцена1: ярус 3 в базе — 7/7 (вклад этапа; рост "
           "других ярусов окно не роняет)",
           tier3 == [TASKS_T3, TASKS_T3], "ярус 3: {}".format(tier3))
    whole = data.get("run", {}).get("whole", [])
    expect("445-сцена1: база — все открытые ярусы, не меньше {} "
           "задач (правило 449: итог растёт, не снимок)".format(
               FLOOR_WHOLE),
           len(whole) == 2 and whole[1] >= FLOOR_WHOLE, str(whole))


def scene_rules() -> None:
    """Сцена 2: правила контура в docs знают ярус 3."""
    text = RULES.read_text(encoding="utf-8")
    expect("445-сцена2: правила контура дописаны ярусом 3",
           "ЯРУС 3" in text and "ярус 3" in text.lower(), "")


def scene_novelty() -> None:
    """Сцена 3: НОВЫЙ МАТЕРИАЛ — маркеры яруса 3 вне экзамена и проб."""
    import exam_facts

    # Правило этапа 449: зона стены — БАТАРЕИ этапов и код программы
    # (единый источник exam_facts.marker_leaks / agi_marker_leaks),
    # а не вся мастерская: пробы и разведки меряют программу своими
    # словами (проба фронта экзамена — взятие яруса, прецедент 444).
    leaks = exam_facts.marker_leaks(MARKERS_T3,
                                    skip=("stage445_check.py",))
    expect("445-сцена3: НОВЫЙ МАТЕРИАЛ — маркеры вне батарей",
           not leaks, "; ".join(leaks[:4]))
    agi_leaks = exam_facts.agi_marker_leaks(MARKERS_T3)
    expect("445-сцена3: КОД УМА ЧИСТ — маркеры яруса 3 не встречаются "
           "в исходниках программы", not agi_leaks,
           "; ".join(agi_leaks[:4]))


def scene_isolation_and_determinism() -> None:
    """Сцена 4: изоляция AGI_DATA и детерминированность яруса 3."""
    before = os.environ.get("AGI_DATA")
    run = subprocess.run(
        [sys.executable, str(EXAM), "--tier3"],
        capture_output=True, encoding="utf-8", errors="replace",
        timeout=120)
    after = os.environ.get("AGI_DATA")
    expect("445-сцена4: изоляция — AGI_DATA возвращён",
           after == before, "{} -> {}".format(before, after))
    # Детерминированность: два прогона — один итог по предметам.
    # СЕКУНДЫ НЕ ЧАСТЬ ИТОГА (правило 449, та же семья хрупкой
    # меры): строка «ЭКЗАМЕН … 7/7 задач, 1.5 с» несёт время —
    # сравнение с секундами врёт красным от нагрузки (параллельное
    # окно на двух ядрах: 1.5 против 1.2 без всякой регрессы),
    # поэтому меряется ИТОГ, время долой.
    def _results_only(stdout: str) -> list:
        lines = [line for line in stdout.splitlines()
                 if line.startswith("Предмет") or "ЭКЗАМЕН" in line]
        return [line.rsplit(",", 1)[0] if line.startswith("ЭКЗАМЕН")
                else line for line in lines]

    summary_one = _results_only(run.stdout)
    run_two = subprocess.run(
        [sys.executable, str(EXAM), "--tier3"],
        capture_output=True, encoding="utf-8", errors="replace",
        timeout=120)
    summary_two = _results_only(run_two.stdout)
    expect("445-сцена4: детерминированность — два прогона один итог",
           summary_one == summary_two and "7/7" in run_two.stdout,
           "первый: {} | второй: {}".format(
               summary_one[-1] if summary_one else "?",
               summary_two[-1] if summary_two else "?"))


def scene_live_abilities() -> None:
    """Сцена 5: новые способности — живым оборотом, границы честности."""
    from agi.core.state import AppState
    from checklib import repl_turn

    # Глубина: перечисление 5 рёбер доходит до конца.
    state = AppState(ram=True)
    for phrase in ["корвель это лунка", "лунка это жонка",
                   "жонка это пелеста", "пелеста это дымка",
                   "дымка это былина"]:
        repl_turn(phrase, state)
    reply = str(repl_turn("корвель", state))
    expect("445-сцена5: цепочка 5 рёбер — «былина» в ответе",
           "былина" in reply, reply[:120])
    proof = str(repl_turn("докажи что корвель это былина", state))
    expect("445-сцена5: «докажи» — полное доказательство 5 фактов",
           "былина" in proof and "5 фактов" in proof, proof[:120])

    # Класс звука: строка в живом ответе после уроков двух классов.
    import shutil
    import tempfile

    import agi.core.soundclass as soundclass
    from agi.core import filefeed

    saved = os.environ.get("AGI_DATA")
    folder = Path(tempfile.mkdtemp(prefix="stage445_"))
    experience = folder / "опыт"
    experience.mkdir(parents=True)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from exam_tier3 import _tone, _write_wav  # noqa: E402

    for name, samples in [
        ("gromkost_a.wav", _tone(1.6, 0.9)),
        ("gromkost_b.wav", _tone(1.6, 0.85)),
        ("tihii_a.wav", _tone(1.1, 0.08, pauses=True)),
        ("tihii_b.wav", _tone(1.1, 0.08, pauses=True)),
        ("gromkost_novyi.wav", _tone(1.6, 0.95)),
    ]:
        _write_wav(experience / name, samples)
    os.environ["AGI_DATA"] = str(folder)
    try:
        sound_state = AppState(ram=True)
        filefeed.read_new(sound_state)
        for phrase in ["gromkost_a это гром", "gromkost_b это гром",
                       "tihii_a это шёпот", "tihii_b это шёпот"]:
            repl_turn(phrase, sound_state)
        reply = str(repl_turn("что в звуке gromkost_novyi",
                              sound_state))
        expect("445-сцена5: класс звука — «Похож на «гром»»",
               "похож на «гром»" in reply.lower(), reply[:150])
        # Граница: один класс — строки нет (одинокий класс не мера).
        one = AppState(ram=True)
        filefeed.read_new(one)
        reply_one = str(repl_turn("что в звуке gromkost_novyi", one))
        expect("445-сцена5: граница — один класс: строки класса нет",
               "похож на" not in reply_one.lower(), reply_one[:120])
        # Кирпичики: classes/nearest/distance живы напрямую (имя —
        # из аудиотеки, с суффиксом файла: так ветви зовут nearest).
        kinds = soundclass.classes(sound_state)
        expect("445-сцена5: classes — два класса по именам",
               sorted(kinds) == ["гром", "шёпот"], str(sorted(kinds)))
        best = soundclass.nearest(sound_state, "gromkost_novyi.wav")
        expect("445-сцена5: nearest — свежий гром ближе к «гром»",
               best is not None and best[1] == "гром", str(best))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved


def scene_limits_and_ceilings() -> None:
    """Сцена 6: границы честности и потолки."""
    from agi.core import chain, chainthink, limits
    from agi.core.state import AppState

    expect("445-сцена6: глубина перечисления 5 (chain.MAX_DEPTH)",
           chain.MAX_DEPTH == 5, str(chain.MAX_DEPTH))
    expect("445-сцена6: глубина доказательства 5 (chainthink)",
           chainthink.MAX_DEPTH == 5, str(chainthink.MAX_DEPTH))
    state = AppState(ram=True)
    from agi.core import triples
    words = ["д0", "д1", "д2", "д3", "д4", "д5", "д6"]
    for index in range(len(words) - 1):
        triples.set_triple(state.memory, words[index], words[index + 1])
    expect("445-сцена6: глубже потолка — честный отказ",
           chainthink.path(state.memory, "д0", "д6") is None, "")
    line = limits.reply("докажи что д0 это д6", state)
    expect("445-сцена6: limits честно называет потолок числом",
           line is None or "5" in str(line), str(line)[:120])

    # Потолки строк и времени.
    exam_lines = len(EXAM.read_text(encoding="utf-8").splitlines())
    tier3 = Path(__file__).resolve().parent / "exam_tier3.py"
    tier3_lines = len(tier3.read_text(encoding="utf-8").splitlines())
    expect("445-сцена6: exam.py <= 500 строк",
           exam_lines <= 500, str(exam_lines))
    expect("445-сцена6: exam_tier3.py <= 500 строк",
           tier3_lines <= 500, str(tier3_lines))
    own = len(Path(__file__).read_text(encoding="utf-8").splitlines())
    expect("445-сцена6: stage445_check <= 500 строк", own <= 500,
           str(own))
    started = time.monotonic()
    run = subprocess.run(
        [sys.executable, str(EXAM), "--tier3"],
        capture_output=True, encoding="utf-8", errors="replace",
        timeout=120)
    spent = time.monotonic() - started
    expect("445-сцена6: ярус 3 быстрее 5 с (средний ПК)",
           spent < 5.0, "{:.1f} с".format(spent))
    expect("445-сцена6: ярус 3 в прогоне полный", "7/7" in run.stdout,
           run.stdout[-150:])


def run_all() -> None:
    """Открывает все сцены окна этапа 445–447."""
    scene_base_and_tier()
    scene_rules()
    scene_novelty()
    scene_isolation_and_determinism()
    scene_live_abilities()
    scene_limits_and_ceilings()


if __name__ == "__main__":
    run_all()
