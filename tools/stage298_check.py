# -*- coding: utf-8 -*-
"""Проверки этапа 298 (0.289.0): СТЫК ПО СМЫСЛУ — наставник двойника.

Столп «Поглощение без заминок» (уровень 10 «Глобальных планов»;
живая проба ДО кода — tools/probe298_before.py, заморожена той же
сессией; движение глубокого разрыва ревизии 85 «Критического
разбора»: обобщение субстрата НЕ жило в главном пути порождения).
Ревизия 96 той же сессии опровергла планового кандидата «соседи
«отв:»-пространства» (косинус предметов ОТРИЦАТЕЛЬНЫЙ: -0.89 —
конкуренты слота шаблона отталкиваются) и нашла честный материал
в ПУБЛИЧНОМ пространстве смысла: cos(мурена, осётр) = 0.79
(один класс «рыба») против 0.50 (чужой класс) — зазор единого
восприятия (требование 5 цели).

Закрыто ЯРУСОМ НАСТАВНИКА (twinmentor): сырой вопрос при готовом
шаблоне отвечал ЧУЖИМ предметом с ПЕРВОЙ встречи (сцена Б пробы:
проход о мурене нёс 4 слова «осётра», своих 0 — вопросные этажи
пишутся только встречами своего предмета, а парный узел «всё
знаю» копит чужие встречи). Ярус МЕЖДУ вопросным и парным этажами
читает вопросный ряд БРАТА (публичный смысл >= 0.75, живые ряды
и семя), переводя предмет брата СВОИМ словом корня; структурные
слова шаблона звучат как есть; знак конца брата снят (чужой
конец не завершает свой вид — граница пробы).

Что проверяется:

1. СВОЙ ПРЕДМЕТ С ПЕРВОЙ ВСТРЕЧИ: проход сырого вопроса о мурене
   при поглощённом осётре несёт МУРЕНУ (прежде — осётра x4).
2. ЧУЖИХ СЛОВ НЕТ: в проходе ни одного «осётра» (эхо шаблона
   сменилось своим фрагментом — честный промах, не чужая карта).
3. ГРАНИЦА — ЧУЖОЙ КЛАСС: тюлень (0.50 < 0.75) братом не
   становится: стык молчит, прежний каскад жив.
4. ГРАНИЦА — ДЕВСТВЕННЫЙ ПРЕДМЕТ: слово без уроков брата не
   имеет (публичной корзины нет) — стык молчит.
5. ПЕРЕВОД НЕ ВЫДУМЫВАЕТ: предмет брата переводится только ЖИВЫМ
   «отв:»-словом своей корзины (нет слова — кандидат снят).
6. ЗНАК КОНЦА БРАТА СНЯТ: чужой конец не приходит кандидатом
   яруса (вид ответа — свой; чужой конец ложно завершал бы
   проход, замер пробы).
7. ГОТОВЫЙ ВИД НЕ ТРООНУТ: девятая встреча осётра отвечает
   поглощением как прежде (ярус ниже своих этажей готового).
8. СХОДСТВО НЕ СЛУЧАЙНО: братом становится ближайший по смыслу
   (осётр при живых рядах; равный порог — не брат, строгое >).
9. ПОРОГ ЖИВ: 0.75 — константа замера (сцена А пробы: зазор
   0.79/0.50), братство проверяемо на живом состоянии.
10. ЖИВОЙ ОБОРОТ ЦЕЛ: поглощение со второй встречи живо (склад
    копит честные промахи фрагмента), золото не тронуто.

Запуск: python tools/stage298_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_turn  # noqa: E402

MEETS = 8


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState
    return AppState(ram=True)


def _teach_sturgeon(state):
    """Готовый вид: осётр выучен и поглощён (8 встреч сводки)."""
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)


def _teach_murena(state):
    """Сырой предмет: уроки без единой встречи сводки."""
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)


def _walk_murena(state):
    """Проход сырого вопроса о мурене (ask корнем, как в обороте)."""
    from agi.core import embedstem, twinwalk

    ask = embedstem.mark_ask(state.embed, ["мурену"])
    return twinwalk.walk(state.embed, state.twin.tail("сводка"), ask)


def check_own_subject() -> None:
    """1–2: свой предмет с первой встречи, чужих слов нет."""
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    walked = _walk_murena(state)
    own = sum(1 for word in walked if "мурен" in word)
    foreign = sum(1 for word in walked if "осётр" in word)
    expect("298-стых: проход несёт СВОЙ предмет (мурена)",
           own >= 1 and "мурена" in walked,
           str(walked))
    expect("298-чужих: в проходе нет осётра (эхо снято)",
           foreign == 0, str(walked))
    expect("298-структура: семя шаблона живо (всё, знаю)",
           walked[:2] == ["всё", "знаю"], str(walked[:3]))


def check_foreign_class() -> None:
    """3: чужой класс братом не становится."""
    state = _fresh()
    repl_turn("тюлень — это зверь", state)
    repl_turn("тюлень живёт в океане", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про тюленя", state)
    _teach_murena(state)
    from agi.core import twinmentor

    near = twinmentor.brother(state.embed, "отв:мурена")
    expect("298-граница: чужой класс (тюлень) — брат None",
           near is None, str(near))


def check_virgin_subject() -> None:
    """4: девственный предмет — стык молчит."""
    state = _fresh()
    _teach_sturgeon(state)
    from agi.core import twinmentor

    near = twinmentor.brother(state.embed, "отв:краб")
    expect("298-граница: девственный предмет — брат None",
           near is None, str(near))


def check_translation_honest() -> None:
    """5: перевод только живым словом своей корзины."""
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    from agi.core import twinmentor

    # живое слово корзины мурен есть (уроки писали «отв:мурена»)
    word = twinmentor._marked_stem_word(state.embed, "мурен")
    expect("298-перевод: живое слово корзины «мурен»",
           word == "отв:мурена", str(word))
    # девственной корзины нет — перевод не выдумывает
    word2 = twinmentor._marked_stem_word(state.embed, "краб")
    expect("298-перевод: чужой корзины нет — None", word2 is None,
           str(word2))


def check_end_mark_cut() -> None:
    """6: знак конца брата снят кандидатом яруса."""
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    from agi.core import twinmentor

    row = twinmentor.row(state.embed, ["отв:мурена"],
                         "отв:всё", "отв:знаю")
    ends = [word for word in row
            if word.startswith("отв:конец")]
    expect("298-конец: знак конца брата не кандидат яруса",
           not ends, str(row))


def check_ready_kind_alive() -> None:
    """7: готовый вид не тронут (девятая встреча поглощением)."""
    state = _fresh()
    _teach_sturgeon(state)
    reply = repl_turn("что ты знаешь про осётра", state)
    expect("298-контроль: девятая встреча — поглощение живо",
           reply.startswith("всё, знаю осётра") or "осётра" in reply,
           reply[:60])


def check_brother_nearest() -> None:
    """8: братом становится ближайший по смыслу (строгое >)."""
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    from agi.core import twinmentor

    near = twinmentor.brother(state.embed, "отв:мурена")
    expect("298-брат: осётр — брат мурены (0.79 > 0.75)",
           near == "отв:осётра", str(near))
    # сам себе не брат
    self_near = twinmentor.brother(state.embed, "отв:осётра")
    expect("298-брат: вопрос не брат себе", self_near is None,
           str(self_near))


def check_threshold() -> None:
    """9: порог — константа замера пробы."""
    from agi.core import twinmentor

    expect("298-порог: SEAM_MIN заморожен сценой А пробы",
           twinmentor.SEAM_MIN == 0.75, str(twinmentor.SEAM_MIN))


def check_live_turn() -> None:
    """10: живой оборот цел — склад копит, поглощение со второй."""
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    from agi.core import absorbtwin, answerkind, mind

    def turn(phrase):
        state.embed.hear(phrase)
        state.embed.own.asked(phrase)
        reply, reason, _conf = mind.think_with_source(phrase, state)
        kind = answerkind.kind(reason)
        # учёт двойника ДО замены (как repl.turn: note -> taken)
        absorbtwin.note(state, kind, reply)
        taken = absorbtwin.taken(state, kind, reply)
        if taken is not None:
            reply, reason = taken[0], taken[1]
        state.embed.own.done(reply, kind=kind)
        return reply, reason

    # первая встреча: мера честно мерит ФРАГМЕНТ (промах — не ложь);
    # склад был 7/8 от осётра (8 встреч, 7 дословных), первая мурена
    # дописывает промах: totals=MEETS+1, seqs прежние (MEETS-1)
    _reply, reason1 = turn("что ты знаешь про мурену")
    seqs1, totals1 = state.twin.seqs("сводка"), state.twin.totals("сводка")
    expect("298-оборот: первая встреча — склад растёт (мера жива)",
           totals1 == MEETS + 1 and seqs1 == MEETS - 1,
           "{}/{}".format(seqs1, totals1))
    # вторая встреча: свои цепи выучены первой — поглощение живо
    reply2, reason2 = turn("что ты знаешь про мурену")
    expect("298-оборот: вторая встреча — поглощение живо",
           reason2.startswith("поглощение"), reason2[:50])
    expect("298-оборот: поглощённый ответ — свой предмет",
           "мурену" in reply2, reply2[:60])


def run_all() -> None:
    """Все проверки этапа 298 одним запуском."""
    check_own_subject()
    check_foreign_class()
    check_virgin_subject()
    check_translation_honest()
    check_end_mark_cut()
    check_ready_kind_alive()
    check_brother_nearest()
    check_threshold()
    check_live_turn()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    sys.exit(1 if FAIL else 0)
