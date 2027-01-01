# -*- coding: utf-8 -*-
"""Правила ответа ума на голограммах — примесь класса Mind (этап 543).

Файл mind.py держит потолок 500 строк (методика), поэтому правила ответа,
построенные на памяти утверждений (holo.py) и оценке (hjudge.py), живут здесь
и подмешиваются к классу Mind: class Mind(Judging).

Кирпичики (методы Mind):
- _degree(item) -> сколько раз предмет встречался (частота соседа для мягких кодов);
- _by_judgement(asked) -> (ответ, уверенность, причина) или None: оценка
  утверждения по опыту — да / вероятно / скорее нет; «не знаю» молчит;
- question_like(text) -> похоже ли на вопрос: знак «?» или выученное слово пробела (незнакомое
  слово вопросом не считается — иначе команда «вспомни X» с новым словом уходила уму, урок e2e);
- judge_text(text) -> (вердикт, уверенность, свидетельство) для команды «ум оцени»;
- _rebuild_fanin() -> после перезапуска сосчитать, скольким вопросам отвечал каждый текст;
- _from_episodes(ranked, cue, asked_text) -> известная фраза, начинающаяся вопросом;
- _remembered(ranked) -> прежний ответ на такой же вопрос или None; текст,
  отвечавший многим разным вопросам (MIN_FANIN), — отказ учителя, а не ответ.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import text
from .hjudge import LIKELY, UNKNOWN, YES

USER = "пользователь"   # роль человека в опыте (mind.py импортирует константу отсюда)

JUDGE_REASON = "оценка по опыту"   # причина ответа-оценки утверждения
MIN_SAME = 0.9           # доля совпадения вопроса, ниже которой прежний ответ не «помнится» (проба: 0,74 хватало)
MIN_FANIN = 3           # скольким разным вопросам может отвечать один текст: больше — отказ, а не ответ
FANIN_WHY = ("проба сессии 311: отказ «Мне пока нечего ответить» запоминался ответом на каждый новый вопрос "
             "и выдавался с уверенностью 100 %; настоящий ответ отвечает одному вопросу, отказ — многим")


class Judging:
    """Ответ по памяти утверждений: оценка, вопрос без знака, защита от отказов."""

    def _degree(self, item: int) -> int:
        """Сколько раз предмет встречался в потоке — частота соседа для мягких кодов."""
        return self.assoc.rows.get(self.assoc.uni, {}).get(item, 0)

    def _judgable(self, asked: List[int]) -> bool:
        """Просит ли фраза оценки: все её слова знакомы и ни одно не слово пробела
        (незнакомое слово ум оценить не может — вопрос с ним ищет слово, а не оценку)."""
        words = [i for i in asked if self._is_word(i)]
        return len(words) >= 2 and not self.holo.gaps(words) and all(self._degree(i) > 0 for i in words)

    def _by_judgement(self, asked: List[int]) -> Optional[Tuple[str, float, str]]:
        """Оценка утверждения по опыту (hjudge.py): «не знаю» молчит — путь ищут другие органы."""
        words = [i for i in asked if self._is_word(i)]
        verdict, confidence, proof = self.judge.verdict(words, self.holo.text)
        if verdict == UNKNOWN or not proof:
            return None
        self.judged += 1
        if verdict == YES:
            return ("да — я это слышала: «{}»".format(proof), confidence, JUDGE_REASON)
        if verdict == LIKELY:
            return ("вероятно — по аналогии с «{}»".format(proof), confidence, JUDGE_REASON)
        return ("скорее нет — по моему опыту «{}»".format(proof), confidence, JUDGE_REASON)

    def question_like(self, text_in: str) -> bool:
        """Похоже ли на вопрос: есть знак «?» или выученное слово пробела."""
        items = [item for item, _ in text.tokens(text_in)]
        words = [self.lex.id(i) for i in items if i.startswith("w:")]
        return "e:?" in items or bool(self.holo.gaps(words))     # в обороте фраза сначала услышана: слово пробела уже посчитано

    def judge_text(self, text_in: str) -> Tuple[str, float, str]:
        """Оценить фразу по опыту (команда «ум оцени»): (вердикт, уверенность, свидетельство)."""
        words = [self.lex.id(item) for item, _ in text.tokens(text_in) if item.startswith("w:")]
        return self.judge.verdict(words, self.holo.text)

    def _rebuild_fanin(self) -> None:
        """После перезапуска: скольким вопросам отвечал каждый текст ответа."""
        self.fanin = {}
        for record in self.episodes.rows[self.episodes.start:]:
            link = record[3]
            if link >= 0 and any(self.lex.name(i) == "e:?" for i in self.episodes.rows[link][0]):
                self.fanin[record[2]] = self.fanin.get(record[2], 0) + 1

    def _from_episodes(self, ranked, cue, asked_text):
        """Правило ответа из вспомненных эпизодов (одно): вопрос совпадает с началом известной
        фразы — ум возвращает саму фразу («помню похожую фразу»)."""
        cov, row = ranked[0]
        record = self.episodes.rows[row]
        if cov >= 0.75 and record[2].lower() != asked_text.lower():
            return (record[2], cov * 0.7, "помню похожую фразу")
        return None

    def _remembered(self, ranked) -> Optional[Tuple[str, float, str]]:
        """Прежний ответ на такой же вопрос (правило 1 — память, остаётся первым)."""
        for cov, row in ranked:
            record = self.episodes.rows[row]
            if cov < MIN_SAME:          # этап 543: «помню ответ» — только на тот же вопрос (прежде хватало половины совпадения)
                continue
            if any(self.lex.name(i) == "e:?" for i in record[0]) and record[1] == USER and record[3] >= 0:
                reply = self.episodes.rows[record[3]][2]
                if self.fanin.get(reply, 0) > MIN_FANIN:      # один текст ответил многим разным вопросам — это отказ
                    continue
                return (reply, min(1.0, cov), "помню ответ на этот вопрос")
        return None

