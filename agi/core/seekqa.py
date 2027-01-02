# -*- coding: utf-8 -*-
"""ЖИВЫЕ ДИАЛОГИ КАК ОПЫТ: вопросы людей и лучшие ответы на них (этап 561).

Зачем: ум учится отвечать на вопросы — но в его опыте ответом была речь рукописного
учителя-шаблонника. Сайты вопросов и ответов (Stack Exchange: программирование по-русски
и по-английски) хранят миллионы настоящих вопросов с ответами лучших специалистов —
публичный API, без ключей. Такие пары входят в ум В ФОРМЕ ОБОРОТА: вопрос под знаком
человека, ответ под знаком Агни (seeker.Portion.dialogues).

Кирпичики:
- threads(вопросы, ответы) -> [(вопрос, ответ)] — из ответов API: взятый ответ, иначе первый
  по голосам; без ответа, пустой или короткий — пропущены; тела — чистым текстом (seekhtml);
- portion(пары) -> str — текст порции для копии в data/сеть и Потока («Вопрос: … Ответ: …»);
- Threads: next(get) -> [(вопрос, ответ)] | None — страница потоков (до PAGE вопросов);
  alive() -> bool; quota — остаток дневной квоты API; error — последняя неудача.

Правила вежливости: пауза после отказа сети (RETRY), при низкой квоте и при отказе «слишком
много запросов» — QUOTA_WAIT; поле backoff ответа исполняется. Без сети источник молчит.
"""
from __future__ import annotations

import json
import time
from typing import Callable, Dict, List, Optional, Tuple

from ..system import web
from . import seekhtml

API = "https://api.stackexchange.com/2.3"
SITES = ("ru.stackoverflow", "stackoverflow")   # по-русски — вдвое чаще (чередование сайтов ниже)
PAGE = 100          # вопросов за страницу (ответы — одним запросом на столько же)
QUOTA_FLOOR = 40    # остаток квоты ниже — источник отдыхает QUOTA_WAIT (без ключа квота 300 в сутки)
QUOTA_WAIT = 6 * 3600.0
RETRY = 900.0       # секунд паузы после отказа сети или пустой страницы
QUESTION_MAX = 1500 # знаков тела вопроса (заголовок всегда целиком)
ANSWER_MIN = 60     # короче — не ответ
ANSWER_MAX = 4000   # длиннее — обрезается по предложению

Pair = Tuple[str, str]


def threads(questions: List[Dict], answers: List[Dict]) -> List[Pair]:
    """Вопросы и их ответы (из ответа API) -> пары (вопрос, ответ) чистым текстом."""
    mine: Dict[object, List[Dict]] = {}
    for answer in answers:
        mine.setdefault(answer.get("question_id"), []).append(answer)
    out: List[Pair] = []
    for question in questions:
        found = mine.get(question.get("question_id"))
        if not found:
            continue
        best = next((one for one in found if one.get("is_accepted")), found[0])
        reply = seekhtml.plain(str(best.get("body") or ""))
        ask = (seekhtml.plain(str(question.get("title") or "")) + "\n\n"
               + seekhtml.cut(seekhtml.plain(str(question.get("body") or "")), QUESTION_MAX)).strip()
        if len(reply) < ANSWER_MIN or len(ask) < 10:
            continue
        out.append((ask, seekhtml.cut(reply, ANSWER_MAX)))
    return out


def portion(pairs: List[Pair]) -> str:
    """Пары -> текст порции («Вопрос: … / Ответ: …») — копия в data/сеть и школьные пары Потока."""
    return "\n\n".join("Вопрос: %s\nОтвет: %s" % (ask, reply) for ask, reply in pairs)


class Threads:
    """Источник живых диалогов: страницы вопросов по голосам -> пары."""

    def __init__(self, site: str = SITES[0]) -> None:
        self.site = site
        self.page = 0
        self.quota: Optional[int] = None   # остаток дневной квоты (последний ответ API)
        self.pause_until = 0.0
        self.count = 0                     # пар добыто за жизнь
        self.chars = 0                     # знаков добыто
        self.error: Optional[str] = None

    def alive(self) -> bool:
        """Не время ли молчать (квота, отказ сети)."""
        return time.time() >= self.pause_until

    def next(self, get: Callable = web.get) -> Optional[List[Pair]]:
        """Следующая страница потоков -> пары; None — источник молчит (квота, сеть, пусто).
        Сайт чередуется: русская страница, затем английская."""
        if not self.alive():
            return None
        site = SITES[self.page % len(SITES)]
        self.page += 1
        data = self._get(get, "/questions?order=desc&sort=votes&site=%s&pagesize=%d&page=%d&filter=withbody"
                         % (site, PAGE, (self.page - 1) // len(SITES) + 1))
        if data is None:
            return None
        questions = [one for one in data.get("items", []) if isinstance(one, dict) and "question_id" in one]
        ids = ";".join(str(one["question_id"]) for one in questions if one.get("is_answered"))
        if not ids:
            return self._quiet("страница без отвеченных вопросов")
        data = self._get(get, "/questions/%s/answers?order=desc&sort=votes&site=%s&pagesize=%d&filter=withbody"
                         % (ids, site, PAGE))
        if data is None:
            return None
        pairs = threads(questions, data.get("items", []))
        if not pairs:
            return self._quiet("ни одного пригодного потока")
        self.count += len(pairs)
        self.chars += sum(len(ask) + len(reply) for ask, reply in pairs)
        self.error = None
        return pairs

    def _get(self, get: Callable, path: str) -> Optional[Dict]:
        """Один запрос API -> разбор JSON; отказ, ошибка и квота — пауза и None."""
        raw = get(API + path, timeout=15.0)
        if not raw:
            return self._quiet("нет ответа API")
        try:
            data = json.loads(raw)
        except ValueError:
            return self._quiet("ответ API не JSON")
        if not isinstance(data, dict):
            return self._quiet("ответ API не объект")
        if "backoff" in data:
            self.pause_until = max(self.pause_until, time.time() + float(data["backoff"]))
        if data.get("error_id") or "error" in data:
            return self._quiet("API: %s" % (data.get("error_message") or data.get("error") or data.get("message") or "ошибка"),
                               QUOTA_WAIT if data.get("error_name") == "throttled" or data.get("error") == 502 else RETRY)
        quota = data.get("quota_remaining")
        if isinstance(quota, int):
            self.quota = quota
            if quota < QUOTA_FLOOR:
                return self._quiet("дневная квота исчерпана (остаток %d)" % quota, QUOTA_WAIT)
        return data

    def _quiet(self, why: str, wait: float = RETRY) -> None:
        self.error = why
        self.pause_until = max(self.pause_until, time.time() + wait)
        return None
