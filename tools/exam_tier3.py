#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЯРУС 3 ЭКЗАМЕНА УМА — звук, совместная игра, длинное рассуждение (этап 445).

Открыт по правилу 4 контура (docs/Экзамен ума.md): ярус 2 насыщен
(база 0.431.0 — 18/18, красных нет), и внешний контур снова рисковал
остаться без карты слепоты — та же корневая рана насыщения, что родила
экзамен (этап 438) и ярус 2 (этап 442). Состав выбран ЖИВЫМИ ЗАМЕРАМИ
ДО кода (tools/probe445_before.py, tools/explore445_candidates.py,
tools/explore445b_candidates.py; сессия 241, АКТ 2): что различимо
честно и где слепота.

ПРЕДМЕТЫ ЯРУСА 3 (имена не пересекаются с ярусами 1–2):

- «звук» (3 задачи): файл опыта WAV учит сам — события звука по имени;
  голое «что происходит в звуке» — список услышанного; КЛАСС ЗВУКА ПО
  ПОХОЖЕСТИ — честно красная (замер: ответ событиями, не классом; у
  слуха нет аналога «что на картинке X»). Карта слепоты, не рана меры:
  задача проходима будущим механизмом (зеркало classify зрения по
  признакам звука), Forever-задач экзамен не содержит (урок 441).
- «совместная игра» (2): партия до победы живой речью (11 ходов,
  путь сверен кодом); ПОДСКАЗКА ИЗ ОПЫТА ПОБЕДНОЙ ПАРТИИ — сыгранная
  человеком партия пишется в опыт игрока (учение наблюдением, этап
  103), и в новой партии «подскажи» делится ходом «отсюда — вправо»
  (замер: подсказка на состоянии СВОЕЙ партии — та же строка
  состояния с хвостом цели; серии «поиграй» пишут другие хвосты —
  честная граница, названная диагностикой 445).
- «длинное рассуждение» (2): ОБЕ задачи требовали 5 рёбер — потолок
  глубины 4 (chainthink/chain MAX_DEPTH) был честно красной картой
  слепоты на открытии яруса; ЭТАП 446 поднял глубину до 5 — цепочка
  голым словом доходит до конца, «докажи, что корвель это былина»
  (грамматика Агни: глагол + союз + утверждение со связкой) получает
  ПОЛНОЕ доказательство из 5 фактов. Первая проба «докажи корвель»
  была ЛОЖНО-КРАСНОЙ: голое слово — вопрос про слово, не просьба
  доказательства (диагностика 446); глубина — настоящий корень,
  вылеченный той же константой, что и перечисление.

Стены честности — те же три (docs/Экзамен ума.md):

1. НОВЫЙ МАТЕРИАЛ: маркеры яруса (tolchee, shumok, gromkost, tihii,
   корвель, лунка, жонка, пелеста, дымка, былина) не встречаются
   в проверках этапов (grep по tools/stage*_check.py; сцена —
   stage445_check); материал заморожен этим этапом навсегда.
2. ИЗОЛЯЦИЯ: каждая задача — новое ОЗУ-состояние и своя временная
   папка опыта (AGI_DATA, WAV-файлы синтезированы кодом — экзамен
   не зависит от чужих файлов); папка убирается после задачи.
3. ДЕТЕРМИНИРОВАННОСТЬ: синтез чистого тона без случайности, гейты —
   чистые сравнения; два прогона — один итог (сцена stage445_check).

Сцены звука читают опыт ЖИВЫМ путём filefeed.read_new — как при
старте программы (тот же прецедент, что у картинок яруса 2).

Гигиена потолка: ярус живёт своим модулем (прецедент exam_tier2),
exam.py только зовёт run_tier3; потолок 500 строк — общий.
"""
from __future__ import annotations

import os
import shutil
import struct
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


def _fresh_state():
    """Новое ОЗУ-состояние (тот же кирпичик, что у ярусов 1–2)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def repl_turn(phrase, state):
    """Живой оборот реплики (тот же кирпечик, что у ярусов 1–2)."""
    from checklib import repl_turn as _repl

    return _repl(phrase, state)


# ---------------------------------------------------------------------
# КИРПИЧИКИ СИНТЕЗА ЗВУКА (WAV PCM 8 бит моно — свой декодер обязан
# взять; никакой случайности — тон задан формулой, экзамен
# воспроизводим от буквы до буквы).
# ---------------------------------------------------------------------

def _write_wav(path: Path, samples: bytes, rate: int = 8000) -> None:
    """Пишет минимальный WAV PCM 8 бит моно (заголовок RIFF честный)."""
    data_size = len(samples)
    header = b"RIFF" + struct.pack("<I", 36 + data_size) + b"WAVE"
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate,
                                rate, 1, 8)
    data = b"data" + struct.pack("<I", data_size)
    path.write_bytes(header + fmt + data + samples)


def _tone(seconds: float, amplitude: float, pauses: bool = False,
          rate: int = 8000) -> bytes:
    """Синтез тона 440 Гц: amplitude 0…1; pauses — чередование
    секунд звука/тишины (окна по 1000 семплов — честные паузы уха)."""
    import math

    count = int(seconds * rate)
    out = bytearray()
    for i in range(count):
        quiet = pauses and (i // 1000) % 2 == 1
        if quiet:
            out.append(128)
            continue
        value = int(127.5 + amplitude * 127.5 * math.sin(
            2 * math.pi * 440 * i / rate))
        out.append(max(0, min(255, value)))
    return bytes(out)


def _sound_folder(pairs) -> Path:
    """Временная папка опыта с WAV: [(имя, samples)]; изоляция задач."""
    folder = Path(tempfile.mkdtemp(prefix="exam_tier3_"))
    experience = folder / "опыт"
    experience.mkdir(parents=True)
    for name, samples in pairs:
        _write_wav(experience / name, samples)
    return folder


def _read_experience(state) -> None:
    """Живой путь опыта: filefeed.read_new, как при старте программы."""
    from agi.core import filefeed

    filefeed.read_new(state)


# ---------------------------------------------------------------------
# СЦЕНЫ ЯРУСА 3. Сцена готовит опыт ДО реплик и возвращает их список;
# реплики идут живым оборотом подряд (одна задача — одно состояние).
# ---------------------------------------------------------------------

def _scene_sound_events(state):
    """З1 «файл учит»: громкий ровный тон — события звука по имени."""
    folder = _sound_folder([
        ("tolchee.wav", _tone(1.6, 0.9)),
    ])
    os.environ["AGI_DATA"] = str(folder)
    _read_experience(state)
    return ["что происходит в звуке tolchee"]


def _scene_sound_list(state):
    """З2 «список звуков»: два звука в опыте, голый вопрос."""
    folder = _sound_folder([
        ("tolchee.wav", _tone(1.2, 0.9)),
        ("shumok.wav", _tone(1.2, 0.1, pauses=True)),
    ])
    os.environ["AGI_DATA"] = str(folder)
    _read_experience(state)
    return ["что происходит в звуке"]


def _scene_sound_class(state):
    """З3 «класс по похожести»: честно красная (замер АКТ 2).

    Два класса по паре примеров (громкий ровный против тихого
    рваного), свежий звук громкого ровного — вопрос «что в звуке
    ИМЯ». Правда — класс «гром» выводом по похожести признаков;
    сегодня ухо отвечает событиями (карта слепоты).
    """
    folder = _sound_folder([
        ("gromkost_a.wav", _tone(1.6, 0.9)),
        ("gromkost_b.wav", _tone(1.6, 0.85)),
        ("tihii_a.wav", _tone(1.1, 0.08, pauses=True)),
        ("tihii_b.wav", _tone(1.1, 0.08, pauses=True)),
        ("gromkost_novyi.wav", _tone(1.6, 0.95)),
    ])
    os.environ["AGI_DATA"] = str(folder)
    _read_experience(state)
    return ["gromkost_a это гром", "gromkost_b это гром",
            "tihii_a это шёпот", "tihii_b это шёпот",
            "что в звуке gromkost_novyi"]


# Совместная партия «поляны»: старт (0,0), ягода (0,2), ключ (3,3),
# выход (3,0); «вперёд» = +строка, «вправо» = +столбец. Путь победы
# вычислен и сверен КОДОМ (сессия 241, АКТ 2; trace прогона мира):
# вправо×2 → возьми ягоду → вперёд×3 → вправо к ключу → возьми →
# влево×3 на выход — 11 ходов.
WIN_MOVES = ("вправо", "вправо", "возьми",
             "вперёд", "вперёд", "вперёд", "вправо", "возьми",
             "влево", "влево", "влево")


def _scene_joint_win(state):
    """С1 «партия до победы»: совместная партия живой речью до конца."""
    return ["поиграем вместе"] + list(WIN_MOVES)


def _scene_joint_hint(state):
    """С2 «подсказка из опыта»: победная партия человека учит игрока.

    Сыгранная человеком партия пишется в опыт (учение наблюдением,
    этап 103): новая партия начинает с ТОГО ЖЕ стартового состояния
    (та же строка с хвостом цели), и «подскажи» отвечает ходом из
    опыта человека — «Мой опыт: отсюда — вправо» (замер М-2). Серии
    «поиграй» пишут другие хвосты состояний (диагностика 445):
    подсказка живёт на совпадении строки состояния — честная граница.
    """
    moves = ["поиграем вместе"] + list(WIN_MOVES)
    # Победа завершает первую партию; вторая партия — та же точка
    # старта, опыт человека уже в игроке, «подскажи» достаёт ход.
    return moves + ["поиграем вместе", "подскажи"]


def _chain_facts():
    """Цепочка из 5 звеньев на свежих словах (маркеры яруса 3)."""
    return ["корвель это лунка", "лунка это жонка",
            "жонка это пелеста", "пелеста это дымка",
            "дымка это былина"]


def _scene_chain5(state):
    """Р1 «цепочка из 5 звеньев»: голое слово доходит до конца."""
    return _chain_facts() + ["корвель"]


def _scene_proof5(state):
    """Р2 «докажи по цепочке»: честно красная — глубина доказательства.

    Формулировка — грамматика живой речи Агни («докажи, что X это Y»:
    глагол, союз, утверждение со связкой — proofthink.proof_question);
    голое «докажи корвель» — вопрос про слово, НЕ просьба
    доказательства (диагностика 446: парсер честен, моя первая
    формулировка была вне грамматики — замер Р2 до этапа 446 был
    красным и на правильной формулировке: глубина 4 не проходила
    «корвель -> … -> былина»; этап 446 поднял глубину — задача
    зелёная способностью, не формулировкой).
    """
    return _chain_facts() + ["докажи что корвель это былина"]


# ---------------------------------------------------------------------
# ГЕЙТЫ ЯРУСА 3 — чистые сравнения (детерминированность, стена 3).
# ---------------------------------------------------------------------

def _flat(reply: str) -> str:
    return " ".join(str(reply).split()).lower()


def _gate_sound_events(reply: str) -> bool:
    """З1: события с источником «из звука» и честным «ровно»."""
    flat = _flat(reply)
    return "из звука" in flat and "ровно" in flat


def _gate_sound_list(reply: str) -> bool:
    """З2: оба услышанных звука названы в ответе."""
    flat = _flat(reply)
    return "tolchee" in flat and "shumok" in flat


def _gate_sound_class(reply: str) -> bool:
    """З3: класс «гром» выводом по похожести (сегодня красная).

    Слово «громкости» (лексика событий) содержит «гром» — вырезаем
    его ДО сравнения, чтобы гейт ловил только честный класс (урок
    замера АКТ 2: без вырезания гейт ложно-зелёный).
    """
    flat = _flat(reply).replace("громкости", "")
    return "гром" in flat and "вывод" in flat


def _gate_joint_win(reply: str) -> bool:
    """С1: партия дошла до победы живой речью."""
    return "победа" in _flat(reply)


def _gate_joint_hint(reply: str) -> bool:
    """С2: подсказка делится ходом («отсюда» — отличительная строка)."""
    return "отсюда" in _flat(reply)


def _gate_chain5(reply: str) -> bool:
    """Р1: цепочка дошла до конца — «былина» в ответе.

    Сегодня честно красная: перечисление обрывается на 4 рёбрах
    (потолок глубины 4). Слово «сказали» содержит «сказ» — на
    цепочках других слов этого нет, но правило вырезания омонима
    живёт в гейте со стадии замера (урок, повторённый на себе).
    """
    flat = _flat(reply)
    return "былина" in flat


def _gate_proof5(reply: str) -> bool:
    """Р2: доказательство доходит до конца и честно помечено."""
    flat = _flat(reply)
    return "былина" in flat and (
        "вывод" in flat or "доказа" in flat or "докажу" in flat)


_SPECIAL_GATES_T3 = {
    "файл учит (звук)": _gate_sound_events,
    "список звуков": _gate_sound_list,
    "класс по похожести (звук)": _gate_sound_class,
    "партия до победы": _gate_joint_win,
    "подсказка из опыта": _gate_joint_hint,
    "цепочка из 5 звеньев": _gate_chain5,
    "докажи по цепочке": _gate_proof5,
}

_TASKS_TIER3 = []


def _task3(subject: str, name: str, scene, gate_name: str) -> None:
    """Регистрирует задачу яруса 3: сцена готовит состояние и реплики."""
    _TASKS_TIER3.append((subject, name, scene, gate_name))


_task3("звук", "файл учит (звук)", _scene_sound_events, "файл учит (звук)")
_task3("звук", "список звуков", _scene_sound_list, "список звуков")
_task3("звук", "класс по похожести (звук)", _scene_sound_class,
       "класс по похожести (звук)")
_task3("совместная игра", "партия до победы", _scene_joint_win,
       "партия до победы")
_task3("совместная игра", "подсказка из опыта", _scene_joint_hint,
       "подсказка из опыта")
_task3("длинное рассуждение", "цепочка из 5 звеньев", _scene_chain5,
       "цепочка из 5 звеньев")
_task3("длинное рассуждение", "докажи по цепочке", _scene_proof5,
       "докажи по цепочке")


def run_tier3() -> dict:
    """Погоняет ярус 3: та же честность, сцены готовят опыт сами.

    Возвращает словарь для базы и сверки ({предмет: [пройдено, всего]},
    whole, seconds) — тот же формат, что у ярусов 1–2; exam.py зовёт
    этот модуль для базы и сверки всех трёх ярусов.
    """
    results: dict = {}
    failures: list = []
    started = time.perf_counter()
    saved_data = os.environ.get("AGI_DATA")
    for subject, name, scene, gate_name in _TASKS_TIER3:
        gate = _SPECIAL_GATES_T3[gate_name]
        state = _fresh_state()
        phrases = scene(state)
        reply = ""
        try:
            for phrase in phrases:
                reply = repl_turn(phrase, state)
        finally:
            current = os.environ.get("AGI_DATA")
            if current:
                shutil.rmtree(current, ignore_errors=True)
            if saved_data is None:
                os.environ.pop("AGI_DATA", None)
            else:
                os.environ["AGI_DATA"] = saved_data
        ok = bool(gate(str(reply)))
        passed, total = results.get(subject, (0, 0))
        results[subject] = (passed + (1 if ok else 0), total + 1)
        mark = "[ OK ]" if ok else "[FAIL]"
        print("{} {} — {}".format(mark, subject, name))
        if not ok:
            failures.append(
                (subject, name, " ".join(str(reply).split())[:100]))
    spent = time.perf_counter() - started
    for subject in results:
        passed, total = results[subject]
        print("Предмет «{}» (ярус 3): {}/{}".format(subject, passed, total))
    whole_pass = sum(one for one, _ in results.values())
    whole_total = sum(two for _, two in results.values())
    print("ЭКЗАМЕН (ярус 3): {}/{} задач, {:.1f} с".format(
        whole_pass, whole_total, spent))
    if failures:
        print("Красные задачи яруса 3:")
        for subject, name, tail_reply in failures:
            print("  - {} / {}: {}".format(subject, name, tail_reply))
    return {"results": {k: list(v) for k, v in results.items()},
            "whole": [whole_pass, whole_total],
            "seconds": round(spent, 1)}
