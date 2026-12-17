# -*- coding: utf-8 -*-
"""Проверки этапа 299 (0.290.0): БРАТ ПО КЛАССУ — порог данными.

Столп «Поглощение без заминок» (уровень 10 «Глобальных планов»;
живая проба ДО кода — tools/probe299_before.py, заморожена той же
сессией; движение кандидата плана 11 «порог SEAM_MIN — кандидат
порога ДАННЫХ, как потолок цепи этапа 293»). Проба нашла ДВА живых
разрыва одного корня: (1) ХРУПКОСТЬ КОСИНУСНОГО ПОРОГА — SEAM_MIN
= 0.75 заморожен сценарием ОДИНАКОВЫХ фактов (проба 298), а живые
одноклассники учатся РАЗНЫМИ: cos(мурена, осётр) = 0.693 при
четырёх разных фактах у каждого (одинаковые давали 0.821) — ярус
молчал, парный этаж нёс 17 чужих слов; чужой класс с ОБЩИМИ
фактами (тюлень, океан) поднимался до 0.778 — число классы НЕ
разделяет (сцены А/Д пробы); (2) УГОН СТЫКА СЛОВОМ-ФАКТОМ —
«отв:глубоко» (хвост урока «тюлень ныряет глубоко» писал вопросные
ряды, косинус 0.753 проходил порог) уводил ярус пустым рядом, и
парный этаж отвечал ЧУЖОЙ сводкой тюленя в вопросе о мурене
(сцена А.3 пробы).

Закрыто ОДНИМ материалом — ТОЧНЫМИ ОПРЕДЕЛЕНИЯМИ ПАМЯТИ («мурена
это рыба»): НОВЫЙ модуль agi/core/wordclass.py (карта классов
кэшем по версии памяти, прецедент factindex), брат обязан быть
ПРЕДМЕТОМ (определение есть — слова-факты браться не могут), а
провал косинусного порога честно лечится ОДНОКЛАСНИЧЕСТВОМ
(общий класс определений, ранг по косинусу). Карту приносит живой
оборот (absorbtwin.note/taken/routed_taken), прямые вызовы без
карты — путь этапа 298.

Что проверяется:

1. СВОЙ ПРЕДМЕТ ПРИ РАЗОШЕДШИХСЯ ФАКТАХ: проход сырого вопроса
   несёт МУРЕНУ (прежде — 17 чужих слов осётра, своих 0).
2. ЧУЖИХ СЛОВ НЕТ: в проходе ни осётра, ни тюленя.
3. КЛАССОВЫЙ БРАТ ЖИВ: при провале косинуса (0.693 < 0.75) брат
   находится по определениям (отв:осётра).
4. ГРАНИЦА — ЧУЖОЙ КЛАСС С ОБЩИМИ ФАКТАМИ: тюлень (океан, живёт,
   косинус 0.778) братом НЕ становится: класс «зверь» ≠ «рыба» —
   порог данными строже числа.
5. ГРАНИЦА — УГОН ЗАКРЫТ: слово-факт «глубоко» (косинус 0.753,
   вопросные ряды от хвоста урока) братом НЕ становится вовсе:
   определение — предметность.
6. ЭТАЛОН 298 ЖИВ: одинаковые факты — брат по косинусу прежним
   путём (карта не мешает); живые проверки 298 без карты прежни.
7. ПОРОГ ДАННЫМИ: карта классов строится из определений памяти
   (мурен/осётр → рыба, тюлен → зверь), кэш перестраивается по
   версии памяти (новое определение — новая карта).
8. МНОЖЕСТВЕННЫЕ ОПРЕДЕЛЕНИЯ ЧЕСТНЫ: предмет со вторым классом
   («кит это млекопитающее» при «кит это зверь») роднится любым
   из них.
9. ПРЕДМЕТНОСТЬ НЕ ВЫДУМАНА: определение живёт только значением
   «это»-ключа (предикаты и свойства класса не дают).
10. ПОГЛОЩЕНИЕ СО 2-Й ВСТРЕЧИ ЖИВО: своя цепь выучивается первой
    встречей, вторая звучит порождением (кривая этапа 298 цела).
11. ГОТОВЫЙ ВИД НЕ ТРООНУТ: девятая встреча осётра отвечает
    поглощением как прежде.
12. ЖИВОЙ ОБОРОТ ЦЕЛ: сводка поглощается, свой предмет звучит,
    карта живёт через absorbtwin (все три дороги прохода).

Запуск: python tools/stage299_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_turn  # noqa: E402

MEETS = 8

STURGEON_DEEP = [
    "осётр — это рыба",
    "осётр живёт в реке",
    "осётр покрыт костяными щитками",
    "осётр мечет икру в камнях",
]
MURENA_DEEP = [
    "мурена — это рыба",
    "мурена живёт в океане",
    "мурена охотится ночью",
    "мурена хищница",
]


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState
    return AppState(ram=True)


def _teach_deep(state):
    """Глубокий сценарий: оба предмета с четырьмя разными фактами."""
    for fact in STURGEON_DEEP:
        repl_turn(fact, state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)
    for fact in MURENA_DEEP:
        repl_turn(fact, state)


def _walk(state, ask_word="мурену"):
    """Проход сырого вопроса (ask корнем, как в обороте; с картой)."""
    from agi.core import embedstem, twinwalk, wordclass

    ask = embedstem.mark_ask(state.embed, [ask_word])
    return twinwalk.walk(state.embed, state.twin.tail("сводка"), ask,
                        wordclass.classes(state))


def check_own_subject_deep() -> None:
    """1–2: свой предмет при разошедшихся фактах, чужих слов нет."""
    state = _fresh()
    _teach_deep(state)
    walked = _walk(state)
    own = sum(1 for word in walked if "мурен" in word)
    alien = sum(1 for word in walked if "осётр" in word)
    expect("299-своих: разошедшиеся факты — проход несёт МУРЕНУ",
           own >= 1 and "мурена" in walked, str(walked))
    expect("299-чужих: в проходе нет осётра (17 чужих слов сняты)",
           alien == 0, str(walked))
    expect("299-структура: семя шаблона живо (всё, знаю)",
           walked[:2] == ["всё", "знаю"], str(walked[:3]))


def check_class_brother() -> None:
    """3: классовый брат при провале косинусного порога."""
    state = _fresh()
    _teach_deep(state)
    from agi.core import twinmentor, wordclass

    classes = wordclass.classes(state)
    near = twinmentor.brother(state.embed, "отв:мурена", classes)
    expect("299-класс: брат по определениям при косинусе 0.693",
           near is not None and "осётр" in near, str(near))
    plain = twinmentor.brother(state.embed, "отв:мурена")
    expect("299-класс: без карты — путь этапа 298 (брат None)",
           plain is None, str(plain))


def check_foreign_class_shared_facts() -> None:
    """4: чужой класс с ОБЩИМИ фактами братом не становится."""
    state = _fresh()
    _teach_deep(state)
    repl_turn("тюлень — это зверь", state)
    repl_turn("тюлень живёт в океане", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про тюленя", state)
    from agi.core import twinmentor, wordclass

    classes = wordclass.classes(state)
    near = twinmentor.brother(state.embed, "отв:мурена", classes)
    expect("299-чужой-класс: тюлень (общие факты, косинус 0.778) — "
           "брат НЕ он", near is None or "тюлен" not in near, str(near))
    expect("299-чужой-класс: братом остаётся одноклассник",
           near is not None and "осётр" in near, str(near))


def check_fact_word_hijack() -> None:
    """5: слово-факт (угон стыка) братом не становится вовсе."""
    state = _fresh()
    _teach_deep(state)
    repl_turn("тюлень — это зверь", state)
    repl_turn("тюлень ныряет глубоко", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про тюленя", state)
    from agi.core import twinmentor, wordclass

    classes = wordclass.classes(state)
    near = twinmentor.brother(state.embed, "отв:мурена", classes)
    expect("299-угон: «глубоко» (косинус 0.753, ряды урока) — "
           "не брат", near != "отв:глубоко", str(near))
    expect("299-угон: братом остаётся предмет-одноклассник",
           near is not None and "осётр" in near, str(near))
    walked = _walk(state)
    alien = sum(1 for word in walked if "тюлен" in word)
    expect("299-угон: проход не несёт чужой сводки тюленя",
           alien == 0 and "мурена" in walked, str(walked[:6]))


def check_etalon_298_alive() -> None:
    """6: эталон этапа 298 (одинаковые факты) жив с картой и без."""
    state = _fresh()
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    from agi.core import twinmentor, wordclass

    with_map = twinmentor.brother(state.embed, "отв:мурена",
                                  wordclass.classes(state))
    expect("299-эталон: одинаковые факты — брат осётра с картой",
           with_map is not None and "осётр" in with_map, str(with_map))
    expect("299-эталон: тот же брат без карты (путь 298)",
           twinmentor.brother(state.embed, "отв:мурена") == with_map,
           str(with_map))


def check_classes_map() -> None:
    """7: карта классов — определения памяти, кэш по версии."""
    state = _fresh()
    _teach_deep(state)
    from agi.core import wordclass

    classes = wordclass.classes(state)
    expect("299-карта: мурен и осётр — рыбы (одноклассники)",
           "рыба" in classes.get("мурен", frozenset())
           and "рыба" in classes.get("осётр", frozenset()),
           str(classes))
    expect("299-карта: предметовность по корню (мурену = мурену)",
           wordclass.owns(classes, "мурен"), "owns(мурен)")
    expect("299-карта: слово-факт не предмет (глубоко)",
           not wordclass.owns(classes, "глубок"), "owns(глубоко)")
    # кэш по версии: новое определение — новая карта.
    repl_turn("щука — это рыба", state)
    classes2 = wordclass.classes(state)
    from agi.core import morph
    expect("299-карта: новое определение перестраивает кэш",
           wordclass.owns(classes2, morph.stem("щука")),
           str(classes2.get(morph.stem("щука"))))


def check_multiple_definitions() -> None:
    """8: множественные определения — родство любым классом."""
    state = _fresh()
    for fact in STURGEON_DEEP:
        repl_turn(fact, state)
    repl_turn("кит — это зверь", state)
    repl_turn("кит — это млекопитающее", state)
    repl_turn("кит дышит лёгкими", state)
    from agi.core import wordclass

    classes = wordclass.classes(state)
    kin = wordclass.kin(classes, "кит", "кит")  # сам себе — не родня
    expect("299-много: сам себе не одноклассник", not kin, str(classes))
    # кит — зверь и млекопитающее: второй предмет класса зверь роднится.
    repl_turn("тюлень — это зверь", state)
    classes = wordclass.classes(state)
    from agi.core import morph
    expect("299-много: кит роднится тюленю через «зверь»",
           wordclass.kin(classes, morph.stem("кит"), morph.stem("тюлень")),
           str(classes))
    expect("299-много: осётр киту не родня (рыба против зверя)",
           not wordclass.kin(classes, morph.stem("осётр"),
                            morph.stem("кит")), str(classes))


def check_definition_form() -> None:
    """9: класс живёт только значением «это»-определения."""
    state = _fresh()
    _teach_deep(state)
    repl_turn("мурена хищница", state)  # свойство — не класс
    repl_turn("мурена охотится ночью", state)  # предикат — не класс
    from agi.core import wordclass

    classes = wordclass.classes(state)
    basket = classes.get("мурен", frozenset())
    expect("299-форма: класс один («рыба»), свойства мимо",
           basket == frozenset(("рыба",)), str(basket))


def check_live_turn() -> None:
    """10–12: живой оборот — поглощение, готовый вид, свой предмет."""
    from agi.core import absorbtwin, answerkind, mind
    from agi.core import wordclass

    state = _fresh()
    _teach_deep(state)
    repl_turn("тюлень — это зверь", state)
    repl_turn("тюлень живёт в океане", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про тюленя", state)

    def turn(phrase):
        state.embed.hear(phrase)
        state.embed.own.asked(phrase)
        reply, reason, _conf = mind.think_with_source(phrase, state)
        kind = answerkind.kind(reason)
        absorbtwin.note(state, kind, reply)
        taken = absorbtwin.taken(state, kind, reply)
        if taken is not None:
            reply, reason = taken[0], taken[1]
        state.embed.own.done(reply, kind=kind)
        return reply, reason

    # первая встреча: ветвь отвечает, мера честно мерит фрагмент.
    reply1, reason1 = turn("что ты знаешь про мурену")
    expect("299-оборот: первая встреча — ветвь (фрагмент не выдаёт "
           "себя за ответ)", not reason1.startswith("поглощение"),
           reason1[:50])
    walked = _walk(state)
    expect("299-оборот: мера первой встречи — свой предмет",
           "мурена" in walked and not any(
               w in walked for w in ("осётра", "тюленя")),
           str(walked))
    # вторая встреча: поглощение живо.
    reply2, reason2 = turn("что ты знаешь про мурену")
    expect("299-оборот: вторая встреча — поглощение живо",
           reason2.startswith("поглощение"), reason2[:50])
    expect("299-оборот: поглощённый ответ — свой предмет",
           "мурену" in reply2, reply2[:60])
    # девятая встреча осётра: готовый вид не тронут.
    reply3, reason3 = turn("что ты знаешь про осётра")
    expect("299-оборот: готовый вид (осётр) не тронут",
           reason3.startswith("поглощение") and "осётра" in reply3,
           reason3[:50])
    # карта живёт через все дороги прохода (note/taken — этот оборот;
    # маршрут проверяет свой ярус своими проверками этапа 288+).
    expect("299-оборот: карта живого оборота не пуста",
           bool(wordclass.classes(state)), "classes(state)")


def run_all() -> None:
    """Все проверки этапа 299 одним запуском."""
    check_own_subject_deep()
    check_class_brother()
    check_foreign_class_shared_facts()
    check_fact_word_hijack()
    check_etalon_298_alive()
    check_classes_map()
    check_multiple_definitions()
    check_definition_form()
    check_live_turn()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    sys.exit(1 if FAIL else 0)
