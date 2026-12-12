# -*- coding: utf-8 -*-
"""Сборка само-моделей нейро-основы и файл проводки хранения (этап 208).

Гигиена потолка 500 строк методики (правило «файл растёт — делим»;
сессия 10.12.2026, ревизия 17): embed.py перерос потолок (518 строк
при заявленном в «Глобальных планах» гигиенной остатке). Деление —
по прецеденту embedwords.py (этап 188, вынесен из embed.py) и
embedtext.py: модель (embed.py) хранит ДАННЫЕ и живой оборот
(прогноз → сверка → учёба), а ЗДЕСЬ живёт ПРОВОДКА — сборка частей,
которые несут свои протоколы:

- ownmodel.OwnModel — модель себя (этап 187): предсказание
  собственных ответов;
- branchmodel.BranchModel — модель ветвей (этап 188): предсказание
  ВИДА будущего ответа, токены «вид:…»;
- eventmodel.EventModel — модель событий восприятия (этап 189):
  цепочка «событие -> событие», токены «событие:…»;
- embedvision.VisionBridge — зрительный мост (этап 201): векторы
  слов-классов в пространстве признаков;
- embedspace.Projection — проекция зрения в смысл (этап 223);
- embedecho.EchoBridge — слуховой мост (этап 224): векторы слов-
  классов в пространстве признаков слуха;
- embedsound.SoundProjection — проекция слуха в смысл (этап 224).

Каждая часть — СВОЙ модуль со своим докстрингом и своими проверками
(этапов 187–189, 201); перенос без изменений смысла: embed.Embed
зовёт attach(self) в __init__ — имена self.own/self.branch/
self.events/self.vision работают как раньше (старый код и проверки
не меняются вовсе — правило «одно изменение — минимум мест правки»;
прецедент — переэкспорты mindimports).

Хранение (pack/restore в _save/_load) осталось у модели: формат
файла — договор embedstore и модели, проводка его не касается.
"""
from __future__ import annotations

from . import branchmodel, embedvision, eventmodel, ownmodel


def attach(model) -> None:
    """Собирает само-модели на модели: own / branch / events / vision.

    Порядок сборки — порядок появления этапов (187, 188, 189, 201):
    чтение докстринга embed.py видит историю слияний сверху вниз.
    Каждая часть получает модель (словарь и градиент общие — один
    ученик на все потоки опыта, шаг 6в столпа «Обучаемая основа»).
    """
    # Модель себя (этап 187, шаг 6в столпа «Обучаемая основа»):
    # слияние табличного предсказателя собственных ответов
    # (selfpredict.py, этап 172) в единый обучаемый субстрат —
    # протокол с мерой живёт в ownmodel.OwnModel, словарь и градиент
    # общие с речью (один ученик на все потоки опыта).
    model.own = ownmodel.OwnModel(model)
    # Модель ветвей (этап 188, тот же шаг 6в): слияние табличной
    # модели ВИДА собственного ответа (branchpredict.py, этап 173) —
    # протокол с мерой живёт в branchmodel.BranchModel, цепочка
    # «вид -> вид» тем же градиентным шагом, токены «вид:…».
    model.branch = branchmodel.BranchModel(model)
    # Модель событий восприятия (этап 189, завершение шага 6в):
    # слияние табличного предсказателя потока чувств
    # (sensepredict.py, этап 174) — протокол с мерой живёт
    # в eventmodel.EventModel, цепочка «событие -> событие»
    # токенами «событие:…» — табличных предсказателей нет.
    model.events = eventmodel.EventModel(model)
    # Зрительный мост (этап 201, ревизия 12 разбора: зрение —
    # слепой контур рядом с обучаемым субстратом): у слов-классов
    # картинок появляется вектор в ПРОСТРАНСТВЕ ПРИЗНАКОВ,
    # обучаемый той же ошибкой предсказания (embedvision). Мост
    # не трогает словарь и векторы смысла: глаза — отдельное
    # измерение опыта; переживает перезапуск файлом embed.json.
    model.vision = embedvision.VisionBridge()
    # Проекция «признаки -> скрытый слой смысла» (этап 223, ревизия
    # 27 разбора: материал этапа 204 возвращён по своему условию —
    # корпус речи развёл выходные векторы класс-слов, косинусы
    # 0.6–0.87 → ≤ 0.35). Матрица W переводит признаки картинки
    # в ТО ЖЕ предсказание, каким живёт речь: пиксели впервые входят
    # в пространство смысла, а не смотрят на него со стороны строкой
    # имени класса. Векторы смысла не двигаются (шаг пишет только
    # матрицу); переживает перезапуск файлом embed.json (поле "space").
    from . import embedspace
    model.space = embedspace.Projection()
    # Слуховой мост (этап 224, ревизия 28: содержимое звука не
    # входило в обучаемое пространство — только слова имён файлов,
    # тот же разрыв, что у зрения до этапа 201): у слов-классов
    # звуков появляется вектор в ПРОСТРАНСТВЕ ПРИЗНАКОВ СЛУХА
    # (embedecho), обучаемый той же ошибкой предсказания. Мост
    # не трогает словарь и векторы смысла: уши — отдельное
    # измерение опыта; переживает перезапуск файлом embed.json
    # (поле "echo").
    from . import embedecho
    model.echo = embedecho.EchoBridge()
    # Проекция громкостей в пространство смысла (этап 224, вторая
    # половина): матрица переводит признаки звука в ТО ЖЕ
    # предсказание, каким живёт речь (протокол проекции зрения,
    # этап 223); шаг пишет только матрицу, переживает перезапуск
    # файлом embed.json (поле "sspace").
    from . import embedsound
    model.sspace = embedsound.SoundProjection()


def wire_save(model) -> None:
    """Пишет модель в файл атомарно (проводка хранения, этап 223).

    Гигиена потолка: embed.py держит ДАННЫЕ и живой оборот, ФОРМАТ
    файла — договор embedstore и модели, а ЗДЕСЬ живёт проводка
    «какие части в какие поля» (порядок полей — порядок появления
    этапов). Неудачное сохранение не роняет модель (тихие ошибки).
    """
    model._dirty = False
    if model._path is None:
        return
    from . import embedstore
    embedstore.save(model._path, model._words, model._vec_in,
                    model._vec_out, model._follows, model._hits,
                    model._tried, model._total, model._trainer.pairs,
                    model._sense_count, model.own.pack(),
                    model._curiosity, model.branch.pack(),
                    model.events.pack(), model._trainer.ipairs,
                    model.vision.pack(),
                    sorted(model._user_words),
                    model._code_pos,
                    model.space.pack(),
                    model.echo.pack(),
                    model.sspace.pack(),
                    model._posw)


def wire_load(model, dim: int, vocab_cap: int) -> None:
    """Читает модель из файла; битый файл — пустая модель (этап 223).

    Чужой формат молча отбрасывается: потеря модели не роняет
    программу, нейро-основа выучится заново из живой речи. Порядок
    restore — порядок появления частей (этапы 187–223); старый файл
    без новых полей читается честными пустотами (эволюция формата).
    """
    from . import embedstore
    data = embedstore.load(model._path, dim, vocab_cap)
    model._words = data["words"]
    model._vocab = {word: index
                    for index, word in enumerate(model._words)}
    model._vec_in = data["vec_in"]
    model._vec_out = data["vec_out"]
    model._follows = data["follows"]
    model._hits = data["hits"]
    model._tried = data["tried"]
    model._total = data["total"]
    model._trainer.pairs = data["pairs"]
    model._trainer.ipairs = data["ipairs"]
    model._sense_count = data["sense"]
    model.own.restore(data["own"])
    model.branch.restore(data["branch"])
    model.events.restore(data["events"])
    model.vision.restore(data.get("vision"))
    model._curiosity = data["curious"]
    # Книга голоса (этап 202) читается кирпичиком restore.
    from . import embedvoice
    embedvoice.restore(model, data.get("user_words", []))
    # Позиция чтения карты кода (этап 222): старый файл без поля
    # читается нулём — чтение карты начнётся с начала.
    model._code_pos = data.get("code", 0)
    # Проекция признаков в пространство смысла (этап 223): старый
    # файл без поля "space" читается свежей проекцией (эволюция
    # формата, не слом — как поле "vision" моста).
    model.space.restore(data.get("space"))
    # Слуховой мост и проекция (этап 224): старый файл без полей
    # "echo"/"sspace" читается пустым мостом и свежей проекцией
    # (эволюция формата, не слом — как "vision"/"space" до них).
    model.echo.restore(data.get("echo"))
    model.sspace.restore(data.get("sspace"))
    # Веса позиций скрытого слоя (этап 232): длина обязана совпасть
    # с глубиной контекста двигателя (чужая длина — стартовые равные
    # веса, эволюция формата, не слом); хранилище уже проверило
    # числа (0..1), здесь — только договор размеров.
    from . import embedtrain
    if isinstance(data.get("posw"), list) \
            and len(data["posw"]) == embedtrain.CONTEXT:
        model._posw = list(data["posw"])
