# -*- coding: utf-8 -*-
"""Проверки этапа 482 — двойная память: быстрая память эпизодов и заполнение.

Кирпичики без запуска программы (секунды): сходство слов по основе;
разбор текста на предложения с признаком вопроса; согласка вопроса с
эпизодом при разном порядке слов; заполнение («кто дышит лёгкими?» ->
«киты») с морфологией («дышит»/«дышат»); слова вопроса выучиваются
счётом; подтверждение и поправка; утверждение без вопроса не заполняется
чужим словом; запись и чтение возвращают память; потолок памяти
забывает старое. Живой путь: оборот диалога заполняет память, ветвь
«память» отвечает до догадок, вид ответа — «память».

Запуск: selfcheck --stages 482.
"""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

from checklib import ROOT, expect, repl_learn, repl_turn  # noqa: F401 — ROOT: путь репозитория

from agi.core import answerkind, router, skillreg
from agi.core.state import AppState
from agi.stream import DEFAULT, TINY, Stream, recall
from agi.stream import episodes as episodes_module
from agi.stream.align import pair
from agi.stream.episodes import AGENT, USER, Episodes
from agi.stream.stems import Matcher, alike


def _taught():
    """Поток с маленьким опытом: пять утверждений и один вопрос."""
    stream = Stream(TINY)
    for said in ("киты дышат лёгкими", "люди дышат лёгкими", "зула видит ток",
                 "кот ест рыбу", "собаки дышат лёгкими"):
        stream.turn(said, "хорошо")
    stream.turn("кто дышит лёгкими?", "киты")
    return stream


def check_stems() -> None:
    """Сходство по основе: формы слова сходны, разные слова — нет."""
    expect("482: дышит/дышат — одна основа", alike("дышит", "дышат"))
    expect("482: кит/киты — одна основа", alike("кит", "киты"))
    expect("482: москва/москве — одна основа", alike("москва", "москве"))
    expect("482: кот/который — разные слова", not alike("кот", "который"))
    expect("482: человек/люди — разные слова", not alike("человек", "люди"))
    expect("482: равные слова сходны", alike("ток", "ток"))


def check_sentences() -> None:
    """Разбор на предложения: границы — точка, !, ?; вопрос помечен; мягкие знаки убраны."""
    stream = Stream(TINY)
    vocab = stream.vocab
    text = "киты дышат лёгкими. что видит зула? зула, видит ток!"
    parts = Episodes.sentences(text, vocab)
    words = [" ".join(vocab.word_of(one) for one in items) for items, _, _ in parts]
    expect("482: три предложения", words == ["киты дышат лёгкими", "что видит зула", "зула видит ток"], str(words))
    expect("482: вопрос помечен знаком ?", [asked for _, asked, _ in parts] == [False, True, False])
    expect("482: одно слово — не предложение", Episodes.sentences("да. ок?", vocab) == [])


def check_pair() -> None:
    """Согласка без порядка слов: вопрос «что видит зула?» закрывается словом «ток»."""
    stream = _taught()
    vocab, matcher = stream.vocab, stream.matcher
    asked = vocab.encode("что видит зула")
    heard = vocab.encode("зула видит ток")
    found = pair(asked, heard, matcher)
    expect("482: покрыто 2 слова из 3", abs(found.cover() - 2 / 3) < 1e-9, str(found.cover()))
    expect("482: незакрыто только «что»", found.gaps() == [0], str(found.gaps()))
    expect("482: заполнитель — «ток»", [vocab.word_of(one) for one in found.fillers()] == ["ток"])
    plain = pair(vocab.encode("кто дышит лёгкими"), vocab.encode("киты дышат лёгкими"), matcher)
    expect("482: основа связывает «дышит» и «дышат»", len(plain.pairs) == 2 and not plain.all_exact())
    expect("482: заполнитель — «киты»", [vocab.word_of(one) for one in plain.fillers()] == ["киты"])


def check_recall() -> None:
    """Заполнение, подтверждение и поправка по памяти эпизодов."""
    stream = Stream(TINY)
    stream.turn("киты дышат лёгкими", "ок")
    stream.turn("кто дышит лёгкими?", "киты")
    stream.turn("собаки дышат лёгкими", "ок")
    vocab, matcher = stream.vocab, stream.matcher
    found = recall.ask(stream.episodes, "кто дышит лёгкими?", vocab, matcher)
    expect("482: «кто дышит лёгкими?» — заполнение", found is not None and found.mode == recall.CLOZE)
    expect("482: ответ — «киты, собаки»", found is not None and found.text(vocab) == "киты, собаки.",
           found.text(vocab) if found else "нет ответа")
    expect("482: причина называет цитату", found is not None and "«киты дышат лёгкими»" in found.reason())
    agreed = recall.ask(stream.episodes, "киты дышат лёгкими?", vocab, matcher)
    expect("482: повтор вопроса — подтверждение", agreed is not None and agreed.mode == recall.CONFIRM
           and agreed.text(vocab).startswith("да"))
    stream.turn("акулы дышат жабрами", "ок")
    stream.turn("киты дышат жабрами?", "жабрами")
    stream.turn("киты дышат жабрами?", "жабрами")
    corrected = recall.ask(stream.episodes, "киты дышат жабрами?", vocab, matcher)
    expect("482: «киты дышат жабрами?» — поправка", corrected is not None and corrected.mode == recall.CORRECT
           and "киты дышат лёгкими" in corrected.text(vocab),
           corrected.text(vocab) if corrected else "нет ответа")
    expect("482: «где живёт кот?» — молчание (нет согласия)",
           recall.ask(stream.episodes, "где живёт кот?", vocab, matcher) is None)
    expect("482: утверждение без вопроса не заполняется",
           recall.ask(stream.episodes, "мыши дышат лёгкими", vocab, matcher) is None)


def check_ask_words() -> None:
    """Слова вопроса выучиваются счётом речи человека, без списков."""
    stream = _taught()
    vocab, episodes = stream.vocab, stream.episodes
    stream.turn("кто ест рыбу?", "кот")
    expect("482: «кто» — слово вопроса после двух вопросов", episodes.ask_like(vocab.id_of("кто")))
    expect("482: «киты» — не слово вопроса", not episodes.ask_like(vocab.id_of("киты")))
    expect("482: «кто дышит?» — вопрос из слова вопроса закрывается",
           recall.ask(episodes, "кто дышит?", vocab, stream.matcher) is not None)
    expect("482: реплики программы не делают слово словом вопроса",
           not episodes.ask_like(vocab.id_of("хорошо")))


def check_store() -> None:
    """Запись и чтение возвращают память; чужой формат — пустая память."""
    folder = Path(tempfile.mkdtemp())
    stream = Stream(TINY, folder)
    stream.turn("киты дышат лёгкими", "ок")
    stream.turn("зула видит ток", "ок")
    stream.save()
    loaded = Stream(TINY, folder)
    expect("482: память прочитана с диска", len(loaded.episodes) == 2, str(len(loaded.episodes)))
    expect("482: ответ по прочитанной памяти",
           recall.ask(loaded.episodes, "что видит зула?", loaded.vocab, loaded.matcher) is not None)
    empty = Episodes.from_json({"чужое": 1}, loaded.vocab)
    expect("482: чужой формат — пустая память", len(empty) == 0)


def check_limit() -> None:
    """Потолок памяти: сверх лимита забывается старая десятая часть, индекс верен."""
    vocab = Stream(TINY).vocab
    memory = Episodes()
    saved = episodes_module.MAX_EPISODES
    episodes_module.MAX_EPISODES = 50
    try:
        for at in range(60):
            memory.remember([vocab.id_of("слово"), vocab.id_of("номер%s" % at)], USER, vocab)
        expect("482: потолок памяти держится", len(memory) == 50, str(len(memory)))
        expect("482: забыто 10 старых (дважды по пятой части)", memory.forgot == 10, str(memory.forgot))
        late = [vocab.id_of("номер59"), vocab.id_of("номер10")]
        kept = {memory.at(slot).ids[1] for slot in memory.candidates(late, vocab, 100)}
        expect("482: новое помнится, старое забыто",
               vocab.id_of("номер59") in kept and vocab.id_of("номер10") in kept
               and vocab.id_of("номер9") not in kept, str(sorted(kept)[:5]))
    finally:
        episodes_module.MAX_EPISODES = saved


def check_speed() -> None:
    """Заполнение на 2000 эпизодов — быстрее 50 мс."""
    stream = Stream(DEFAULT)
    vocab = stream.vocab
    for at in range(2000):
        stream.episodes.remember([vocab.id_of("предмет"), vocab.id_of("номер%s" % at),
                                  vocab.id_of("делает"), vocab.id_of("дело%s" % at)], USER, vocab)
    stream.turn("зула видит ток", "ок")
    began = time.monotonic()
    found = recall.ask(stream.episodes, "что видит зула?", vocab, stream.matcher)
    spent = time.monotonic() - began
    expect("482: заполнение среди 2000 эпизодов — верно", found is not None and found.text(vocab) == "ток.")
    expect("482: заполнение среди 2000 эпизодов — быстро (< 50 мс)", spent < 0.05, "%.1f мс" % (spent * 1000))


def check_live() -> None:
    """Живой путь: оборот заполняет память, ветвь «память» отвечает до догадок."""
    state = AppState(ram=True)
    for said in ("киты дышат лёгкими", "люди дышат лёгкими"):
        repl_turn(said, state)
    expect("482: обороты заполнили память эпизодов", len(state.stream.episodes) >= 2,
           str(len(state.stream.episodes)))
    reply, reason, confidence = repl_learn("кто дышит лёгкими?", state)
    kind = answerkind.kind(reason)
    expect("482: живой ответ — заполнение по памяти (в порядке услышанного)", reply.startswith("киты, люди."), reply)
    expect("482: причина — по памяти эпизодов", reason.startswith("по памяти эпизодов"), reason)
    expect("482: вид ответа — память", kind == "память", kind)
    names = skillreg.names_innate()
    at = names.index("память")
    expect("482: ветвь «память» после точных фактов и до догадок",
           names.index("обратный факт") < at < names.index("рефлексы"), str(names[at - 1:at + 2]))
    expect("482: ярус ветви — 1 (знание из разговора)", router.tier_of("память") == 1)


def check_frames() -> None:
    """Рамки-классы из эпизодов и вывод через общий пример."""
    stream = Stream(TINY)
    for said in ("киты это звери", "собаки это звери", "киты дышат лёгкими", "дельфины дышат лёгкими"):
        stream.turn(said, "ок")
    vocab, matcher = stream.vocab, stream.matcher
    frames = stream.episodes.frames
    words = sorted(frame.words(vocab) for frame in frames.all())
    expect("482: две рамки-класса из четырёх утверждений", words == ["_ дышат лёгкими", "_ это звери"], str(words))
    beasts = [frame for frame in frames.all() if frame.words(vocab) == "_ это звери"][0]
    expect("482: рамка «_ это звери» держит китов и собак",
           set(beasts.fillers[0]) == {vocab.id_of("киты"), vocab.id_of("собаки")})
    guess = recall.ask(stream.episodes, "дельфины это звери?", vocab, matcher)
    expect("482: вывод через общий пример — «вероятно: дельфины это звери»",
           guess is not None and guess.mode == recall.INFER and guess.text(vocab).startswith("вероятно: дельфины это звери."),
           guess.text(vocab) if guess else "нет ответа")
    expect("482: вывод называет пример и честно помечен",
           guess is not None and "киты дышат лёгкими" in guess.text(vocab) and "вывод, не факт" in guess.text(vocab))
    stream.turn("кто это звери?", "киты")
    stream.turn("кто дышит лёгкими?", "киты")
    stranger = recall.answer(stream.episodes, vocab.encode("акулы это звери"), True, vocab, matcher)
    expect("482: без общего члена вывода нет — честное «не слышал» об акулах",
           stranger is not None and stranger.mode == recall.UNKNOWN
           and stranger.text(vocab).startswith("про «акулы» я ещё не слышал"),
           stranger.text(vocab) if stranger else "нет ответа")
    folder = Path(tempfile.mkdtemp())
    stream.save()
    loaded = Stream(TINY, stream.folder) if stream.folder else None
    stream.folder = folder
    stream.save()
    again = Stream(TINY, folder)
    expect("482: рамки прочитаны с диска", len(again.episodes.frames) == 2, str(len(again.episodes.frames)))
    expect("482: вывод по прочитанным рамкам",
           recall.ask(again.episodes, "дельфины это звери?", again.vocab, again.matcher) is not None)


def run_all() -> None:
    check_stems()
    check_sentences()
    check_pair()
    check_recall()
    check_ask_words()
    check_store()
    check_limit()
    check_speed()
    check_live()
    check_frames()
