# -*- coding: utf-8 -*-
"""Проверки этапа 483 — ствол памяти: память опыта отвечает первой.

Кирпичики без запуска программы (секунды): заполнители без позиции
(«где живут киты?» -> «в океане»); тире — слово предложения; слышанное
по основе («киты» -> «китов»); вопрос по вопросному слову без «?»; счёт
слов вопросов переживает запись; слова-связки выучиваются из опыта;
наследование по классу («ворона откладывает яйца?» -> «вероятно»); тема
(«расскажи про китов»); признание утверждения со связанным предложением.
Живой путь: утверждение признано и не названо мнением; вопрос без «?»
без ответа падает в запасной (пробел живёт); нейро-порождение молчит
под вопросом; ствол — пол сегмента роутера; кандидат связей живёт после
признания; рассказ героя собирает 3 факта.

Запуск: selfcheck --stages 483.
"""
from __future__ import annotations

import time

from checklib import expect, repl_turn  # noqa: F401 — ROOT: путь репозитория

from agi.core import answerkind, router, roleparse, skillreg
from agi.core.state import AppState
from agi.stream import TINY, Stream, recall, trunk
from agi.stream.align import pair


def _wired(stream):
    """Швы ядра для потока без состояния: словарь вопросных слов и слова-связки (ставит agi/core/state.py)."""
    stream.question_word = roleparse.QUESTION_WORDS
    stream.link_words = ("это", "—")
    return stream


def _taught():
    """Поток с малым опытом: факты о китах, акулах, вороне и классе птиц."""
    stream = _wired(Stream(TINY))
    for said in ("киты дышат лёгкими", "акулы дышат жабрами", "киты живут в океане",
                 "у китов есть плавники", "ворона это птица", "киты это рыбы",
                 "птицы откладывают яйца", "я люблю кофе"):
        stream.turn(said, "хорошо")
    return stream


def check_fillers() -> None:
    """Заполнители: один спрос и сплошной отрезок эпизода — ответ, где бы он ни стоял."""
    stream = _taught()
    vocab, matcher = stream.vocab, stream.matcher
    found = pair(vocab.encode("где живут киты"), vocab.encode("киты живут в океане"), matcher)
    expect("483: один спрос — отрезок «в океане» целиком",
           [vocab.word_of(one) for one in found.fillers()] == ["в", "океане"], str(found.fillers()))
    runs = [[vocab.word_of(one) for one in run] for run in found.filler_runs()]
    expect("483: отрезки-ответы цельными фразами", runs == [["в", "океане"]], str(runs))
    two = pair(vocab.encode("кто дышит"), vocab.encode("киты дышат лёгкими"), matcher)
    expect("483: два отрезка — прежнее правило соседства («кто» в начале -> «киты»)",
           [vocab.word_of(one) for one in two.fillers()] == ["киты"], str(two.fillers()))


def check_episodes() -> None:
    """Тире — слово; слышанное по основе; вопрос по вопросному слову; счёт вопросов в файле."""
    stream = _wired(Stream(TINY))
    vocab = stream.vocab
    parts = stream.episodes.sentences("ворона — птица", vocab)
    expect("483: тире осталось словом предложения",
           len(parts) == 1 and [vocab.word_of(one) for one in parts[0][0]] == ["ворона", "—", "птица"],
           str(parts))
    for said in ("киты дышат лёгкими", "кто дышит лёгкими?", "кто дышит жабрами?"):
        stream.turn(said, "хорошо")
    asked = stream.episodes.heard_in_statements(vocab.id_of("китов"), vocab)
    expect("483: «китов» слышано после «киты» (основа)", asked > 0, str(asked))
    expect("483: чужое слово не слышано", stream.episodes.heard_in_statements(vocab.id_of("акула"), vocab) == 0)
    expect("483: слово вопроса выучено счётом", stream.episodes.ask_like(vocab.id_of("кто")))
    asked_parts = stream.episodes.sentences("сколько стоит кофе!", vocab, stream.question_word)
    expect("483: вопросное слово без «?» — вопрос, не знание",
           asked_parts and asked_parts[0][1], str(asked_parts))
    from pathlib import Path
    said = len([one for one in stream.episodes.items() if one.source == 0])
    stream.turn("сколько стоит кофе!", "не знаю")
    expect("483: вопрос с «!» не стал эпизодом",
           len([one for one in stream.episodes.items() if one.source == 0]) == said)
    folder = Path(__import__("tempfile").mkdtemp())
    stream.folder = folder
    stream.save()
    again = Stream(TINY, folder)
    expect("483: слово вопроса пережило перезапуск", again.episodes.ask_like(again.vocab.id_of("кто")))
    expect("483: слышанное по основе пережило перезапуск",
           again.episodes.heard_in_statements(again.vocab.id_of("китов"), again.vocab) > 0)


def check_links() -> None:
    """Слова-связки выучиваются: две встречи середины, не одна."""
    stream = Stream(TINY)
    vocab = stream.vocab
    stream.turn("коты едят рыбу", "хорошо")
    expect("483: одна встреча — не связка", not trunk.links(stream.episodes, vocab))
    stream.turn("ворона это птица", "хорошо")
    stream.turn("киты это рыбы", "хорошо")
    words = {vocab.word_of(one) for one in trunk.links(stream.episodes, vocab)}
    expect("483: «это» — выученная связка", "это" in words, str(words))
    stream.turn("собака — друг", "хорошо")
    stream.turn("кошка — зверь", "хорошо")
    words = {vocab.word_of(one) for one in trunk.links(stream.episodes, vocab)}
    expect("483: тире — выученная связка", "—" in words, str(words))


def check_inherit() -> None:
    """Наследование по классу: вывод через выученную связку, честно «вероятно»."""
    stream = _taught()
    vocab, matcher, episodes = stream.vocab, stream.matcher, stream.episodes
    found = trunk.question(episodes, "ворона откладывает яйца?", vocab, matcher)
    expect("483: ворона откладывает яйца — вероятно",
           found is not None and found.mode == trunk.INHERIT
           and found.text(vocab).startswith("вероятно: ворона откладывает яйца")
           and "ворона это птица" in found.text(vocab) and "вывод через класс, не факт" in found.text(vocab),
           found.text(vocab) if found else "нет ответа")
    none = trunk.question(episodes, "акулы откладывают яйца?", vocab, matcher)
    expect("483: без связи для акул наследования нет",
           none is None or none.mode != trunk.INHERIT, none.text(vocab) if none else "")
    fresh = _wired(Stream(TINY))
    for said in ("ворона — птица", "киты — рыбы", "птицы откладывают яйца"):
        fresh.turn(said, "хорошо")
    dash = trunk.question(fresh.episodes, "ворона откладывает яйца?", fresh.vocab, fresh.matcher)
    expect("483: связка тире тоже наследует",
           dash is not None and dash.mode == trunk.INHERIT and "вероятно" in dash.text(fresh.vocab),
           dash.text(fresh.vocab) if dash else "нет ответа")
    confirm = recall.ask(episodes, "киты дышат лёгкими?", vocab, matcher)
    expect("483: подтверждение слышанного на месте", confirm is not None and confirm.mode == recall.CONFIRM)


def check_topic_ack() -> None:
    """Тема — предложениями опыта; признание — со связанным предложением."""
    stream = _taught()
    vocab, matcher, episodes = stream.vocab, stream.matcher, stream.episodes
    for said in ("расскажи про китов", "про китов"):
        found = trunk.respond(episodes, said, vocab, matcher)
        expect("483: тема «{}» — предложения о китах".format(said),
               found is not None and found.mode == trunk.TOPIC
               and "«киты дышат лёгкими»" in found.text(vocab)
               and "«киты живут в океане»" in found.text(vocab)
               and "«акулы дышат жабрами»" not in found.text(vocab),
               found.text(vocab) if found else "нет ответа")
    not_topic = trunk.respond(episodes, "где живут киты", vocab, matcher, allow_ack=False)
    expect("483: знакомое слово не последнее — не тема", not_topic is None)
    found = trunk.respond(episodes, "у китов есть хвосты", vocab, matcher)
    expect("483: признание со связанным предложением",
           found is not None and found.mode == trunk.ACK
           and found.text(vocab).startswith("Услышал и запомнил: «у китов есть хвосты»")
           and "«у китов есть плавники»" in found.text(vocab),
           found.text(vocab) if found else "нет ответа")
    lone = trunk.respond(episodes, "собаки лают", vocab, matcher)
    expect("483: признание без связанного", lone is not None and lone.text(vocab) == "Услышал и запомнил: «собаки лают».")
    quoted = trunk.respond(episodes, "он сказал «собаки лают»", vocab, matcher)
    expect("483: цитата в кавычках — не признание", quoted is None, quoted.text(vocab) if quoted else "")


def check_live() -> None:
    """Живой путь: признание раньше мнения; вопрос без «?» — пробел; нейро молчит; пол роутера."""
    state = AppState(ram=True)
    reply, reason, confidence, kind = skillreg.answer("киты дышат лёгкими", state)
    expect("483: факт признан, а не назван мнением",
           kind == "ствол" and reply.startswith("Услышал и запомнил: «киты дышат лёгкими»")
           and "мнение" not in reply, "{} | {}".format(kind, reply))
    expect("483: признание — честный неответ знанием", answerkind.heard_only(reason))
    expect("483: кандидат связей живёт после признания",
           "киты дышат лёгкими" in state.relations.candidates(), str(state.relations.candidates()))
    repl_turn("акулы дышат жабрами", state)
    answer = skillreg.answer("кто дышит жабрами?", state)
    expect("483: вопрос памяти отвечает после признания", answer is not None and answer[0].startswith("акулы"),
           str(answer))
    answer = skillreg.answer("сколько стоит кофе!", state)
    expect("483: вопрос без «?» без ответа — запасной (пробел живёт)",
           answer is None, str(answer))
    strange = repl_turn("что такое солнце?", state)
    expect("483: нейро-окрошка не отвечает на вопрос", "нейро-модель" not in str(strange), str(strange)[:120])
    lead = skillreg.answer("я люблю кофе", state)
    expect("483: мнение глаголом — дорога мнений", lead is not None and lead[3] == "мнение", str(lead))
    ordered = router.order(state)
    segment = [seg for seg in router.segments(state) if "ствол" in seg][0]
    expect("483: ствол — пол своего сегмента (после инструментов)",
           segment.index("ствол") > segment.index("выслушивание")
           and segment.index("ствол") < segment.index("мнение"), str(segment))
    expect("483: пол не поднимается методстатом",
           max(ordered.index(name) for name in segment if name != "ствол") < ordered.index("ствол")
           or ordered.index("ствол") > segment.index("ствол") - 1, str(ordered))


def check_story() -> None:
    """Рассказ героя: события, признанные стволом, кормят рассказ (кандидаты связей живы)."""
    state = AppState(ram=True)
    for line in ("найра это лисёнок", "найра улеглась", "найра замёрзла", "найра проснулась",
                 "найра вышла из норы", "найра встретила жорфа", "жорф это птица", "жорф мудрый",
                 "жорф жил на дубе", "найра вернулась домой"):
        repl_turn(line, state)
    reply = repl_turn("расскажи, что ты знаешь про жорфа", state)
    flat = " ".join(str(reply).split())
    expect("483: рассказ о втором герое — 3 факта",
           all(word in flat for word in ("птица", "мудрый", "жил на дубе")), flat[:160])


def check_speed() -> None:
    """Скорость: признание и тема среди 2000 эпизодов — быстрее 100 мс."""
    stream = _wired(Stream(TINY))
    for index in range(2000):
        stream.turn("предложение номер {} о китах".format(index), "хорошо")
    started = time.perf_counter()
    for said in ("киты живут в море", "расскажи про китов", "где живут киты?"):
        trunk.respond(stream.episodes, said, stream.vocab, stream.matcher)
        trunk.question(stream.episodes, said, stream.vocab, stream.matcher)
    spent = time.perf_counter() - started
    expect("483: ствол среди 2000 эпизодов < 100 мс", spent < 0.1, "{:.3f} с".format(spent))


def run_all() -> None:
    check_fillers()
    check_episodes()
    check_links()
    check_inherit()
    check_topic_ack()
    check_live()
    check_story()
    check_speed()
