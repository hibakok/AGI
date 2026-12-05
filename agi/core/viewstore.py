# -*- coding: utf-8 -*-
"""Склад мнений: действующие оценки и история перемен (этап 113, R16 — шаг 2).

Хранилище ветви мнений (вынесено из opinion.py по методике «файл растёт —
делим»: слух и ответы остались в opinion.py, хранение — здесь; прецедент —
cmd_memory.py у реестра команд, этап 99 docs/ROADMAP.md). Склад знает
про JSON и потолки, но ни про консоль, ни про мышление — чистые данные.

Формат data/views.json (v2, этап 113):

    {"мёд": {"evals": ["скучный"], "past": ["вкусный"]}}

- «evals» — действующие оценки предмета (сказанные без перемены,
  порядок — свежести; потолок MAX_EVALS);
- «past» — снятые переменою (порядок — свежести снятых; потолок
  MAX_PAST): «передумал: мёд скучный» снимает действующие и уносит
  их в прошлое — старое мнение названо и не потеряно.

Старый формат этапа 112 (плоский список «предмет -> [оценки]»)
читается и поднимается до v2 без потерь: все оценки — действующие,
прошлое пусто (старые данные не ломаются — правило методики).

Честность потолков: предметов не больше MAX_SUBJECTS (уходит самый
старый), оценок и прошлого — по своим потолкам (уходит самое старое);
память мнений не растёт бесконечно, как и вся память проекта.

Битый/чужой файл молча пуст (склад честно начинает заново), пустой
предмет или оценка не пишутся. Переживает перезапуск: грузится
при старте, сохраняется при каждой перемене.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from . import morph, text

# Сколько предметов, действующих оценок и снятых помнить: мнение живёт
# разговором, а память не растёт бесконечно — уходит самое старое
# (числа те же, что были у склада этапа 112, плюс потолок прошлого).
MAX_SUBJECTS = 500
MAX_EVALS = 5
MAX_PAST = 5


class Views:
    """Склад мнений: «предмет -> {действующие, прошлое}» (data/views.json)."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — склад только в ОЗУ (так работают проверки);
        иначе — долговременный: грузится при старте, сохраняется
        при каждой записи. Чужой/битый файл молча пуст."""
        self._path = path
        self._items: dict = {}
        if self._path is not None:
            self._items = self._parse(files.read_text(self._path))

    def _parse(self, raw: str) -> dict:
        """Разбор файла: v2 (словарь evals/past) и v1 (плоский список
        этапа 112, поднимается без потерь); битое — пусто."""
        import json

        try:
            loaded = json.loads(raw or "{}")
        except ValueError:
            return {}
        if not isinstance(loaded, dict):
            return {}
        clean: dict = {}
        for subject, record in loaded.items():
            if isinstance(record, list):
                # Формат этапа 112: все сказанные оценки действующие,
                # прошлого ещё не было.
                record = {"evals": record, "past": []}
            if not isinstance(record, dict):
                continue
            evals = [str(one) for one in record.get("evals", [])
                     if str(one).strip()]
            past = [str(one) for one in record.get("past", [])
                    if str(one).strip()]
            if isinstance(subject, str) and subject.strip() \
                    and (evals or past):
                clean[subject.strip()] = {
                    "evals": evals[:MAX_EVALS],
                    "past": past[:MAX_PAST],
                }
        return dict(list(clean.items())[:MAX_SUBJECTS])

    def _save(self) -> None:
        """Сохранение склада (долговременный режим)."""
        import json

        if self._path is None:
            return
        files.write_text(self._path, json.dumps(
            self._items, ensure_ascii=False, indent=1, sort_keys=True))

    def _record(self, key: str) -> dict:
        """Запись предмета (создаёт пустую, не трогая склад)."""
        return self._items.get(key, {"evals": [], "past": []})

    def note(self, subject: str, evaluation: str) -> bool:
        """Запоминает оценку: True — новая (не звучала действующей).

        Повтор — не новость (как услышанное определение: вторая та же
        строка не пишется). Формы слов — одна оценка: «скучным»
        рядом с «скучный» не пишется (корень один — морфология,
        как формы фактов этапа 36), в складе остаётся дословное
        слово первого звучания (честность этапа 112: ваше мнение —
        ваши слова). Пустые честно не пишутся. Потолок MAX_EVALS
        уносит самую старую действующую, MAX_SUBJECTS — самый старый
        предмет (память не растёт бесконечно). Снятые не трогает:
        перемена — единственный путь в прошлое.
        """
        key = text.normalize(subject)
        value = text.normalize(evaluation)
        if not key or not value:
            return False
        record = self._record(key)
        known = record["evals"]
        if self._same_eval(value, known):
            return False
        known.append(value)
        record["evals"] = known[-MAX_EVALS:]
        self._items[key] = record
        if len(self._items) > MAX_SUBJECTS:
            self._items = dict(list(self._items.items())[1:])
        self._save()
        return True

    @staticmethod
    def _same_eval(value: str, known: List[str]) -> bool:
        """Правда ли, что оценка уже звучала (точно или формой слова)."""
        if value in known:
            return True
        stem = morph.stem(value)
        return any(morph.stem(one) == stem for one in known)

    def rethink_note(self, subject: str,
                     evaluation: str) -> Optional[Tuple[List[str], bool]]:
        """Перемена мнения: (прежние действующие, была ли перемена) / None.

        Новое мнение становится ЕДИНСТВЕННЫМ действующим, прежние
        действующие снимаются в прошлое (потолок MAX_PAST). Перемены
        нет (False), когда новое совпадает с действующим — точно
        или формой слова («передумал: мёд скучным» после «скучный»
        — то же мнение, как и у note); прежние при этом
        возвращаются пустыми (нечего называть снятым). None — пустой
        предмет или оценка. Прежних не было — перемена записывает
        первое мнение (пустой список прежних, True): честно сказать
        «менять было нечего».
        """
        key = text.normalize(subject)
        value = text.normalize(evaluation)
        if not key or not value:
            return None
        record = self._record(key)
        former = list(record["evals"])
        record["evals"] = [value]
        changed = not self._same_eval(value, former)
        if changed:
            record["past"] = (former + record["past"])[:MAX_PAST]
        self._items[key] = record
        if len(self._items) > MAX_SUBJECTS:
            self._items = dict(list(self._items.items())[1:])
        self._save()
        return former, changed

    def items(self, subject: str) -> List[str]:
        """Действующие оценки о предмете (точное совпадение ключа)."""
        return list(self._record(text.normalize(subject))["evals"])

    def past(self, subject: str) -> List[str]:
        """Снятые переменою оценки о предмете (порядок свежести)."""
        return list(self._record(text.normalize(subject))["past"])

    def subject_by_form(self, subject: str) -> str:
        """Ключ склада по форме предмета: точный, иначе по корню слова.

        «что ты думаешь про столицу» найдёт мнение о «столица»
        (прецедент — факт по форме слова, этап 36: догадка о форме
        честнее молчания). Беглая гласная тоже честно ловится: «о чае»
        (предмет «чай») — корень без последней буквы продолжается
        не больше чем одной согласной («ча» + «й», но не «мор»
        + «оз»). Не нашлось — пустая строка.
        """
        key = text.normalize(subject)
        if not key:
            return ""
        if key in self._items:
            return key
        if " " not in key:
            for known in self._items:
                if " " not in known and morph.alike(key, known):
                    return known
            prefix = key[:-1]
            if len(prefix) >= 2:
                for known in self._items:
                    if " " not in known and len(known) >= 3 \
                            and known.startswith(prefix) \
                            and len(known) - len(prefix) <= 1 \
                            and (len(known) == len(prefix)
                                 or known[-1] not in "аеёиоуыэюя"):
                        return known
        return ""

    def subjects(self) -> List[str]:
        """Все предметы мнений (для проверок и «статуса»)."""
        return list(self._items)

    def count(self) -> int:
        """Сколько всего оценок хранится (действующие и снятые)."""
        return sum(len(one["evals"]) + len(one["past"])
                   for one in self._items.values())
