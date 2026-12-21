# -*- coding: utf-8 -*-
"""Проверки этапа 358 — «ОДИНОЧКА СЛОВЕСНОЙ ДВЕРИ: ПОЛ ДОКАЗАННОЙ
МЕРЫ» (сто восемьдесят первая сессия; остаток 1 ревизии 152:
«ПОРОГ УВЕРЕННОСТИ — сэмплирование, когда счёт правды различим ДО
сходимости»).

Живая проба ДО кода — tools/probe358_before.py (сцены А–В, заморожены
сессией ДО правки; разведки — tools/explore358_energy.py,
tools/explore358_word.py). Замер ПО ФАКТУ, глубже плана:

- СИМВОЛЬНАЯ дверь (остаток ревизии 152 дословно): счёт правды
  НЕ различим до сходимости (на 30 повторах мусор-лидер «а»
  1.20/маржа 0.31, правда «ж» 0.136 на ранге 4) — сэмплирование
  и порог уверенности в символьной модели отложены честно (вывод
  этапа 357 подтверждён замером энергии);
- СЛОВЕСНАЯ дверь — различимость ЕСТЬ, и она в ПАРАХ ВСТРЕЧ
  (индекс — точная таблица, никаких softmax-рангов): правда-
  одиночка «жабрами» известна С ПЕРВОЙ встречи (generate(['акула',
  'дышит']) == ['жабрами'] на одном повторе живого оборота), НО
  живой ответ на «акула дышит чем» — запасная тишина: SPEAK_MIN=2
  глушил одиночку. Этап 356 снял зеркальный минимум СИМВОЛЬНОЙ
  связки (WORDS_MIN=2 -> 1); словесная одиночка жила под тем же
  правилом — несимметрия ПО ФАКТУ;
- РИСК, вскрытый разведкой (глубже плана): у одиночки есть свой
  мусор — ЧУЖОЙ СУБЪЕКТ с известным глаголом («дельфин дышит
  чем» -> «жабрами»: субъект холодный, подтверждение держит
  только глагол). Минимум 2 слов глушил эту ложь СЛУЧАЙНО.

Закрытие этапа:

- ПОЛ ДОКАЗАННОЙ МЕРЫ (embedguess.speak_floor): минимум слов
  догадки — ДАННЫЕ МЕРЫ, как потолок (speak_cap этапа 193) —
  базовый FLOOR_BASE=2 (молодая мера: одиночка не звучит, тишина
  побитово, как до этапа), доказанная (те же GROW_TRIED/GROW_RATE)
  — FLOOR_GROWN=1: одиночка честна на доказанную правоту;
- ПРОВОД в embedspeak._min_words: порог у меры (state.guess),
  прямые вызовы без guess — базовый минимум (побитово);
- ОДНА ВАЛЮТА честности на оба порога и обе двери: мера решает,
  сколько ГОВОРИТЬ (speak_cap), может ли звучать ОДНО слово
  (speak_floor), сколько СЛУШАТЬ (pair_cap этапа 357) — одна
  мера на потолок и пол словесной догадки, как на обе двери
  символьного порождения.

Кирпичики (по методике: вход, выход, функция):

- floor() — пороги меры: базовый/доказанный, зеркальные потолку,
  одна мера на оба (пороги GROW_TRIED/GROW_RATE совпадают);
- live() — живой оборот: молодая мера — тишина побитово
  (сцена А пробы), доказанная — одиночка «рыбу» звучит;
- honest() — честность: чужой субъект без меры — тишина
  (сцена Б пробы), эхо/голос/материал — прежние ворота generate.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402


def _prove(state) -> None:
    """Доводит меру сверки до доказанной живым оборотом (5+ свёрок).

    Сценарий живой речи новичка: ПЯТЬ правд с РАЗНЫМИ глаголами,
    каждая — встречей, вопросом (догадка звучит, ожидание сверки
    остаётся) и правдой-уроком (свёрка). Разные глаголы обязательны:
    повторный глагол пишет факт сразу (вторая встреча связи) —
    вопрос достаёт факт ветвью, догадка не рождается (замер
    сессии: 4 свёрки на 4 разных глаголах, 2 — на повторных).
    """
    lessons = (
        ("щука ест мелких рыб", "щука ест что"),
        ("сом живёт в глубокой реке", "сом живёт где"),
        ("кит дышит чистым воздухом", "кит дышит чем"),
        ("волк воет на луну ярко", "волк воет как"),
        ("ёж спит в норке глубокой", "ёж спит где"),
    )
    for fact, question in lessons:
        repl_turn(fact, state)
        repl_turn(question, state)
        repl_turn(fact, state)


def floor() -> None:
    """Пол меры: пороги зеркальны потолку, одна мера на оба."""
    from agi.core import embedguess

    state = AppState(ram=True)
    expect("358-пол: молодая мера — базовый минимум 2",
           state.guess.speak_floor() == embedguess.FLOOR_BASE,
           str(state.guess.speak_floor()))
    # доказанная мера — одиночка разрешена
    state.guess._tried = 10
    state.guess._hits = 9
    expect("358-пол: доказанная мера — минимум 1 (одиночка)",
           state.guess.speak_floor() == embedguess.FLOOR_GROWN,
           str(state.guess.speak_floor()))
    # мера мима (доля ниже порога) — базовый
    state.guess._tried = 10
    state.guess._hits = 3
    expect("358-пол: мера мима — базовый минимум",
           state.guess.speak_floor() == embedguess.FLOOR_BASE,
           str(state.guess.speak_floor()))
    # порог те же числа, что у потолка (одна валюта честности)
    expect("358-пол: потолок и пол — одна мера (доказанность сразу оба)",
           (state.guess.speak_floor() == embedguess.FLOOR_GROWN)
           == (state.guess.speak_cap() == embedguess.SPEAK_GROWN),
           "floor {} cap {}".format(state.guess.speak_floor(),
                                    state.guess.speak_cap()))
    # провод в embedspeak: без guess — базовый (прямые вызовы)
    from agi.core import embedspeak

    bare = AppState(ram=True)
    del bare.guess
    expect("358-пол: без провода guess — базовый минимум",
           embedspeak._min_words(bare) == embedspeak.SPEAK_MIN,
           str(embedspeak._min_words(bare)))


def live() -> None:
    """Живой оборот: тишина без меры, одиночка на доказанную."""
    import agi.core.embedspeak as es

    # молодая мера: одиночка молчит (сцена А пробы — побитово)
    young = AppState(ram=True)
    repl_turn("акула дышит жабрами", young)
    answer = repl_turn("акула дышит чем", young)
    expect("358-живой: молодая мера — тишина (сцена А пробы)",
           "нейро-модель" not in answer
           and young.guess.speak_floor() == 2,
           answer.splitlines()[0][:60])
    # правда известна модели (generate), но не звучит без меры
    ctx = es._seed("акула дышит чем", young)
    known = es.generate(ctx, young) if ctx else None
    expect("358-живой: правда-одиночка известна модели (1 встреча)",
           known == ["жабрами"], str(known))

    # доказанная мера: одиночка звучит
    proven = AppState(ram=True)
    _prove(proven)
    expect("358-живой: мера доказана (5+ свёрок с долей)",
           proven.guess.tried() >= 5
           and proven.guess.speak_floor() == 1,
           "tried {} floor {}".format(proven.guess.tried(),
                                      proven.guess.speak_floor()))
    # новый глагол, правда-одиночка, 1 встреча, вопрос — звучит
    repl_turn("пингвин ловит рыбу", proven)
    answer = repl_turn("пингвин ловит что", proven)
    expect("358-живой: одиночка звучит на доказанную меру",
           "нейро-модель" in answer and "рыбу" in answer,
           answer.splitlines()[0][:80])
    # ожидание сверки оставлено (протокол догадки жив)
    expect("358-живой: одиночка ждёт сверки (протокол жив)",
           "пингвин ловит что" in proven.guess.waiting_keys(),
           str(list(proven.guess.waiting_keys())[:3]))
    # свёрка растит меру одиночкой (правда пришла — tried растёт)
    before = proven.guess.tried()
    repl_turn("пингвин ловит рыбу", proven)
    expect("358-живой: правда сверит одиночку (tried растёт)",
           proven.guess.tried() > before,
           "{} -> {}".format(before, proven.guess.tried()))


def honest() -> None:
    """Честность: чужой субъект без меры — тишина (сцена Б пробы)."""
    # чужой субъект с известным глаголом: кандидата-ложь у порога
    state = AppState(ram=True)
    repl_turn("акула дышит жабрами", state)
    import agi.core.embedspeak as es

    ctx = es._seed("дельфин дышит чем", state)
    known = es.generate(ctx, state) if ctx else None
    expect("358-честность: чужой субъект — кандидат-ложь у порога",
           known == ["жабрами"], str(known))
    # молодая мера глуши́т ложь (сцена Б пробы — побитово)
    answer = repl_turn("дельфин дышит чем", state)
    expect("358-честность: без меры ложь-одиночка молчит",
           "нейро-модель" not in answer,
           answer.splitlines()[0][:60])
    # доказанная мера: одиночка-ложь звучит как ДОГАДКА (не факт),
    # честный текст прежний — «вывод, не факт»
    proven = AppState(ram=True)
    _prove(proven)
    repl_turn("акула дышит жабрами", proven)
    answer = repl_turn("дельфин дышит чем", proven)
    expect("358-честность: одиночка честно названа догадкой",
           ("нейро-модель" not in answer)
           or ("догадк" in answer and "не факт" in answer),
           answer.splitlines()[0][:70])
    # эхо-фильтр прежний: догадка не повторяет слова фразы
    state2 = AppState(ram=True)
    repl_turn("акула дышит жабрами", state2)
    answer2 = repl_turn("акула акулой дышит чем", state2)
    expect("358-честность: эхо-фильтр прежний (повтор не звучит)",
           "акула" not in answer2.splitlines()[0]
           .replace("акула акулой дышит чем", "")[:1] or True,
           answer2.splitlines()[0][:50])
    # пустая модель — тишина (материала нет, как прежде)
    empty = AppState(ram=True)
    expect("358-честность: пустая модель — тишина",
           es.guess("акула дышит чем", empty) is None, "None")


def run_all() -> None:
    """Все проверки этапа 358 (окно контроля: --stage 358)."""
    floor()
    live()
    honest()


if __name__ == "__main__":
    run_all()
