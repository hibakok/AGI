# -*- coding: utf-8 -*-
"""Заполнение: ответ на вопрос по памяти эпизодов.

Вопрос согласовывается с эпизодами-кандидатами (align.py). Незакрытые
слова вопроса — СПРОС. Три исхода:
- «заполнить» — незакрытые слова — слова вопроса («кто», «что»… выучиваются
  счётом, без списков), а отрезки эпизода напротив них дают ОТВЕТ:
  «кто дышит лёгкими?» + «киты дышат лёгкими» -> «киты»;
- «поправить» — в вопросе одни содержания (слов вопроса нет), а услышано
  другое: «киты дышат жабрами?» -> «я слышал другое: киты дышат лёгкими»;
- «подтвердить» — вопрос со знаком ? целиком уже слышан: «киты дышат лёгкими?» -> «да»;
- «незнакомо» — незакрытым осталось слово, которого память не слышала, а слова
  вопросов уже выучены: «акулы это звери?» — «про «акулы» я ещё не слышал. знаю: ...»;
- «вывод» — вопрос отличается от услышанным одним словом, и это слово — член
  рамки, делящей член с услышанным: «киты это звери», «киты дышат лёгкими»,
  «дельфины дышат лёгкими» -> «дельфины это звери?» — «вероятно» (вывод, не факт).
Эпизоды, согласные с лучшим, добавляют свои ответы («киты, собаки»).

Вход — текст вопроса, память, словарь, Matcher; выход — Answer или None.
Честность: доля согласованных слов вопроса ниже MIN_COVER — молчу.

Кирпичики: ask_words (слова вопроса -> позиции слов-вопросов), _infer
(вопрос -> гипотеза через общий пример), answer
(слова вопроса -> Answer), ask (текст -> Answer),
Answer.text, Answer.reason, Answer.confidence.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from .align import pair
from .episodes import USER, Episodes
from .stems import Matcher, stem

MIN_COVER = 0.6      # доля слов вопроса, нашедших своё слово в эпизоде
ASK_COVER = 0.5      # вопрос из одних слов-вопросов — хватает половины
CANDIDATES = 24      # сколько эпизодов согласовывать с вопросом
NEAR = 0.75          # разница оценки, с которой эпизоды считаются согласными
MAX_FILLERS = 6      # сколько заполнителей назвать
CLOZE, CONFIRM, CORRECT, INFER, UNKNOWN = "заполнить", "подтвердить", "поправить", "вывод", "незнакомо"


class Answer:
    """Ответ по памяти: род, заполнители, цитата эпизода, честность."""

    __slots__ = ("mode", "fillers", "quotes", "cover", "exact", "voices", "repeat", "prebuilt", "_reason", "runs")

    def __init__(self, mode: str, fillers: List[int], quote: str, cover: float,
                 exact: bool, voices: int, repeat: int) -> None:
        self.mode = mode
        self.fillers = fillers
        self.quotes = [quote]
        self.cover = cover
        self.exact = exact
        self.voices = voices
        self.repeat = repeat
        self.prebuilt = ""        # готовый текст (вывод через общий пример)
        self._reason = ""
        self.runs = []            # цельные отрезки ответа (этап 483): [[в, океане]]

    def confidence(self) -> str:
        """Уверенность по покрытию вопроса и точности совпадений."""
        if self.cover >= 0.999:
            return "уверен" if self.exact else "скорее уверен"
        return "не уверен"

    def text(self, vocab) -> str:
        """Текст ответа."""
        if self.mode == CONFIRM:
            return "да — вы говорили это {} раз.".format(self.repeat) if self.repeat > 1 \
                else "да — я это слышал."
        if self.mode == CORRECT:
            return "я слышал другое: {}".format("; ".join("«{}»".format(one) for one in self.quotes[:3])) + "."
        if self.prebuilt:
            return self.prebuilt
        if self.mode == UNKNOWN:
            return "про «{}» я ещё не слышал. знаю: {}".format(
                " ".join(vocab.word_of(one) or "" for one in self.fillers),
                "; ".join("«{}»".format(one) for one in self.quotes[:3])) + "."
        if self.runs:
            phrases, seen = [], set()
            for run in self.runs:
                words = [vocab.word_of(one) or "" for one in run]
                key = " ".join(stem(one) for one in words)
                if key and key not in seen:
                    seen.add(key)
                    phrases.append(" ".join(words))
            if not phrases:
                return ""
            more = len(phrases) - MAX_FILLERS
            if more > 0:
                phrases = phrases[:MAX_FILLERS] + ["и ещё {}".format(more)]
            return ", ".join(phrases) + "."
        out, seen = [], set()
        for one in self.fillers:
            word = vocab.word_of(one)
            key = stem(word) if word else ""
            if word and key not in seen:
                seen.add(key)
                out.append(word)
        if not out:
            return ""
        more = len(out) - MAX_FILLERS
        if more > 0:
            out = out[:MAX_FILLERS] + ["и ещё {}".format(more)]
        return ", ".join(out) + "."

    def reason(self) -> str:
        """Откуда ответ: цитата эпизода и доля согласованных слов вопроса."""
        if self._reason:
            return self._reason
        if self.mode == UNKNOWN:
            return "по памяти эпизодов: слова вопроса мне незнакомы, названо услышанное о остальном"
        return "по памяти эпизодов: вопрос согласован с услышанным «{}» ({:.0%} слов{})".format(
            self.quotes[0], self.cover,
            ", согласных эпизодов: {}".format(self.voices) if self.voices > 1 else "")


def ask_words(episodes: Episodes, words: List[int], vocab=None) -> set:
    """Позиции слов вопроса: выученные слова вопросов («кто», «что») или ещё не слышанные в утверждениях.

    vocab (этап 483) — слышанное считается и по основе слова («киты»
    слышано -> «котов» не слово вопроса).
    """
    learned = {at for at, one in enumerate(words) if episodes.ask_like(one)}
    if learned:
        # Этап 519 (рана живой пробы): в вопросе ЕСТЬ выученное слово вопроса
        # («какая столица РОССИИ?») — незнакомые слова в нём не спрос, а новый
        # предмет: прежде «россии» считалось вопросом и заполнялось чужим
        # «франции» из «столица франции — париж». Спросом незнакомое слово
        # бывает, лишь когда выученного слова вопроса в предложении нет.
        return learned
    return {at for at, one in enumerate(words)
            if episodes.heard_in_statements(one, vocab) == 0}


def _infer(episodes: Episodes, words: List[int], vocab, matcher: Matcher) -> Optional[Answer]:
    """Вывод через общий пример (рамки frames.py) или None.

    Вопрос отличается от услышанного предложения ОДНИМ содержательным словом
    («дельфины это звери?» против «киты это звери»), и это слово — член рамки,
    делящей член с услышанным («киты дышат лёгкими» / «дельфины дышат лёгкими»).
    """
    for slot in episodes.candidates(words, vocab, CANDIDATES):
        heard = episodes.at(slot).ids
        if len(heard) != len(words):
            continue
        found = pair(words, heard, matcher)
        matched = {i for i, j, _ in found.pairs if i == j}
        gaps = [at for at in range(len(words)) if at not in matched]
        if len(gaps) != 1:
            continue
        at = gaps[0]
        one = words[at]
        if episodes.heard_in_statements(one) == 0 or episodes.ask_like(one):
            continue                # незнакомое или слово вопроса — выводить не на чем
        source = episodes.frames.bridge(one, {heard[at]})
        if source is None:
            continue
        frame, shared, extra = source
        witness = min(shared)
        guess = [vocab.word_of(h) or "" for h in heard]
        guess[at] = vocab.word_of(one) or ""
        fresh = Answer(INFER, [], " ".join(vocab.word_of(h) or "" for h in heard), 1.0, True, 1, 1)
        fresh.prebuilt = ("вероятно: {}. основание: «{}» и «{}», а «{}» — общий пример: {} "
                          "({}; вывод, не факт).").format(
            " ".join(guess), fresh.quotes[0], episodes.frames.phrase(frame, witness, vocab),
            episodes.frames.phrase(frame, one, vocab), vocab.word_of(witness),
            "поддержка {}".format(len(shared)))
        fresh._reason = "вывод через общий пример по памяти эпизодов: поддержка {}, ещё не подтверждено {}".format(
            len(shared), extra)
        return fresh
    return None


def answer(episodes: Episodes, words: List[int], asked: bool,
           vocab, matcher: Matcher) -> Optional[Answer]:
    """Слова одного предложения -> Answer или None (нет согласия).

    В вопросе есть слова вопроса — ищем эпизоды, у которых незакрытыми остались
    именно они (заполнение). Одно содержание — проверка услышанного: эпизод
    либо подтверждает вопрос целиком, либо поправляет его цитатой.
    """
    asking = ask_words(episodes, words, vocab)
    best: Optional[Answer] = None
    best_score = 0.0
    votes: List[Tuple[int, int]] = []      # (когда услышан эпизод, слово-ответ)
    run_votes: List[Tuple[int, Tuple[int, ...]]] = []   # (когда услышан, отрезок-ответ) — этап 483
    for slot in episodes.candidates(words, vocab, CANDIDATES):
        episode = episodes.at(slot)
        found = pair(words, episode.ids, matcher)
        if not found.pairs:
            continue
        cover = found.cover()
        gaps = found.gaps()
        if gaps and not set(gaps) <= asking:
            if asking:
                continue     # незакрытым осталось содержание — эпизод отвечает на другой вопрос
            if not asked:
                continue     # утверждение без '?' проверять нечего
        elif not asked and not all(episodes.ask_like(words[at]) for at in gaps):
            continue         # утверждение заполняется только выученными словами вопроса
        # Этап 483: половинного покрытия хватает только вопросу с выученным
        # словом вопроса; иначе «сколько ног у кита?» склеивалось с «у китов
        # есть плавники» по основе «кит» и слову «у» и отвечало чужим «есть
        # плавники». Память молчит — честное «не знаю».
        if cover < MIN_COVER and not (gaps and cover >= ASK_COVER
                                      and any(episodes.ask_like(words[at]) for at in gaps)):
            continue
        if not gaps and not asked:
            continue         # повтор утверждения без вопроса — не вопрос; зона живёт
        extra = found.fillers()
        mode = CONFIRM if not gaps else (CLOZE if asking else CORRECT)
        if mode == CLOZE and asked and not any(episodes.ask_like(words[at]) for at in gaps) \
                and episodes.knows_ask_words():
            mode = UNKNOWN  # незнакомое содержание, а не слово вопроса: честно назвать незнание
        if mode != CONFIRM and not extra:
            continue
        topic = sum(1.0 / (1 + i) for i, _, _ in found.pairs)   # слова в начале вопроса — тема
        score = (cover * 2 + found.heard_cover() + topic
                 + (0.5 if found.all_exact() else 0.0)
                 + (0.3 if episode.source == USER else -0.3) + min(episode.count, 3) * 0.05)
        quote = " ".join(vocab.word_of(one) or "" for one in episode.ids)
        fresh = Answer(mode, [words[at] for at in gaps] if mode == UNKNOWN else extra, quote,
                       cover, found.all_exact(), 1, episode.count)
        fresh.runs = found.filler_runs()
        if episode.source == USER and mode == CLOZE:
            votes.extend((episode.serial, one) for one in extra)   # согласные голоса — речь человека
            run_votes.extend((episode.serial, tuple(run)) for run in fresh.runs)
        if best is None or score > best_score:
            best, best_score = fresh, score
        elif best_score - score <= NEAR:
            best.voices += 1
            if quote not in best.quotes:
                best.quotes.append(quote)
    if (best is None or best.mode in (CORRECT, UNKNOWN)) and asked:
        guess = _infer(episodes, words, vocab, matcher)   # общий пример — честная гипотеза, не поправка
        if guess is not None:
            return guess
    if best is None:
        return None
    if best.mode == CLOZE:
        order, seen = [], set()
        for _, one in sorted(votes):           # ответы — в порядке услышанного
            if one not in seen:
                seen.add(one)
                order.append(one)
        best.fillers = order
        phrases, seen = [], set()
        for _, run in sorted(run_votes):
            key = tuple(stem(vocab.word_of(one) or "") for one in run)
            if key not in seen:
                seen.add(key)
                phrases.append(list(run))
        if phrases:
            best.runs = phrases[:MAX_FILLERS]
    return best


def ask(episodes: Episodes, text: str, vocab, matcher: Matcher) -> Optional[Answer]:
    """Текст фразы -> Answer первого предложения, с которым память согласилась."""
    for words, asked, _ in Episodes.sentences(text, vocab):
        found = answer(episodes, words, asked, vocab, matcher)
        if found is not None:
            return found
    return None
