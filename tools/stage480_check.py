# -*- coding: utf-8 -*-
"""Проверки этапа 480 — обучаемые веса Потока (признаки, классы, учение, живой путь).

Кирпичики без запуска программы (секунды): суффикс, голова фразы, ключи
признаков; классы слов из счёта — похожие по продолжениям слова в одном
классе; веса учатся (потеря падает), вероятности честно не выше единицы,
слабые клетки срезаются; МАЛЫЙ ОПЫТ: процедурный язык с новыми
сочетаниями известных слов — веса точнее счёта и не портятся эпохами. Живой путь: оборот учит веса
сразу, сон идёт по истории эпоха за эпохой, запись и чтение возвращают
веса, порождение берёт кандидатов обоих взглядов, строка состояния
называет веса. Восприятие токенами: слова картинки и звука с
маркером <с> входят в тот же поток. Хранение: байты и обратно.

Запуск: selfcheck --stages 480.
"""
from __future__ import annotations

import math
import random
import tempfile
import time
from pathlib import Path

from checklib import ROOT, expect  # noqa: F401 — ROOT: путь репозитория

from agi.stream import TINY, Stream
from agi.stream.classes import Classes
from agi.stream.counter import Counter
from agi.stream.config import DEFAULT
from agi.stream.features import head_of, suffix
from agi.stream.tokens import AGENT_ID, END_ID, USER_ID, Vocab
from agi.stream.wstore import dumps as dumps_w, loads as loads_w
from agi.stream.weights import Weights

STORY = ("кот спит на диване . кот ест рыбу . пёс бегает во дворе . "
         "пёс спит в будке . кошка спит на солнце . ворона летит над лесом . ")


def _corpus() -> tuple:
    vocab = Vocab(TINY)
    ids = [USER_ID] + vocab.encode(STORY * 30) + [AGENT_ID]
    vocab.count(ids)
    counter = Counter(4, 8.0)
    counter.learn(ids)
    classes = Classes(6)
    classes.rebuild(vocab, counter)
    weights = Weights(0.3, 4)
    weights.learn(ids, vocab, classes)
    return vocab, counter, classes, weights


def check_features() -> None:
    """Суффикс, голова фразы, ключи признаков (классы — отрицательные ключи)."""
    vocab = Vocab(TINY)
    text = [USER_ID] + vocab.encode("пёс спит на диване")
    marks = vocab.sentence_marks()
    expect("480 суффикс: последние три знака, у короткого — 0",
           suffix("диване") == suffix("сане") != suffix("диван") and suffix("кот") == 0 and suffix(None) == 0)
    expect("480 голова фразы: первый токен после маркера",
           head_of(text, marks) == vocab.id_of("пёс") and head_of(text[:3], marks) == vocab.id_of("пёс"))
    classes = Classes(6)
    classes.table = {vocab.id_of("диване"): 5, vocab.id_of("спит"): 7}
    from agi.stream.features import featurize
    keys = featurize(text, vocab, classes)
    expect("480 признаки: слово, два пропуска, точная пара и тройка (этап 484), голова, суффикс и класс (отрицательный)",
           len(keys) == 8 and sum(1 for k in keys if k < 0) == 1, str(keys))


def check_classes() -> None:
    """Похожие по продолжениям слова — в одном классе."""
    vocab, counter, classes, _ = _corpus()
    expect("480 классы: слова из счёта получили класс", classes.size() > 0 and classes.of(vocab.id_of("кот")) >= 0)
    expect("480 классы: не встреченное слово — без класса", classes.of(1234567) == -1)
    back = Classes.from_json(classes.to_json())
    expect("480 классы: запись и чтение без потерь", back.table == classes.table and back.size() == classes.size())


def check_weights() -> None:
    """Учение, честная вероятность, обрезка слабых клеток."""
    vocab, _, classes, weights = _corpus()
    first = weights.learn([USER_ID] + vocab.encode(STORY) + [AGENT_ID], vocab, classes)
    again = weights.learn([USER_ID] + vocab.encode(STORY) + [AGENT_ID], vocab, classes)
    expect("480 веса: потеря на втором проходе ниже", again < first, "{:.2f} -> {:.2f}".format(first, again))
    ids = [USER_ID] + vocab.encode("кот спит") + [AGENT_ID]
    view = weights.view(ids, vocab, classes)
    total = sum(view.probs.values()) + view.rest
    expect("480 веса: кандидаты и остальное в сумме — единица", abs(total - 1.0) < 1e-9, str(total))
    expect("480 веса: неизведанный номер получает долю остального",
           0.0 < view.p_of(vocab.id_of("лесом")) <= view.rest + 1e-12)
    total_cells = sum(len(row) for row in weights.w.values())
    budget = total_cells // 2
    cut = weights.prune(budget)
    expect("480 веса: слабые клетки срезаны до бюджета",
           cut > 0 and weights.nodes() == total_cells - cut and weights.nodes() <= budget,
           "{} -> {} (срезано {})".format(total_cells, weights.nodes(), cut))
    expect("480 веса: скорость учёбы не ниже 1000 токенов/с", _speed(vocab, classes) >= 1000)


def _speed(vocab, classes) -> float:
    weights = Weights(0.3, 4)
    ids = [USER_ID] + vocab.encode(STORY * 20)
    began = time.monotonic()
    weights.learn(ids, vocab, classes)
    return len(ids) / (time.monotonic() - began)


SUBJECTS = ["кнажар", "дросор", "пливир", "тулан", "меларт", "грасен", "зорт", "халан",
            "жувар", "кивин", "сэлор", "рунар", "беден", "стукор", "лавир", "шоныр"]
VERBS = ["дорус", "нелус", "биртус", "камус", "ловус", "ситус", "радус", "пумус",
         "терус", "жолис", "викал", "клус", "марус", "нулус", "сэлал", "хилус"]
OBJECTS = ["теном", "клевом", "сарлом", "дуном", "белном", "ривом", "глом", "станом",
           "леном", "тровом", "кином", "дэлом", "жалом", "пуром", "свилом", "моном"]


def _ppls(counter, weights, classes, vocab, train: str, held: str) -> tuple:
    """Перплексии счёта и весов на отложенных предложениях процедурного языка."""
    ti = [USER_ID] + vocab.encode(train) + [END_ID]
    hi = [USER_ID] + vocab.encode(held) + [END_ID]
    vocab.count(ti)
    counter.learn(ti)
    classes.rebuild(vocab, counter)
    pc = counter.probs(counter.hashes(ti[-4:]), hi)
    return (math.exp(-sum(map(math.log, pc)) / len(pc)), ti, hi)


def check_generalization() -> None:
    """Малый опыт, большие классы: новые сочетания известных слов — веса точнее счёта.

    Процедурный язык «субъект глагол объект» из выдуманных слов с выучиваемым
    узором окончаний; 400 предложений учёбы, 150 отложенных — большинство пар
    субъект-глагол и глагол-объект в отложенных НОВЫЕ. Счёт их не видел —
    откат к частотам; веса узнают узор окончаний. Пять эпох — проверка
    устойчивости: сон прогоняет историю многократно.
    """
    rng = random.Random(480)
    vocab = Vocab(TINY)
    make = lambda: " ".join((rng.choice(SUBJECTS), rng.choice(VERBS), rng.choice(OBJECTS))) + " . "
    train = "".join(make() for _ in range(400))
    held = "".join(make() for _ in range(150))
    counter, classes = Counter(4, 8.0), Classes(6)
    ppls = _ppls(counter, Weights(0.3, 12), classes, vocab, train, held)
    ppl_count, ti, hi = ppls[0], ppls[1], ppls[2]
    weights = Weights(0.3, 12)
    unseen = sum(1 for a, b in zip(hi, hi[1:]) if vocab.word_of(a) in SUBJECTS
                and (a, b) not in set(zip(ti, ti[1:])))
    expect("480 сценарий: отложенные пары субъект-глагол по большей части новые",
           unseen >= 15, "новых {}".format(unseen))
    curve = []
    for _ in range(5):
        weights.learn(ti, vocab, classes)
        curve.append(math.exp(sum(weights.losses(hi, vocab, classes, ti[-32:])) / len(hi)))
    expect("480 обобщение: веса точнее счёта уже после первого прохода",
           curve[0] < ppl_count * 0.8, "веса {:.1f}, счёт {:.1f}".format(curve[0], ppl_count))
    expect("480 обобщение: повторные проходы портят веса — поэтому живая система учит один раз (этап 484)",
           curve[-1] > curve[0], "веса {:.1f} -> {:.1f}, счёт {:.1f}".format(
               curve[0], curve[-1], ppl_count))


def check_stream() -> None:
    """Живой путь: оборот ИЗМЕРЯЕТ веса, сон учит очередь один раз (этап 484), запись/чтение, порождение, статус."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        stream = Stream(TINY, folder)
        stream.turn("кот спит", "да")
        expect("480 оборот измеряет веса сразу (учит их сон — этап 484)",
               stream.weights.nodes() == 0 and stream.wloss is not None and len(stream.wqueue) > 0)
        before, queued = stream.weights.nodes(), len(stream.wqueue)
        stream.text(STORY * 40)
        expect("480 файл не учит веса в основном потоке (их учит сон из очереди)",
               stream.weights.nodes() == before and len(stream.wqueue) > queued)
        queued = len(stream.wqueue)
        expect("480 сон без опыта молчит", Stream(TINY).replay_step() is None)
        for _ in range(3):
            stream.replay_step()
        expect("480 сон: веса выучили окно очереди, курсор замера двинулся",
               stream.weights.nodes() > before and len(stream.wqueue) < queued and stream.wcursor > 0
               and stream.wloss is not None)
        guard = 0
        while (len(stream.wqueue) >= TINY.window or stream.wepochs == 0) and guard < 2000:   # этап 504: веса учат 8 окон за шаг — очередь сливается раньше круга счёта
            stream.replay_step()
            guard += 1
        stream.replay_step()
        expect("480 сон: пройдя историю, веса НЕ переучиваются (очередь слита, второй круг — замер счёта)",
               stream.wepochs >= 1 and len(stream.wqueue) < TINY.window)
        drained = stream.weights.steps
        for _ in range(4):
            stream.replay_step()
        expect("480 сон: после слива очереди веса стоят", stream.weights.steps == drained)
        expect("480 сон: доля весов в смеси — число от 0 до 1", 0.0 <= stream.wshare <= 1.0)
        expect("480 статус называет веса", "веса: клеток" in stream.status_line())
        before_repeats = stream.absorb_c
        for _ in range(5):
            stream.turn("кот спит", "да")
        expect("480 мера поглощения растёт с повтором (счёт точен на шаблоне)",
               stream.absorb_c > before_repeats + 0.15, "{} -> {}".format(before_repeats, stream.absorb_c))
        stream.save()
        again = Stream(TINY, folder)
        expect("480 сохранность: веса, классы, курсор и история пережили перезапуск",
               again.weights.nodes() == stream.weights.nodes() and again.wcursor == stream.wcursor
               and again.wqueue == stream.wqueue
               and again.history == stream.history and again.classes.table == stream.classes.table,
               "клетки {} / {}, курсор {} / {}, история {} / {}".format(
                   stream.weights.nodes(), again.weights.nodes(), stream.wcursor, again.wcursor,
                   len(stream.history), len(again.history)))
        expect("480 сохранность: веса по-токенно те же после чтения", again.weights.w == stream.weights.w)
        expect("480 доля весов учится на живом обороте", 0.0 < stream.wshare < 1.0, str(stream.wshare))
        expect("480 мера поглощения речи: доли счёта и весов названы и в пределах 0…1",
               0.0 <= stream.absorb_c <= 1.0 and 0.0 <= stream.absorb_w <= 1.0
               and "речь предсказана заранее" in stream.status_line(),
               "{} {} | {}".format(stream.absorb_c, stream.absorb_w, stream._absorb_line()))
        stream.wshare = again.wshare = 0.5
        stream.share = again.share = 0.0      # кусочный взгляд — поток элементов не хранится (эпоха 479)
        here, there = stream.forecast(stream.context("кот")), again.forecast(again.context("кот"))
        expect("480 сохранность: порождение после перезапуска то же",
               here[0] == there[0] and here[2] == there[2]
               and all(abs(a - b) < 0.1 for a, b in zip(here[1], there[1])),
               "{} против {}".format(here, there))
        found = again.forecast(again.context("кот"))
        expect("480 порождение с весами в смеси работает", found is not None and len(found) == 3)


def check_perception() -> None:
    """Слова чувств и швы: картинка и звук входят в поток токенами с маркером <с>."""
    from agi.core import imagefeed
    from agi.core.state import AppState
    from agi.perception import words
    from agi.stream.tokens import EVENT_ID
    vector = [0.02] * 16 + [0.0] * 25
    vector[3 * 4 + 3] = 0.7
    seen = words.image_words(10, 40, vector)
    expect("480 слова картинки: яркость, цвет, пропорции, размер",
           seen == ["картинка", "яркая", "чёрная", "высокая", "маленькая"], str(seen))
    heard = words.sound_words([0.5, 0.05, 0.6, 0.02], [1, 3], 6000)
    expect("480 слова звука: громкость, ровность, паузы, длина",
           heard == ["звук", "негромкий", "неровный", "с паузами", "длинный"], str(heard))
    expect("480 пустой звук честно пуст", words.sound_words([], [], 0) == ["звук", "пустой"])
    red = [0.02] * 16 + [0.0] * 25
    red[3] = 0.6
    blue = [0.02] * 16 + [0.0] * 25
    blue[8 + 3] = 0.6
    frames = words.video_words([red, red, blue, blue], [0, 2])
    expect("480 слова видео: сцены по порядку времени — кадр-представитель",
           frames == ["видео", "кадр", "красная", "кадр", "синяя"], str(frames))
    stream = Stream(TINY)
    stream.event("картинка яркая квадратная маленькая")
    expect("480 событие чувств входит в поток с маркером <с>",
           stream.tokens == 5 and EVENT_ID in stream.history, str(stream.history))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "красная.ppm"
        path.write_text("P3\n2 2\n255\n255 0 0 255 0 0 0 0 255 0 0 255\n", encoding="utf-8")
        state = AppState(ram=True)
        imagefeed.read_image(path, (path.stat().st_size, 0.0), state)
        expect("480 живой шов: посмотренная картинка — событие в потоке",
               EVENT_ID in state.stream.history
               and any(state.stream.vocab.word_of(one) == "фиолетовая" for one in state.stream.history),
               str([state.stream.vocab.word_of(one) for one in state.stream.history]))
        expect("480 событие не учит веса в основном потоке", state.stream.weights.nodes() == 0)


def check_store() -> None:
    """Байты и обратно: клетки, шаги, сдвиг остального."""
    vocab, _, classes, weights = _corpus()
    again = loads_w(dumps_w(weights), 0.3, 4)
    expect("480 хранение: клетки, шаги и сдвиг без потерь",
           again is not None and again.w == weights.w and again.g == weights.g
           and again.steps == weights.steps and again.other == weights.other)
    expect("480 хранение: чужой файл — честный None", loads_w(b"garbage", 0.3, 4) is None)
    fresh = Weights(0.3, 4)
    fresh.learn([1, 2, 3] * 50, vocab, classes)
    fresh.stale()
    expect("480 классы пересчитаны: клетки классов забыты", all(f > 0 for f in fresh.w))


def run_all() -> None:
    check_features()
    check_classes()
    check_weights()
    check_generalization()
    check_stream()
    check_perception()
    check_store()
