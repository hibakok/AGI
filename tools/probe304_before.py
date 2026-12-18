# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА 304 ДО КОДА — «ШАБЛОННАЯ ТРАВЛЯ МОДЕЛИ»: собственные
ответы-шаблоны травят символьную модель обвязкой (главный кандидат
ревизии 101 «Критического разбора», монтаж (4) планов части 11).

ЗАМЕР 303 (заморожен tools/probe303_before.py, сцена травли):
один оборот-обрезок («щука плыв» + ответ выслушивания «Услышал
свойство…» через hear_own) опускает счёт символа «ёт» после «плыв»
с 15.47 до 5.42 — softmax-механика градиента: ошибка пары
«плыв -> пробел» опускает ВСЕ остальные символы. Ветвь поглощения
(taken) с ревизии 279 может звучать ПОЛНЫМ шаблоном двойника —
тогда модель учится ЧУЖОЙ обвязкой («всё знаю», «факты», знак
«отв:») вместо смысла, и порождение обрезков (монтаж 1 этапа 303)
самоуничтожается: каждый вопрос-обрезок рождает эхо-ответ,
эхо-ответ травит модель, модель перестаёт достраивать.

Сценарий (живой оборот repl.turn, изолированная ОЗУ-память;
модель учится ТОЛЬКО живому обороту — без teach_text, как в пробе
303, чтобы мерить то, что будет в реальной работе):

- опыт: мурена (класс и жизнь), кит и щука с «плывёт», осётр
  с «живёт», щука с «тихо» — 5 фраз, 20 кругов;
- сцена А «травля шаблоном»: до и ПОСЛЕ одного оборота-обрезка
  («щука плыв») замерить счёт символа «ёт» после окна «…щука плыв»
  (внутренние счёты модели до softmax) — падение счёта и есть
  травля; ответ оборота печатается (что именно услышала модель
  через hear_own);
- сцена Б «порождение умирает»: после травли модель обязана
  достроить «осётр жив» -> «ёт» (монтаж 1 жив) — если травля
  убила порождение, проба фиксирует разрыв фильтра;
- сцена В «волна возвращает»: 25 реплик чистого опыта после
  травли — модель обучаема (замер 303: волна опыта возвращает
  порождение), т.е. травля НЕ фатальна, но живой оборот НЕ ДОЛЖЕН
  травить сам себя: каждый оборот с обрезком — минус порождение;
- сцена Г «валюта шаблона»: какие слова слышит модель в ответах
  живого оборота — слова смысла (предметы, факты) против слов
  обвязки («услышал», «знаю», «всё», знаки «отв:», числа
  «статуса»): замер доли обвязки в парах hear_own живого круга
  (материал фильтра: слова смысла проходят, обвязка — нет).

Выход: разрывы ЗАФИКСИРОВАНЫ — материал этапа 304: фильтр потока
hear_own по книге голоса (embedvoice.voice_words — слова смысла
против слов шаблона; live-мера до/после, граница честности —
модель не должна учиться тишине).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import neurotrain, neurospeak  # noqa: E402

# Материал опыта (тот же, что в пробе 303 — сравнимость замеров).
TEACH = [
    "мурена это морская рыба",
    "мурена живёт в океане",
    "кит плывёт быстро",
    "щука плывёт тихо",
    "осётр живёт на глубине",
]

# Кругов живого оборота до замеров (замер 303: от 20 кругов
# порождение обрезков живо).
ROUNDS = 20


def say(state, phrase):
    """Одна реплика живого оборота (repl.turn)."""
    return repl.turn(phrase, state)


def score(state, context, char):
    """Счёт символа char после контекста (внутренние счёты модели).

    Прямой проход без softmax: окно -> скрытый слой -> счёты.
    Честная внутренняя мера (та же, что замеряла травлю в 303).
    Контекст — с рамкой-пробелами, как у живого оборота (EDGE
    в начале и конце: окно видит границу фразы, а не пустоту).
    """
    model = state.neurogen
    trainer = model._trainer
    from agi.core import neurogen as neurogen_mod
    context = neurogen_mod.EDGE + context + neurogen_mod.EDGE
    if any(not model.knows_char(sym) for sym in context):
        return None
    window = trainer._input(model, context)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    if char not in model._codes:
        return None
    return scores[model._codes[char]]


def main():
    fails = []
    state = AppState(ram=True)
    for _ in range(ROUNDS):
        for phrase in TEACH:
            say(state, phrase)

    # Сцена А: травля шаблоном — счёт «ё» (первый символ
    # продолжения «плывёт») после окна «щука плыв» до и после
    # ОДНОГО оборота-обрезка.
    window = "щука плыв"
    before = score(state, window, "ё")
    answer = say(state, "щука плыв")
    after = score(state, window, "ё")
    print("[ФАКТ] сцена А: ответ оборота «щука плыв» — «{}»".format(
        answer.replace("\n", " | ")[:120]))
    print("[ФАКТ] сцена А: счёт «ё» после «щука плыв»: до {} -> "
          "после {}".format(
              round(before, 2) if before is not None else None,
              round(after, 2) if after is not None else None))
    if before is not None and after is not None and after < before:
        drop = before - after
        print("[ФАКТ] сцена А: ПАДЕНИЕ счёта на {} — softmax-механика "
              "опускает «ё» ошибкой пары «плыв -> пробел»".format(
                  round(drop, 2)))
        if drop < 0.5:
            fails.append("сцена А: падение меньше 0.5 — материал "
                         "пропал, проверь сценарий")
    else:
        fails.append("сцена А: травли нет — материал этапа пропал")

    # Сцена Б: порождение после травли — монтаж 1 этапа 303 жив?
    cut = neurospeak.generate("осётр жив", state)
    print("[ФАКТ] сцена Б: порождение «осётр жив» -> {!r} "
          "(после травли)".format(cut))
    if cut is None or not cut.startswith("ёт"):
        print("[ФАКТ] сцена Б: порождение «ёт» УМЕРЛО после одного "
              "оборота-обрезка — разрыв фильтра зафиксирован")
    else:
        fails.append("сцена Б: порождение живо после травли — "
                     "травля не ловится, проверь сценарий")

    # Сцена В: волна чистого опыта возвращает порождение (модель
    # обучаема — замер 303 воспроизводится).
    for _ in range(5):
        for phrase in TEACH:
            say(state, phrase)
    cut = neurospeak.generate("осётр жив", state)
    print("[ФАКТ] сцена В: порождение «осётр жив» -> {!r} "
          "(после волны опыта)".format(cut))
    if cut is None or not cut.startswith("ёт"):
        fails.append("сцена В: волна опыта НЕ вернула порождение — "
                     "модель не обучаема, проверь сценарий")

    # Сцена Г: валюта шаблона — какие слова слышит модель в ответах
    # живого круга. Замер: доля ПАР hear_own, чей ЦЕЛЕВОЙ символ
    # лежит в слове обвязки (не смыслового слова голоса).
    from agi.core import embedvoice, embedwords, text

    state2 = AppState(ram=True)
    for _ in range(ROUNDS):
        for phrase in TEACH:
            say(state2, phrase)
    answers = [say(state2, phrase) for phrase in TEACH]
    own_pairs = 0
    own_binder = 0
    examples = []
    for reply in answers:
        parts = [text.normalize(line) for line in reply.splitlines()]
        chain = "  " + " ".join(p for p in parts if p) + " "
        words = [w for w in chain.split() if w]
        for word in words:
            voiced = embedvoice.voice_words(state2.embed, word)
            own_pairs += 1
            if not voiced:
                own_binder += 1
                if len(examples) < 8:
                    examples.append(word)
    share = own_binder / own_pairs if own_pairs else 0.0
    print("[ФАКТ] сцена Г: в ответах живого круга слов {}, из них "
          "без голоса смысла {} (доля {:.2f})".format(
              own_pairs, own_binder, share))
    print("[ФАКТ] сцена Г: примеры слов обвязки: {}".format(
        sorted(set(examples))))
    if share < 0.2:
        fails.append("сцена Г: доля обвязки {:.2f} меньше 0.2 — "
                     "материал фильтра пропал".format(share))

    print("\nИТОГ: {} — {}".format(
        "РАЗРЫВЫ ЗАФИКСИРОВАНЫ" if not fails else "ОШИБКИ ПРОБЫ",
        "; ".join(fails) if fails else "материал этапа 304 собран"))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
