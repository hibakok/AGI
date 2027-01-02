# -*- coding: utf-8 -*-
"""Проверка этапа 565 — ШКОЛА ЧТЕНИЯ: КОРА УЧИТСЯ ВЫБИРАТЬ ОТВЕТ В ЗАЗЕМЛЕНИИ.

Что доказывает (только ОЗУ; --quick — около 3 минут, полный — около 4 минуты):
1. Орган (agi/mind/school.py) строит уроки из пар памяти чтения ума: верный ответ есть среди
   строк заземления и стоит на разных местах; среди отвлекающих — строки о том же предмете
   (их даёт поиск чтения по словам вопроса); урок вмещается в окно коры.
2. Урок школы шагается ЧИСТЫМ окном и не трогает кольцо повтора (буфер, кольцо и счётчик
   услышанного без изменений; шаг ума растёт на один).
3. Школа учит выбирать: после уроков (с естественным потоком между ними, как в жизни) голос
   коры по заземлению «верная строка + строка о том же предмете + две случайные» воспроизводит
   верную строку слово в слово не реже ПОРОГ из пар; контроль без школы (столько же шагов
   потока) — не выше КОНТРОЛЬ.
4. Живая цепочка: пары, услышанные умом по ролям (как чужой диалог искателя), становятся
   уроками через mind.rehearse; мера «уроков чтения» растёт.

Запуск: python3 tools/stage565_check.py [--quick] (или tools/stagerun.py 565).
"""
from __future__ import annotations

import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

from checklib import FAIL, PASS, expect   # noqa: E402

from scripts.bench555_cortex import SMALL   # noqa: E402
from scripts import probe565_school as probe   # noqa: E402

QUICK = 6000            # уроков в быстрой проверке
FULL = 8000             # уроков в полной проверке
ПОРОГ = {"точно": 0.5, "выбор": 0.5}      # доли виденных пар, ниже которых школа не работает
КОНТРОЛЬ = 0.2           # доля точных в контроле «только поток», выше которой мера ничего не доказывает


def organ_checks() -> None:
    """1–2: орган строит правильные уроки и не трогает кольцо повтора."""
    from agi.mind.deep import Deep
    from agi.mind.mind import Mind
    from agi.mind.school import GROUND_LINES
    subjects, facts, asks, avoid = probe.corpus(565)
    mind = Mind()
    mind.deep = Deep(mind.lex, SMALL)
    probe.feed(mind, facts, asks)
    expect("пар в чтении хватает для школы (ready)", mind.school.ready() and len(mind.reading.replies) == 2 * len(subjects))
    places, same, fits, marks = [0] * GROUND_LINES, 0, 0, []
    for _ in range(40):
        ground, question, answer = mind.school.build()
        texts = [text_in for _mark, text_in in ground]
        places[texts.index(answer)] += 1
        subject = question.split()[-1].rstrip("?")
        same += int(any(t != answer and subject in t for t in texts))
        fits += int(sum(len(probe.mind_text.tokens(t)) for t in texts) + len(probe.mind_text.tokens(question)) + len(probe.mind_text.tokens(answer)) + 2 * len(texts) + 6 <= mind.deep.cfg.ctx + 1)
        marks.append(all(mark == "r:ф" for mark, _t in ground))
    expect("заземление урока — строками файла опыта (r:ф)", all(marks) and len(marks) == 40)
    expect("верный ответ стоит в заземлении на разных местах (не только первым)", places[0] < 40 and places[-1] > 0)
    expect("среди отвлекающих есть строки о том же предмете (трудные)", same >= 20)
    expect("урок вмещается в окно коры", fits == 40)
    before = (len(mind.deep.buf), len(mind.deep.ring), mind.deep.heard, mind.deep.steps)
    expect("урок шагнут", mind.school.lesson())
    after = (len(mind.deep.buf), len(mind.deep.ring), mind.deep.heard, mind.deep.steps)
    expect("чистый шаг: буфер, кольцо и счётчик услышанного не тронуты, шаг ума +1", after[:3] == before[:3] and after[3] == before[3] + 1)
    expect("счётчик уроков школы растёт", mind.school.lessons == 1)
    from agi.mind.reading import Reading
    bare = type("M", (), {})()                      # ум-заглушка: только память чтения
    bare.reading = Reading(mind.lex)
    bare.deep = mind.deep
    quiet = type(mind.school)(bare)
    for text_in in [text_in for pair in facts.values() for text_in in pair][:16]:   # текст без диалогов — пар нет
        bare.reading.add([(mind.lex.id(n), n) for n, _k in probe.mind_text.tokens(text_in)], "файл", text_in)
    expect("школа без пар молчит (текст без диалогов пар не даёт)", not quiet.ready() and quiet.build() is None)


def main() -> int:
    began = time.monotonic()
    print("Проверка этапа 565 — школа чтения: кора выбирает ответ в заземлении")
    organ_checks()
    point = QUICK if "--quick" in sys.argv[1:] else FULL
    taught = probe.measure(SMALL, [point], school=True, natural=True)[0]
    plain = probe.measure(SMALL, [point], school=False, natural=True)[0]
    seen, fresh = taught["виденные"], taught["новые"]
    print("  школа + поток, {} уроков ({} шагов): виденные точно {}/{} чужая {}/{} выбор {}/{} | новые точно {}/{} выбор {}/{}".format(
        taught["уроков"], taught["шагов"], seen["точно"], 2 * probe.SEEN, seen["чужая"], 2 * probe.SEEN, seen["выбор"], 2 * probe.SEEN,
        fresh["точно"], 2 * probe.NOVEL, fresh["выбор"], 2 * probe.NOVEL))
    print("  контроль только поток, {} шагов: виденные точно {}/{} выбор {}/{} | новые точно {}/{}".format(
        plain["шагов"], plain["виденные"]["точно"], 2 * probe.SEEN, plain["виденные"]["выбор"], 2 * probe.SEEN,
        plain["новые"]["точно"], 2 * probe.NOVEL))
    for key in ("точно", "выбор"):
        expect("школа: доля «{}» виденных пар не ниже {} ({} из {})".format(key, ПОРОГ[key], seen[key], 2 * probe.SEEN),
               seen[key] >= ПОРОГ[key] * 2 * probe.SEEN)
    expect("школа выбирает верную строку, а не соседнюю о том же предмете (чужих меньше верных)", seen["чужая"] < seen["выбор"])
    expect("контроль без школы: точных не выше {} ({} из {})".format(КОНТРОЛЬ, plain["виденные"]["точно"], 2 * probe.SEEN),
           plain["виденные"]["точно"] <= КОНТРОЛЬ * 2 * probe.SEEN)
    expect("школа даёт больше точных ответов, чем поток без школы", seen["точно"] > plain["виденные"]["точно"])
    print("  новые предметы (не были в парах): точно {}/{} — мера переноса, порога нет (честно)".format(fresh["точно"], 2 * probe.NOVEL))
    from agi.mind.mind import Mind
    subjects, facts, asks, avoid = probe.corpus(565)
    live = Mind()
    live.hear_items([("w:привет", "w")], "агни", remember=False, bulk=True)
    probe.feed(live, facts, asks)
    steps = live.deep.steps
    live.rehearse(0.4)
    expect("живая цепочка: сон паузы (rehearse) шагает уроки школы из услышанных пар", live.school.lessons > 0 and live.deep.steps > steps)
    expect("мера «уроков чтения» в статусе ума", live.status()["уроков чтения"] == live.school.lessons)
    print("stage565: проверок %d, провалов %d, %.0f с" % (len(PASS) + len(FAIL), len(FAIL), time.monotonic() - began))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())


def run_all() -> None:
    """Все проверки этапа 565 (реестр tools/stages.py; ярус CI — полный прогон)."""
    main()
