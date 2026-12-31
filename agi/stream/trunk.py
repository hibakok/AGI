# -*- coding: utf-8 -*-
"""Ствол памяти: признание услышанного, тема, наследование по классу.

Память эпизодов (episodes.py) — быстрая память Потока: одно услышанное
предложение уже знание. До этапа 483 она была ветвью водопада рукописных
слушателей: утверждение «киты дышат лёгкими» раньше памяти забирал
слушатель мнений («услышал ваше мнение»), просьба «расскажи про китов»
падала в «я на ранней стадии развития», а вопрос «ворона откладывает
яйца?» не получал вывода из «ворона это птица» + «птицы откладывают
яйца». Ствол ставит память ПЕРВОЙ дорогой для утверждений и тем;
рукописные ветви остаются инструментами (вычисление, код, игры, точные
формы уроков). Вопросы по-прежнему ведёт recall.py (заполнение,
подтверждение, поправка), а ствол добавляет к ним тему и наследование.

Режимы (без списков слов языка — только счёт и согласка):
- ПРИЗНАНИЕ (ack): предложение без вопроса, не в кавычках ->
  «Услышал и запомнил: «…»»; если об этом уже слышано — одно связанное
  предложение. Утверждение больше не называется мнением и не просит
  «научите меня» тому, что только что сказали.
- ТЕМА (topic): единственное знакомое слово фразы стоит последним
  («расскажи про китов», «что ты знаешь про китов?») -> все предложения
  человека об этом слове, целиком.
- НАСЛЕДОВАНИЕ ПО КЛАССУ (inherit): вопрос с одним знакомым незакрытым
  словом («ворона откладывает яйца?»), слышана связь «ворона это птица»,
  и другое предложение согласуется с вопросом, если «ворона» заменить
  словом с основой «птиц» («птицы откладывают яйца») -> «вероятно».
  Слово-связка («это», «—») ВЫУЧИВАЕТСЯ: середина не менее двух
  разных трёхсловных предложений человека.

Вход — память, слова предложения, словарь и Matcher; выход — Answer
(recall.py) или None (молчание). Импорты только вниз.
Кирпичики: links (память -> слова-связки), inherit (вопрос -> Answer),
topic (фраза -> Answer), ack (предложение -> текст признания),
respond (текст -> Answer: тема или признание), question (текст ->
Answer: наследование, тема или ответ recall).
"""
from __future__ import annotations

from typing import List, Optional, Set

from .align import pair
from .episodes import USER, Episodes
from .recall import Answer
from .stems import RESERVED_WORDS, Matcher

ACK, TOPIC, INHERIT = "признание", "тема", "наследование"
MAX_QUOTES = 5          # сколько предложений назвать по теме
LINK_MEETINGS = 2       # разных трёхсловных предложений с той же серединой — слово-связка
CANDIDATES = 24         # сколько эпизодов согласовывать с вопросом
NEIGHBOURS = 64         # сколько соседей слова просматривать
MIN_COVER = 0.5         # доля слов вопроса, закрываемых предложением класса


def _text(words, vocab) -> str:
    """Слова предложения текстом — дословно для любого слова (этап 514).

    Прежде слово сверх потолка словаря (номер-корзина) превращалось в пустоту:
    «собаки лают» -> «собаки » (живая проба probe483). Теперь — точное обращение
    словаря (Vocab.decode); пустой результат — прежний путь по номерам слов.
    """
    out = vocab.decode(list(words))
    return " ".join(out) if out else " ".join(vocab.word_of(one) or "" for one in words)


def links(episodes: Episodes, vocab, innate=None) -> Set[int]:
    """Слова-связки: врождённые от ядра (innate: «это», «—» — слова определения) и выученные из опыта.

    Выученная связка — середина не менее LINK_MEETINGS разных трёхсловных
    предложений человека: «коты едят рыбу» + «коты пьют молоко» -> «едят»;
    одиночная встреча случайность. Врождённые связки дают наследование с
    первого примера («ворона это птица» + «птицы откладывают яйца»).
    """
    known: Set[int] = set()
    for word in innate or ():
        one = vocab.id_of(word)
        if one is not None:
            known.add(one)
    meetings: dict = {}
    for item in episodes.items():
        if item.source != USER or len(item.ids) != 3:
            continue
        meetings.setdefault(item.ids[1], set()).add(item.ids)
    return known | {link for link, seen in meetings.items() if len(seen) >= LINK_MEETINGS}


def inherit(episodes: Episodes, words: List[int], vocab, matcher: Matcher,
            known_links: Optional[Set[int]] = None, innate=None) -> Optional[Answer]:
    """Наследование по классу: вопрос -> Answer или None (нет связки, нет класса, нет свойства).

    Вопрос отличается от услышанного предложения ОДНИМ знакомым словом w
    («ворона» против «птицы»), и слышано «w <связка> C», где C — основа
    слова из того же места предложения-примера. Ответ — честная гипотеза.
    """
    if known_links is None:
        known_links = links(episodes, vocab, innate)
    if not known_links:
        return None
    for slot in episodes.candidates(words, vocab, CANDIDATES):
        episode = episodes.at(slot)
        if episode.source != USER:
            continue
        found = pair(words, episode.ids, matcher)
        gaps = found.gaps()
        if len(gaps) != 1 or found.cover() < MIN_COVER:
            continue
        at = gaps[0]
        one = words[at]
        if episodes.ask_like(one) or episodes.heard_in_statements(one, vocab) == 0:
            continue                  # слово вопроса или незнакомое — наследовать не на чем
        start, end = found.region(at)
        if end - start != 1:
            continue                  # место слова в примере — не одно слово: класс не назвать
        cls = episode.ids[start]
        for member_slot in episodes.candidates([one], vocab, NEIGHBOURS):
            member = episodes.at(member_slot)
            if member.source != USER or len(member.ids) != 3 or member.ids[0] != one:
                continue
            if member.ids[1] not in known_links or not matcher(member.ids[2], cls):
                continue
            guess = list(words)
            fresh = Answer(INHERIT, [], _text(member.ids, vocab), 1.0, True, 1, 1)
            fresh.prebuilt = ("вероятно: {}. основание: «{}» и «{}» (вывод через класс, не факт).").format(
                _text(guess, vocab), _text(member.ids, vocab), _text(episode.ids, vocab))
            fresh._reason = "вывод через класс по памяти эпизодов: «{}» и «{}»; ещё не подтверждено".format(
                _text(member.ids, vocab), _text(episode.ids, vocab))
            return fresh
    return None


def topic(episodes: Episodes, words: List[int], vocab, matcher: Matcher,
          known_links: Optional[Set[int]] = None, innate=None) -> Optional[Answer]:
    """Тема: единственное знакомое слово фразы — последнее -> все предложения человека о нём.

    «расскажи про китов» / «что ты знаешь про китов?» -> «киты дышат
    лёгкими», «киты живут в океане». Знакомое слово НЕ последним
    («где живут киты?») — вопрос о другом, тема молчит (дело заполнения).
    """
    if len(words) < 2:
        return None
    last = words[-1]
    word = vocab.word_of(last)
    if word is None or word in RESERVED_WORDS:
        return None
    if known_links is None:
        known_links = links(episodes, vocab, innate)
    if last in known_links:
        return None                    # «кто это?» — связка не тема
    for one in words[:-1]:
        if not episodes.ask_like(one) and episodes.heard_in_statements(one, vocab) > 0:
            return None
    quotes, seen = [], set()
    for slot in episodes.candidates([last], vocab, NEIGHBOURS):
        episode = episodes.at(slot)
        if episode.source != USER or episode.ids in seen:
            continue
        if not any(matcher(one, last) for one in episode.ids):
            continue
        seen.add(episode.ids)
        quotes.append(_text(episode.ids, vocab))
        if len(quotes) >= MAX_QUOTES:
            break
    if not quotes:
        return None
    fresh = Answer(TOPIC, [], quotes[0], 1.0, True, len(quotes), 1)
    fresh.quotes = quotes
    fresh.prebuilt = "Про «{}» я слышал: {}.".format(word, "; ".join("«{}»".format(one) for one in quotes))
    fresh._reason = "по памяти эпизодов: {} предложений о слове «{}»".format(len(quotes), word)
    return fresh


def ack(episodes: Episodes, words: List[int], vocab, matcher: Matcher) -> str:
    """Текст признания: «Услышал и запомнил: «…»» и одно связанное предложение, если память его знает."""
    said = _text(words, vocab)
    related = None
    for slot in episodes.candidates(words, vocab, CANDIDATES):
        episode = episodes.at(slot)
        if episode.source != USER or episode.ids == tuple(words):
            continue
        if any(len(vocab.word_of(one) or "") > 2 and matcher(one, two)
               for one in words for two in episode.ids):
            related = _text(episode.ids, vocab)
            break
    if related is None:
        return "Услышал и запомнил: «{}».".format(said)
    return "Услышал и запомнил: «{}». Ещё я слышал: «{}».".format(said, related)


def respond(episodes: Episodes, text: str, vocab, matcher: Matcher,
            allow_ack: bool = True, question_word=None, innate=None) -> Optional[Answer]:
    """Текст без вопроса -> Answer ствола (тема или признание) или None.

    allow_ack=False — фраза похожа на просьбу к инструменту (повелительный
    глагол): признать её услышанной нельзя, тема всё же отвечает, если
    память знает это слово.
    """
    known_links = links(episodes, vocab, innate)
    for words, asked, quoted in Episodes.sentences(text, vocab, question_word):
        if asked or quoted:
            continue
        found = topic(episodes, words, vocab, matcher, known_links)
        if found is not None:
            return found
        if allow_ack:
            fresh = Answer(ACK, [], _text(words, vocab), 1.0, True, 1, 1)
            fresh.prebuilt = ack(episodes, words, vocab, matcher)
            fresh._reason = "по памяти эпизодов: утверждение услышано и запомнено целиком"
            return fresh
    return None


def question(episodes: Episodes, text: str, vocab, matcher: Matcher, question_word=None,
             innate=None):
    """Текст с вопросом -> Answer: наследование по классу, затем ответ recall (заполнение, подтверждение…), затем тема."""
    from . import recall   # импорт вниз: recall не знает про ствол

    known_links = links(episodes, vocab, innate)
    for words, asked, _ in Episodes.sentences(text, vocab, question_word):
        if not asked:
            continue
        found = inherit(episodes, words, vocab, matcher, known_links)
        if found is None:
            found = recall.answer(episodes, words, True, vocab, matcher)
        if found is None:
            found = topic(episodes, words, vocab, matcher, known_links)
        if found is not None:
            return found
    return None
