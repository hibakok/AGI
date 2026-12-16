# -*- coding: utf-8 -*-
"""Проверки этапа 280: полнота порождения.

Этап родила живая проба ДО кода (tools/probe280_before.py, заморожена
сессией этапа 279 — три измеренных блокера): длинные ответы (сводки)
были невоспроизводимы В ПРИНЦИПЕ — цепь модели себя учила только
ПЕРВУЮ строку ответа, у прохода не было СИГНАЛА КОНЦА (граница
ответа переходилась в слова следующей реплики), а валюта двойника
(весь ответ) несла ПОВТОРЫ, которые walk срезал (этап 276).

Закрыто этапом 280 (0.271.0), шаг 4 столпа «Поглощение порождением»
(уровень 10): ownmodel.done учит цепь ВСЕМИ строками ответа и кончает
её ЗНАКОМ КОНЦА (END — внутренний токен «отв:конец»; хвост модели
кончается им, переход «END -> первое слово» сеет начало следующего
ответа), walk останавливается, когда лучший кандидат — знак конца,
повтор ДОПУСТИМ (срезается только тавтология подряд), потолок
TWIN_STEPS поднят 10 -> 12 (потолок WORD_CAP субстрата — валюта
всего ответа длиннее не бывает). Поглощение получило СВОЙ вид
(«поглощение порождением», было «прочее» — остаток № 2 ревизии 79:
методстат и склад исходов видели забранную работу чужим мусорным
видом).

Что проверяется:

1. ВСЕ СТРОКИ УЧАТСЯ: слова поздних строк живого ответа — в цепи
   «отв:» (прежде — только первая строка), знак конца — в цепи.
2. ЗНАК КОНЦА ОСТАНАВЛИВАЕТ ПРОХОД: выученный ответ воспроизводится
   РОВНО целиком (сверка True) — конец ответа останавливает проход.
3. ГРАНИЦА НЕ ПЕРЕХОДИТСЯ: проход от хвоста приветствия после урока
   не несёт слов урока (конец ответа — сигнал, не обычная пара).
4. ПОВТОР ДОПУСТИМ: циклический индекс излучает повторы до потолка
   (прежний walk срезал всё порождённое), тавтология подряд срезана,
   знак конца словом не звучит.
5. ПОТОЛОК ДОСТАЁТ ВАЛЮТУ: TWIN_STEPS не короче потолка валюты
   (WORD_CAP субстрата) — полный ответ не недостижим по определению.
6. КРИВАЯ ПРИВЕТСТВИЯ ЦЕЛА: [0, 0, 1, 2, 3, 4, 5, 6], 8-я встреча —
   порождение (регресс-страховка шагов 276–279).
7. СВОДКА ЧЕСТНА: факты живы, дословных нет (разрешение повторов —
   дело ВЕКТОРОВ, не структуры), вид не готов — работа за ветвью.
8. ВИД ПОГЛОЩЕНИЯ: ответ поглощённого вида — «поглощение
   порождением», не «прочее» (остаток № 2 ревизии 79).
9. ДЕТЕРМИНИЗМ: одинаковый опыт — одинаковая мера.

Запуск: python tools/stage280_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_all_lines_learned() -> None:
    """1: поздние строки живого ответа учит цепь «отв:»."""
    from agi.core import absorbtwin, ownmodel

    state = _fresh()
    repl_learn("мурена — это рыба", state)
    reply, _, _ = repl_learn("что ты знаешь про мурену", state)
    first = absorbtwin._reply_words(state.embed, reply.splitlines()[0])
    later = [word for word in absorbtwin._reply_words(state.embed, reply)
             if word not in first]
    mark = ownmodel.OwnModel.MARK
    learned = [word for word in later
               if mark + word in state.embed._vocab]
    expect("280-полнота: поздние строки учены цепью (все)",
           later and learned == later,
           "не учены: {}".format([w for w in later
                                  if w not in learned]))
    ends = [word for word in state.embed._vocab
            if ownmodel.OwnModel.is_end(word)]
    expect("280-полнота: знак конца живёт в цепи (несёт вид)",
           any(word.endswith(":сводка") for word in ends),
           str(ends))
    expect("280-полнота: знак конца — внутренний токен (публика не видит)",
           not state.embed.knows("конец")
           and all(":" in word for word in ends),
           "публичный словарь не знает «конец»")


def check_end_stops_walk() -> None:
    """2: выученный ответ воспроизводится РОВНО целиком."""
    from agi.core import absorbtwin

    state = _fresh()
    own = state.embed.own
    own.done("море берег")
    own.done("море берег")
    walked = absorbtwin.walk(state.embed, own.tail_words())
    expect("280-конец: проход останавливается концом ответа",
           walked == ["море", "берег"], str(walked))
    expect("280-конец: сверка полного ответа — дословно",
           absorbtwin.compare(state.embed, own.tail_words(),
                              "море берег") is True,
           str(walked))


def check_boundary_not_crossed() -> None:
    """3: после урока проход от хвоста приветствия — без слов урока."""
    from agi.core import absorbtwin

    state = _fresh()
    for _ in range(8):
        repl_learn("привет", state)
    greeting_tail = state.embed.own.tail_words()  # хвост ПЕРЕД уроком
    from agi.core import ownmodel
    expect("280-граница: хвост кончается знаком конца вида",
           ownmodel.OwnModel.is_end(greeting_tail[-1]),
           str(greeting_tail))
    repl_learn("москва — это столица", state)
    walked = absorbtwin.walk(state.embed, greeting_tail)
    lesson_words = {"услышал", "запомнил", "москва", "столица",
                    "сказали", "разговоре"}
    cross = [word for word in walked if word in lesson_words]
    expect("280-граница: слов урока в проходе нет (конец — сигнал)",
           walked == ["здравствуй", "агни", "чем", "могу", "помочь"]
           and not cross,
           "проход: {} / переход: {}".format(walked, cross))


def check_repeats_allowed() -> None:
    """4: циклический индекс излучает повторы; тавтология срезана."""
    from agi.core import absorbtwin, ownmodel

    state = _fresh()
    mark = ownmodel.OwnModel.MARK
    model = state.embed
    # Посаженный индекс (прецедент — мусор этапа 276 в check_tautology_
    # cut): цикл море -> брег -> море с равными встречами. Прежний
    # walk срезал всё порождённое — цикл умирал на втором слове;
    # теперь повтор ДОПУСТИМ: чередование живёт до потолка прохода.
    model._nexts[mark + "море"] = {mark + "берег": 5}
    model._nexts[mark + "берег"] = {mark + "море": 5}
    walked = absorbtwin.walk(model, [mark + "море"])
    expect("280-повторы: чередование излучает повторы (не срезано)",
           len(walked) == absorbtwin.TWIN_STEPS
           and set(walked) == {"море", "берег"},
           str(walked))
    expect("280-повторы: тавтологии подряд нет",
           all(walked[index] != walked[index + 1]
               for index in range(len(walked) - 1)),
           str(walked))
    expect("280-повторы: знак конца словом не звучит",
           "конец" not in walked, str(walked))


def check_ceiling_reaches_currency() -> None:
    """5: потолок прохода не короче валюты (обновлено этапом 290)."""
    from agi.core import absorbtwin

    state = _fresh()
    twelve = " ".join("слово{}".format(one) for one in range(20))
    words = absorbtwin._reply_words(state.embed, twelve)
    # ЭТАП 290 (намеренное обновление контракта, прецедент 263->264;
    # столп «Поглощение без заминок», шаг 5 — ПОТОЧНОСТЬ): валюта
    # двойника — ПОЛНЫЙ ответ (twinwalk.reply_words, cap=None). Прежняя
    # валюта срезалась WORD_CAP=12, «целиком» означало «первые 12
    # слов», и поглощение честно отдавало обрезки (живая проба
    # tools/probe290_before.py: сводка — 12 слов из 17). Потолок
    # прохода — ownmodel.CHAIN_CAP (пять порций WORD_CAP): не короче
    # валюты любого поглощаемого ответа — прежний принцип этапа 280.
    expect("280-потолок: валюта ответа — ПОЛНЫЙ список (без срезания)",
           len(words) == 20, str(len(words)))
    expect("280-потолок: проход достигает валюту целиком",
           absorbtwin.TWIN_STEPS >= len(words),
           "TWIN_STEPS={} < {}".format(absorbtwin.TWIN_STEPS,
                                       len(words)))


def check_greeting_curve_intact() -> None:
    """6: кривая приветствия цела, 8-я встреча — порождение."""
    state = _fresh()
    curve = []
    reply = ""
    for _ in range(8):
        reply, reason, _ = repl_learn("привет", state)
        row = state.twin.rows().get("рефлекс") or {}
        curve.append(row.get("seqs", 0))
    expect("280-приветствие: кривая дословных цела (конец — новый стоп)",
           curve == [0, 0, 1, 2, 3, 4, 5, 6], str(curve))
    expect("280-приветствие: 8-я встреча — проход ЦЕЛИКОМ",
           reply == "здравствуй! агни. чем могу помочь?"
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply, reason[:40]))


def check_summary_stays_honest() -> None:
    """7: сводка с фактами жива, вид не готов — работа за ветвью.

    Этап 281 (развязка повторов) закрыл честную границу этапа 280:
    дословные растут и порог берётся — «каждый ответ с фактами»
    держится до ПОРОГА готовности (встречи 1–7), поглощённые
    встречи (8–9) звучат порождением — содержание теми же
    смысловыми словами, что ветвь (ворота этапа 279 живы:
    невоспроизводимое не берётся вовсе).
    """
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    full = True
    # Этап 285 (вопросное семя) ускорил порог готовности: встречи
    # 1–3 — ветвь с фактами, встреча 4+ — порождение ТОЙ ЖЕ валютой
    # содержания (дословный проход; контракт обновлён намеренно,
    # прецедент 263→264 — порог двигали этапы 281/284/285: 8 -> 4).
    for meeting in range(7):
        reply = _say("что ты знаешь про мурену", state)
        if meeting < 3:
            full = full and "рыба" in reply \
                and reply.startswith("Всё, что я знаю")
        else:
            full = full and reply.startswith("всё, знаю мурену: факты")
    row = state.twin.rows().get("сводка") or {}
    expect("280-сводка: ветвь с фактами до порога, дальше — порождение",
           full, "")
    # Этап 281 (развязка повторов парными преемниками) обновил
    # контракт НАМЕРЕННО (прецедент 263→264): дословные длинных
    # ответов теперь РАСТУТ — «дословных нет» было честной границей
    # этапа 280 (развязку повторов учили векторы), парный индекс
    # этапа 281 закрыл её СТРУКТУРОЙ. Границы живы в проверках
    # этапа 281 (до порога готовности ветвь отвечает фактами).
    expect("280-сводка: сверкено семь ответов (валюта цела)",
           row.get("totals", 0) == 7, str(row))
    expect("280-сводка: дословные копятся (порог берётся порождением)",
           row.get("seqs", 0) >= 1, str(row))


def check_absorption_kind() -> None:
    """8: поглощение порождением — свой вид, не «прочее»."""
    from agi.core import answerkind

    expect("280-вид: причина поглощения — свой вид",
           answerkind.kind("поглощение порождением: воспроизведено "
                           "дословно (6 из 8)")
           == "поглощение порождением",
           answerkind.kind("поглощение порождением: воспроизведено "
                           "дословно (6 из 8)"))
    state = _fresh()
    for _ in range(8):
        reply, reason, _ = repl_learn("привет", state)
    expect("280-вид: живой поглощённый ответ — видом поглощения",
           reply == "здравствуй! агни. чем могу помочь?"
           and answerkind.kind(reason) == "поглощение порождением",
           "{}/{}".format(reply, answerkind.kind(reason)))


def check_determinism() -> None:
    """9: одинаковый опыт — одинаковая мера."""
    one = _fresh()
    two = _fresh()
    for state in (one, two):
        repl_learn("мурена — это рыба", state)
        repl_learn("мурена живёт в реке", state)
        for _ in range(3):
            repl_learn("что ты знаешь про мурену", state)
        for _ in range(8):
            repl_learn("привет", state)
    expect("280-детерминизм: одинаковый опыт — одинаковый склад",
           one.twin.rows() == two.twin.rows(),
           "{}/{}".format(one.twin.rows(), two.twin.rows()))


def check_mixed_dialog_curve() -> None:
    """10: смешанный диалог — узел вида не смешивается (хвосты по видам)."""
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    for _ in range(4):
        repl_learn("что ты знаешь про мурену", state)
    curve = []
    reply = ""
    for _ in range(8):
        reply, reason, _ = repl_learn("привет", state)
        curve.append((state.twin.rows().get("рефлекс") or {}).get("seqs", 0))
    expect("280-смешанный: кривая приветствия цела среди чужих видов",
           curve == [0, 0, 1, 2, 3, 4, 5, 6], str(curve))
    expect("280-смешанный: вид готов — работу отдаёт порождению",
           state.twin.ready("рефлекс")
           and reply == "здравствуй! агни. чем могу помочь?",
           "{}/{}".format(reply, curve))


def run_all() -> None:
    """Все проверки этапа 280 (вызывается selfcheck через stages)."""
    check_all_lines_learned()
    check_end_stops_walk()
    check_boundary_not_crossed()
    check_repeats_allowed()
    check_ceiling_reaches_currency()
    check_greeting_curve_intact()
    check_summary_stays_honest()
    check_absorption_kind()
    check_determinism()
    check_mixed_dialog_curve()


if __name__ == "__main__":
    run_all()
