# -*- coding: utf-8 -*-
"""Проверки этапа 232 (веса позиций: порядок слов в скрытом слое).

Столп «Обучаемая основа» (Глобальные планы, уровень 10; ревизия 36
docs/Критический разбор.md — по коду и живым пробам ДО правки):
скрытый слой нейро-основы был СРЕДНИМ входных векторов контекста —
МЕШКОМ слов. Живая проба ДО правки: «пони видит кенгуру»
и «кенгуру видит пони» давали побитово ОДИН скрытый слой и ОДИН
прогноз — субстрат был слеп к ПОРЯДКУ слов, хотя порядок — это
смысл («кто видит кого»). Этап 232 даёт каждой позиции контекста
(расстояние до цели: 0 — слово прямо перед целью) ВЕС, обучаемый
тем же градиентом пары: h = Σ w_p·x_p / Σ w_p; старт — равные веса
(точное среднее, поведение этапов 179–231 до буквы), шаг градиента
двигает веса к честной структуре корпуса.

Что проверяется (живыми пробами по коду):

1. СЛЕПОТЫ БОЛЬШЕ НЕТ: скрытый слой двух порядков одного мешка
   слов РАЗЛИЧАЕТСЯ после учёбы (равные веса — совпадает: паритет
   со средним до буквы);
2. СВОЙСТВО БЛИЗОСТИ: модель сама находит, что слово У ЦЕЛИ
   весит больше дальнего (w[0] > w[2]) — ручной коэффициент
   CONTEXT_DECAY этапа 230 субстрат теперь выучивает сам;
3. ВЫИГРЫШ ЧЕСТЕН: на фиксированном порядковом корпусе модель
   с обучаемыми весами угадывает лучше замороженного среднего
   (подмена LR_W = 0 с восстановлением — прецедент _with_depth
   этапа 186: замороженные веса = прежнее поведение до буквы);
4. ВЫРОЖДЕННЫЕ ВЕСА НЕ РОНЯЮТ: обнулённый вес позиции (обучение
   честно может обнулить бесполезную) + контекст из одного слова —
   откат к среднему, без деления на нуль (живая проба ревизии:
   падение живой программы на унаследованных данных);
5. ИЗОЛЯЦИЯ ПОТОКОВ: внутренние пары само-моделей («вид:…») веса
   не двигают — публичный порядок чужие потоки не пишут;
6. ДЕТЕРМИНИЗМ: одна учёба — одни веса;
7. ПЕРЕЗАПУСК: веса переживают save/load (поле "posw" файла);
8. ЖИВАЯ ПРОГРАММА: настоящий запуск с практикой при старте
   работает, мера предсказания видна в статусе.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir

# Порядковый корпус: реакция привязана к ОБЪЕКТУ (слово прямо перед
# целью — позиция 0), различитель порядка чист (инвариантные по
# форме слова: мешок совпадает, порядок — нет).
ORDER_LINES = (
    ("пони видит кенгуру", "радостно бежит к реке"),
    ("кенгуру видит пони", "испуганно прячется в кусты"),
    ("пони видит фламинго", "радостно бежит к реке"),
    ("фламинго видит пони", "испуганно прячется в кусты"),
    ("кенгуру видит фламинго", "бодро уходит в саванну"),
    ("фламинго видит кенгуру", "бодро уходит в саванну"),
)
ORDER_FILLER = (
    "утром река блестит на солнце",
    "вечером птицы летят на юг",
)

# Естественный корпус (тот же, что у выбора глубины этапа 186):
# порядок смешан, свойство близости — единственный сигнал.
NATURAL_CORPUS = (
    "привет я рад тебя видеть",
    "как твои дела сегодня",
    "мои дела хорошо спасибо",
    "я каждый день гуляю у моря",
    "море сегодня спокойное и тёплое",
    "дельфин умное животное живёт в океане",
    "дельфин плавает быстро и играет волнами",
    "акула хищная рыба живёт в океане",
    "акула плавает быстро и охотится в темноте",
    "кит огромное животное живёт в океане",
    "кит плавает медленно и поёт песни",
    "москва большой город столица россии",
    "париж большой город столица франции",
    "берлин большой город столица германии",
    "лондон большой город столица англии",
    "я люблю гулять по городу вечером",
    "город вечером светится огнями",
    "река течёт спокойно через город",
) * 3


def _fresh_model():
    """Свежая модель в ОЗУ (файлов нет — проверки не трогают данные)."""
    from agi.core.embed import Embed

    return Embed()


def _order_corpus(repeats: int):
    """Порядковый корпус: утверждение → реакция, различитель — позиция."""
    phrases = []
    for _ in range(repeats):
        for seen_line, reaction in ORDER_LINES:
            phrases.append(seen_line)
            phrases.append(reaction)
        phrases.append(ORDER_FILLER[len(phrases) % len(ORDER_FILLER)])
    return phrases


def _with_frozen_weights(action):
    """Запускает действие с ЗАМОРОЖЕННЫМИ весами позиций.

    LR_W = 0 — веса не сходят со стартовых равных (точное среднее
    этапов 179–231); подмена честна на время пробы и ОБЯЗАТЕЛЬНО
    восстанавливается (проверки идут одним процессом: чужой шаг
    не должен протекать в остальные проверки; прецедент —
    _with_depth этапа 186).
    """
    from agi.core import embedtrain

    saved = embedtrain.LR_W
    embedtrain.LR_W = 0.0
    try:
        return action()
    finally:
        embedtrain.LR_W = saved


def check_order_seen() -> None:
    """Слепоты больше нет: два порядка одного мешка — разные слои."""
    model = _fresh_model()
    for phrase in _order_corpus(12):
        model.hear(phrase)
    hidden_one = model._trainer.hidden(model, ["пони", "видит", "кенгуру"])
    hidden_two = model._trainer.hidden(model, ["кенгуру", "видит", "пони"])
    expect(
        "порядок: скрытый слой различает порядок мешка",
        hidden_one != hidden_two,
        "равные слои — мешок слов слеп и после учёбы")
    # Паритет со средним: на равных весах слои совпадают (старт
    # весов — прежнее поведение до буквы; обучение их развело).
    fresh = _fresh_model()
    start_one = fresh._trainer.hidden(fresh, ["пони", "видит", "кенгуру"])
    start_two = fresh._trainer.hidden(fresh, ["кенгуру", "видит", "пони"])
    expect(
        "порядок: равные веса = прежнее среднее (паритет старта)",
        start_one == start_two,
        "стартовые веса обязаны быть точным средним этапов 179–231")


def check_recency_learned() -> None:
    """Свойство близости: слово у цели весит больше дальнего."""
    model = _fresh_model()
    for phrase in NATURAL_CORPUS:
        model.hear(phrase)
    weights = model._posw
    expect(
        "порядок: вес позиции у цели выше дальнего (свойство близости)",
        weights[0] > weights[2],
        "веса: {}".format([round(value, 3) for value in weights]))
    expect(
        "порядок: веса нормированы (сумма 1, масштаб прежний)",
        abs(sum(weights) - 1.0) < 1e-6,
        "сумма: {}".format(round(sum(weights), 6)))


def check_honest_win() -> None:
    """Выигрыш честен: обучаемые веса бьют замороженное среднее."""
    phrases = _order_corpus(40)

    def adaptive():
        model = _fresh_model()
        for phrase in phrases:
            model.hear(phrase)
        return model.hits(), model.tried()

    def frozen():
        model = _fresh_model()
        for phrase in phrases:
            model.hear(phrase)
        return model.hits(), model.tried()

    adapt_hits, adapt_tried = adaptive()
    frozen_hits, frozen_tried = _with_frozen_weights(frozen)
    expect(
        "порядок: обучаемые веса угадывают лучше среднего",
        adapt_hits > frozen_hits,
        "веса {}/{} против среднего {}/{}".format(
            adapt_hits, adapt_tried, frozen_hits, frozen_tried))
    # Заморозка восстановлена (изоляция проверок).
    from agi.core import embedtrain

    expect(
        "порядок: подмена шага весов не протекает в остальные проверки",
        embedtrain.LR_W > 0,
        str(embedtrain.LR_W))


def check_degenerate_safe() -> None:
    """Вырожденные веса не роняют модель (делить на нуль нельзя)."""
    model = _fresh_model()
    model.hear("кит плавает в океане")
    model.hear("акула плавает в море")
    # Обучение честно может обнулить бесполезную позицию: дальние
    # слова решают, ближняя — шум. Контекст из одного слова попал
    # в обнулённую позицию — откат к среднему, не ZeroDivisionError
    # (живая проба ревизии: падение живой программы на унаследованных
    # данных было именно здесь).
    model._posw = [0.0, 0.0, 1.0]
    hidden = model._trainer.hidden(model, ["кит"])
    expect(
        "порядок: вырожденные веса — скрытый слой жив (откат к среднему)",
        hidden is not None,
        "слой обязан жить откатом к среднему")
    guess = model.foresee(["кит"])
    expect(
        "порядок: прогноз на вырожденных весах не падает",
        isinstance(guess, list),
        str(guess))
    model.hear("кит поёт песни")
    expect(
        "порядок: учёба на вырожденных весах не падает",
        True,
        "hear прошёл без исключения")


def check_internal_isolated() -> None:
    """Изоляция: внутренние пары само-моделей веса не двигают."""
    model = _fresh_model()
    before = list(model._posw)
    # Внутренний поток (токены с двоеточием — пространство имён
    # само-моделей, этап 188): те же градиенты для векторов, но
    # публичные веса позиций чужим потоком не пишутся.
    model.teach([], ["вид:факт"])
    model.teach(["вид:факт"], ["вид:вывод"])
    expect(
        "порядок: внутренний поток не двигает веса позиций",
        list(model._posw) == before,
        "веса до {} после {}".format(before, model._posw))


def check_determinism() -> None:
    """Одна учёба — одни веса (никакой системной случайности)."""
    phrases = _order_corpus(12)

    def trained():
        model = _fresh_model()
        for phrase in phrases:
            model.hear(phrase)
        return list(model._posw), model.hits(), model.tried()

    one = trained()
    two = trained()
    expect(
        "порядок: детерминизм — одна учёба, одни веса",
        one == two,
        "{} против {}".format(one, two))


def check_persistence() -> None:
    """Перезапуск: веса переживают save/load (поле «posw»)."""
    data = isolated_data_dir()
    try:
        from agi.core.state import AppState

        state = AppState()
        for phrase in _order_corpus(12):
            state.embed.hear(phrase)
        before = list(state.embed._posw)
        state.embed.flush()
        del state
        restarted = AppState()
        # Хранилище квантует веса четырьмя знаками (как векторы —
        # честная потеря точности названа в embedstore): сверка
        # с допуском квантования, не побитовая.
        expect(
            "порядок: перезапуск — веса пережили рестарт",
            len(restarted.embed._posw) == len(before)
            and all(abs(one - two) < 1e-3
                    for one, two in zip(restarted.embed._posw, before)),
            "до {} после {}".format(
                [round(value, 3) for value in before],
                [round(value, 3)
                 for value in restarted.embed._posw]))
        # Старый файл без поля «posw» (эволюция формата): читается
        # стартовыми равными весами — среднее, не слом.
        import json

        raw = json.loads((restarted.embed._path).read_text(
            encoding="utf-8"))
        del raw["posw"]
        (restarted.embed._path).write_text(
            json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        again = AppState()
        expect(
            "порядок: старый файл без поля — честные равные веса",
            all(abs(value - 1.0 / 3) < 1e-9
                for value in again.embed._posw),
            "веса: {}".format([round(value, 3)
                               for value in again.embed._posw]))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """Живая программа: практика при старте жива, мера видна."""
    from checklib import run_program

    data = isolated_data_dir()
    try:
        speech = "".join(phrase + "\n" for phrase in _order_corpus(3))
        output = run_program(speech + "статус\nвыход\n").stdout
        expect(
            "порядок: живой запуск — практика и мера живы",
            "нейро-предсказание" in output,
            output[-200:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 232 — одной строкой для tools/selfcheck.py."""
    check_order_seen()
    check_recency_learned()
    check_honest_win()
    check_degenerate_safe()
    check_internal_isolated()
    check_determinism()
    check_persistence()
    check_live_program()


if __name__ == "__main__":
    run_all()
