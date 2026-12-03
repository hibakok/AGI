# -*- coding: utf-8 -*-
"""Абзац как опыт: большой вставленный текст — материал, не команда (этап 67, R5 — шаг 2).

Ступень R5 «Обучение из потока» (docs/Лестница AGI.md), шаг 2: большой
вставленный текст (абзац из нескольких предложений) — не команда и не
вопрос, а скармливаемый опыт. Определения извлекаются из него САМИ,
без всякой команды и ключевого слова: «Токио — это столица Японии.
Токио — это огромный город.» -> два знания с источником «из вашего
текста». До этапа 67 знание из текста не извлекалось вовсе: одно
предложение выслушивалось как определение (этап 57, вид «из разговора»),
а несколько предложений падали в запасной ответ — материал пропадал.

Что отличает текст от реплики (границы честности, без ключевых слов):

- реплика из НЕСКОЛЬКИХ предложений (≥ MIN_SENTENCES) — текст:
  живая речь приходит одним предложением, вставленный абзац — многими;
- в тексте есть хотя бы одно определение (≥ MIN_STATEMENTS,
  «X это Y» — разбор этапа 57): вопрос, набранный с точками («что такое
  москва. что такое париж.»), текстом не становится — определений нет,
  и мышление отвечает на него как раньше.

Правила честности (те же, что у выслушивания этапа 57):

- источник назван: знание — вид «из текста» (factkind.TEXT), вопрос
  по нему отвечает «Из вашего текста: …», «почему» называет источник
  «из вашего текста», уверенность не выше «скорее уверен» (человек дал
  материал, но не сказал это Агни командой);
- известное не перезаписывается: факт команды и услышанное раньше
  главнее извлечённого (последнее слово за прямым источником); вывод,
  подтверждённый текстом, становится фактом (материал от человека —
  доказательство, как у разговора этапа 57);
- спор не молчит: спорное знание называется спором в момент записи
  (triples.dispute_note — тот же кирпичик, что у «запомни» и этапа 57)
  и спрашивает, что верно;
- непонятое называется честно: предложения без определения («Токио —
  удивительный город.») перечисляются, а не выбрасываются молча —
  человек видит, что его текст прочитан не целиком.

Модуль — ветвь мышления (как stated.py): знает factkind, stated, text,
triples и Memory; ни про консоль, ни про хранение. Пишется в мышлении
раньше составного вопроса (mind.think_with_source): «и» внутри текста —
часть опыта, а не разделитель частей.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from . import factkind, stated, text, triples
from .memory import Memory
from .state import AppState

# После скольких предложений реплика считается текстом, а не живой
# речью (этап 67): одно предложение — фраза диалога (его выслушивает
# этап 57), два и больше — вставленный материал.
MIN_SENTENCES = 2

# Сколько определений нужно в тексте, чтобы он стал опытом: ноль —
# это вопрос или болтовня (пусть мышление отвечает на них как раньше),
# одно и больше — материал, из которого извлекается знание.
MIN_STATEMENTS = 1

# Сколько непонятых предложений показывать в отчёте: остальное —
# честным числом «…и ещё N» (прецедент — REVERSE_SHOWN у фактов).
UNCLEAR_SHOWN = 3

# Сколько слов непонятого предложения показывать: длинное предложение
# не разрывает отчёт списком (прецедент — MAX_QUOTE у пересказа).
UNCLEAR_WORDS = 8

# Разделители предложений в сыром тексте: точка, восклицание, вопрос,
# точка с запятой, многоточие (одним знаком «…» — тоже один разрыв;
# пустые куски между знаками пропускаются).
_SENTENCE_END = re.compile(r"[.!?;…]+")


def sentences(raw: str) -> List[str]:
    """Сырой текст -> предложения без знаков конца (пустых нет).

    «Токио — это столица Японии. Токио — огромный город!» -> два
    предложения. Многоточие и «!?» схлопываются в один разрыв; пустые
    куски между знаками пропускаются. Текста нет — пустой список.
    """
    parts = _SENTENCE_END.split(raw or "")
    return [part.strip() for part in parts if part.strip()]


def _statements(raw: str) -> List[Tuple[str, str, str]]:
    """Предложения текста -> разобранные определения: (X, Y, предложение).

    Кирпичик разбора: каждому предложению — своя попытка определения
    (stated.statement, разбор этапа 57: «X это Y», обе стороны непустые,
    Y не вопросное слово). Не-определения сюда не попадают — они
    останутся непонятыми (_unclear). Порядок — порядок текста.
    """
    found: List[Tuple[str, str, str]] = []
    for sentence in sentences(raw):
        sides = stated.statement(sentence)
        if sides is not None:
            found.append((sides[0], sides[1], sentence))
    return found


def _unclear(raw: str) -> List[str]:
    """Предложения текста БЕЗ определений — непонятое (для отчёта).

    Честность отчёта: текст прочитан не целиком — и это видно, а не
    спрятано. Вопрос, набранный с точками, тоже попадает сюда, но
    текстом он не считается (is_material требует определения).
    """
    unclear: List[str] = []
    for sentence in sentences(raw):
        if stated.statement(sentence) is None:
            unclear.append(sentence)
    return unclear


def is_material(phrase: str) -> bool:
    """Правда ли, что реплика — текст-опыт: несколько предложений с определениями.

    Границы без ключевых слов: ≥ MIN_SENTENCES предложений (одно —
    живая речь этапа 57) И ≥ MIN_STATEMENTS определений среди них
    («что такое москва. что такое париж.» — вопросы, не материал).
    Разбор не знает памяти: текст узнаётся по форме, а не по тому,
    знакомы ли слова (знакомое и незнакомое извлекается одинаково).
    """
    sents = sentences(phrase)
    if len(sents) < MIN_SENTENCES:
        return False
    return len(_statements(phrase)) >= MIN_STATEMENTS


def _absorb(memory: Memory,
            statements: List[Tuple[str, str, str]]
            ) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]],
                       List[Tuple[str, str]]]:
    """Вписывает определения текста в память: (новые, подтверждённые, известные).

    Порядок честности — тот же, что у выслушивания этапа 57 (одно
    правило на оба источника потока):

    - тройки нет в памяти -> пишется видом «из текста» (новое);
    - тройка известна выводом -> текст подтверждает его: знание
      становится фактом (материал от человека — доказательство);
    - тройка известна фактом/разговором/текстом -> не перезаписывается
      (прямой источник главнее извлечённого).
    """
    learned: List[Tuple[str, str]] = []
    confirmed: List[Tuple[str, str]] = []
    known: List[Tuple[str, str]] = []
    for x, y, _sentence in statements:
        key = triples.triple_key(x, y)
        if memory.get_fact(key) is None:
            triples.set_triple(memory, x, y, factkind.TEXT)
            learned.append((x, y))
        elif memory.kind(key) == factkind.INFERENCE:
            memory.set_fact(key, y, factkind.FACT)
            confirmed.append((x, y))
        else:
            known.append((x, y))
    return learned, confirmed, known


def _plural(count: int, one: str, few: str, many: str) -> str:
    """Форма русского слова по числу: 1 предложение, 2 предложения, 5 предложений.

    Маленький кирпичик честной речи (прецедент — facts.paths_word
    для «путь/пути/путей»): отчёт не ломает грамматику числом.
    """
    if count % 10 == 1 and count % 100 != 11:
        return one
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return few
    return many


def _short(sentence: str) -> str:
    """Первые слова предложения для отчёта: длинное — честное «…».

    «Токио — самый большой мегаполис в мире и один из самых
    безопасных городов планеты» -> «Токио — самый большой мегаполис …»
    (прецедент — укорочение цитат пересказом, MAX_QUOTE).
    """
    words = sentence.split()
    if len(words) <= UNCLEAR_WORDS:
        return sentence
    return " ".join(words[:UNCLEAR_WORDS]) + " …"


def _triple_line(x: str, y: str) -> str:
    """Строка определения для отчёта: «X» — это — «Y» (формат троек)."""
    return "«{}» — {} — «{}»".format(x, triples.LINK, y)


def _header(total: int, learned: int, confirmed: int, known: int,
            unclear: int) -> str:
    """Первая строка отчёта: что текст был, и что из него вышло.

    Ненулевые части честно названы числом с правильной формой слова
    (_plural); нулевые не упоминаются — отчёт не шумит пустяками.
    """
    parts = ["выучил {} {}".format(
        learned, _plural(learned, "новое знание", "новых знания",
                         "новых знаний"))]
    if confirmed:
        parts.append("подтвердил {} {}".format(
            confirmed, _plural(confirmed, "вывод", "вывода", "выводов")))
    if known:
        parts.append("уже знал {}".format(known))
    if unclear:
        parts.append("не понял {} {}".format(
            unclear, _plural(unclear, "предложение", "предложения",
                             "предложений")))
    return ("Прочитал ваш текст как опыт: {} {} — {}."
            .format(total, _plural(total, "предложение", "предложения",
                                   "предложений"), ", ".join(parts)))


def _report(total: int, learned: List[Tuple[str, str]],
            confirmed: List[Tuple[str, str]], known: List[Tuple[str, str]],
            unclear: List[str], disputes: List[str]) -> str:
    """Отчёт о прочитанном тексте: заголовок, выученное, спор, непонятое.

    Каждая часть — маленький список «— …» или честное число; порядок:
    что выучил -> что подтвердил -> что уже знал -> спор -> что не понял
    (сначала знание, потом вопросы к человеку; прецедент — порядок
    «пробелы важнее гипотез» у рефлексии).
    """
    lines = [_header(total, len(learned), len(confirmed), len(known),
                     len(unclear))]
    if learned:
        lines.append("Выучено «из текста»:")
        lines += ["— " + _triple_line(x, y) for x, y in learned]
    if confirmed:
        lines.append("Ваш текст подтвердил мой вывод (стал фактом):")
        lines += ["— " + _triple_line(x, y) for x, y in confirmed]
    if known:
        lines.append("Уже знал:")
        lines += ["— " + _triple_line(x, y) for x, y in known]
    lines += disputes
    if unclear:
        lines.append("Не понял:")
        lines += ["— " + _short(one) for one in unclear[:UNCLEAR_SHOWN]]
        if len(unclear) > UNCLEAR_SHOWN:
            lines.append("…и ещё {}.".format(len(unclear) - UNCLEAR_SHOWN))
    return "\n".join(lines)


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Прочитать реплику как текст-опыт: (текст, причина, уверенность) / None.

    Реплика — текст (is_material): определения извлекаются (_absorb:
    новые — видом «из текста», выводы подтверждаются, известное не
    трогается), спор называется спором и спрашивает (dispute_note),
    непонятое честно перечисляется (_report). Не текст (одно
    предложение или без определений) — None: фраза остаётся живой
    речью (выслушивание этапа 57, вопросы, рефлексы).

    Причина называет источник для «почему»: «из вашего текста: N
    предложений, M нового знания». Уверенность «скорее уверен» —
    материал дал человек, но не командой (как у разговора этапа 57).
    """
    if not is_material(phrase):
        return None
    statements = _statements(phrase)
    learned, confirmed, known = _absorb(state.memory, statements)
    unclear = _unclear(phrase)
    # Спор не молчит: каждое определение текста проверяется на спор
    # с готовым знанием о субъекте (включая спор внутри самого текста);
    # повторы одного спора не повторяются (словарь по субъекту).
    noted: dict = {}
    for x, y, _sentence in statements:
        note = triples.dispute_note(state.memory, x)
        if note:
            noted.setdefault(x, note)
    report = _report(len(statements) + len(unclear), learned, confirmed,
                     known, unclear, list(noted.values()))
    reason = ("из вашего текста: {} {}, {} {}"
              .format(len(statements) + len(unclear),
                      _plural(len(statements) + len(unclear),
                              "предложение", "предложения", "предложений"),
                      len(learned),
                      _plural(len(learned), "новое знание", "новых знания",
                              "новых знаний")))
    return report, reason, "скорее уверен"
