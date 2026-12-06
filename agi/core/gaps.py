"""Слепые зоны: фразы, на которые не нашлось ответа (этап 11).

Кирпичик самообучения (docs/ROADMAP.md, этап 11). Когда мышление
не находит ни урока, ни правила, ни факта, ни рефлекса, фраза
становится «слепой зоной»: Агни честно признаётся, что не знает,
и запоминает это. Из слепых зон вырастает самообучение — пользователь
учит программу, и зона закрывается.

Формат файла data/gaps.json — список записей:

    ["нормализованная фраза", сколько раз спрашивали]

Число вопросов показывает, чего пользовательу хочется больше всего:
если «незнаемая» фраза звучит пять раз — это самая горячая слепая
зона, её стоит закрыть первой. Порядок записей — порядок появления
(новые фразы в конец), поэтому это записи, а не словарь, как у целей.

Кирпичик повторяет устройство целей (core/goals.py): load_records /
save_records из core/storage.py, тихие ошибки, ОЗУ без пути — для
проверок. Список ограничен потолком MAX_GAPS: память не растёт
от долгого диалога (см. раздел 11 METHODOLOGY.md).
"""
from __future__ import annotations

from typing import Callable, List, Optional, Set, Tuple

from ..system.files import PathLike
from . import reach, storage, text

# Сколько фраз держать в списке: новые вытесняют самые неспрашиваемые
# (по счётчику), поэтому потолок не теряет «горячие» зоны.
MAX_GAPS = 200


class Gaps:
    """Слепые зоны: фразы без ответа и сколько раз их спрашивали."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — зоны только в ОЗУ (так работают проверки);
        иначе — зоны долговременные: грузятся при старте, сохраняются
        при каждом изменении (см. agi/core/storage.py, load_records).
        """
        self._path = path
        self._items: List[Tuple[str, int]] = []  # (нормализованная фраза, счётчик)
        if self._path is not None:
            self._items = self._parse(storage.load_records(self._path))

    def note(self, phrase: str) -> int:
        """Запоминает фразу без ответа: новую добавляет, знакомую считает.

        Фраза нормализуется (как ключи фактов). Возвращает счётчик фразы
        после записи (сколько раз её спрашивали всего). Пустая фраза
        не запоминается (возвращает 0). Знакомая фраза поднимается
        в конец списка — свежие зоны видны в «чему научиться» первыми.
        """
        key = text.normalize(phrase)
        if not key:
            return 0
        for index, (known, count) in enumerate(self._items):
            if known == key:
                count += 1
                self._items.pop(index)
                self._items.append((key, count))  # свежая зона — в конец
                self._save()
                return count
        self._items.append((key, 1))
        self._trim()
        self._save()
        return 1

    def resolve(self, phrase: str) -> bool:
        """Закрывает зону: фраза теперь отвечает (урок или факт).

        Удаляет фразу из слепых зон, если она там была. True — зона
        была и закрылась, False — такой зоны не было. Нормализация —
        та же, что у уроков: «научи Доброе утро = …» закрывает зону
        «доброе утро».
        """
        key = text.normalize(phrase)
        kept = [item for item in self._items if item[0] != key]
        if len(kept) == len(self._items):
            return False
        self._items = kept
        self._save()
        return True

    def resolve_matching(self, words) -> int:
        """Закрывает все зоны, которым подходит правило с условием words.

        Кирпичик этапа 12 (частотный анализ): правило «когда слова =
        ответ» срабатывает на любую речь со всеми словами условия —
        значит, слепые зоны, содержащие эти слова, больше не слепые:
        их закрывает само правило. Слова нормализуются и сравниваются
        с нормализованными фразами зон, как это делает поиск правил
        (Scripts.lookup в core/scripts.py). Закрываются ровно те зоны,
        что показывает with_words (предпросмотр правила, этап 14).
        Возвращает число закрытых зон; 0 — ни одна зона не содержит
        все слова условия.
        """
        phrases = {phrase for phrase, _count in self.with_words(words)}
        if not phrases:
            return 0
        kept = [item for item in self._items if item[0] not in phrases]
        closed = len(self._items) - len(kept)
        if closed:
            self._items = kept
            self._save()
        return closed

    def with_words(self, words) -> List[Tuple[str, int]]:
        """Зоны, содержащие все слова: [(фраза, счётчик)] в порядке частоты.

        Кирпичик этапа 14 docs/ROADMAP.md (зоны под рукой). Одни и те же
        зоны нужны трём местам самообучения: фильтру «чему научиться
        <слова>» (показать их), предпросмотру готового правила (посчитать,
        сколько закроет) и самому закрытию (resolve_matching). Слова
        нормализуются и сравниваются с нормализованными фразами зон,
        как в поиске правил; зона подходит, если в ней есть все слова.
        Порядок — тот же, что в «чему научиться» (top): от частых
        к редким, при равном счётчике свежая зона выше. Пустое условие
        (после нормализации не осталось слов) — пустой список.
        """
        condition = set(text.normalize(" ".join(words)).split())
        if not condition:
            return []
        found = [item for item in self._items
                 if condition <= set(item[0].split())]
        ordered = sorted(
            enumerate(found),
            key=lambda pair: (-pair[1][1], -pair[0]),
        )
        return [item for _, item in ordered]

    def resolve_if(self, answered: Callable[[str], bool]) -> int:
        """Закрывает все зоны, на которые функция отвечает True: сколько.

        Тонкая обёртка над close_if (правило закрытия одно): считающему
        месту не нужен список — кирпичик этапа 13 живёт без изменений.
        """
        return len(self.close_if(answered))

    def close_if(self, answered: Callable[[str], bool],
                 fresh: Optional[Set[str]] = None) -> List[Tuple[str, int]]:
        """Закрывает все зоны, на которые функция отвечает True: закрытые.

        Кирпичик этапа 13 docs/ROADMAP.md (знание закрывает зоны),
        список — этап 99 (ступень R11 — шаг 2: напоминания по делу):
        close_if возвращает закрытые зоны СО СЧЁТЧИКАМИ — «Вы спрашивали
        «X» (N раз)» называет настоящие числа, а не только количество
        закрытого. answered — функция «фраза → bool», которая говорит,
        отвечает ли фразу теперь какой-нибудь источник (например,
        mind.answered — «запомни» и «синоним» так закрывают зоны,
        которые начали отвечаться). Зона, для которой answered вернул
        False, остаётся. Порядок — порядок списка зон (появления).
        Гигиена этапа 132 (страховка R19): answered зовётся ОДИН раз
        на зону — разбиение одним проходом; прежде она звалась дважды
        (списки closed и kept считались независимо), а answered —
        полный прогон мышления по всем фактам: на выросшей памяти
        двойной прогон удваивал цену каждого нового знания (нашёл
        генератор случайных диалогов, tools/fuzz.py). Результат тот же:
        разбиение лишь считает, ответы не меняются.
        Этап 138 (петля R19 — третья правка): fresh — досягаемость
        свежего знания (reach.hint, слова и корни фактов с последнего
        закрытия + синонимы), None — свежего знания нет, проверяются
        все зоны (прежний полный путь: команды, файл опыта, старт).
        Зона, чьи слова свежее знание не трогает, ответ не сменила:
        её прошлый «не отвечается» честно остаётся, полного прогона
        мышления для неё не тратится — квадратика «все зоны × полное
        мышление на каждом новом знании» уходит. Порядок закрытых —
        тот же порядок списка зон (появления), что и в полном пути.
        """
        closed: List[Tuple[str, int]] = []
        kept: List[Tuple[str, int]] = []
        for item in self._items:
            if fresh is not None and not reach.touched(item[0], fresh):
                kept.append(item)  # свежее знание фразы не трогает
                continue
            if answered(item[0]):
                closed.append(item)
            else:
                kept.append(item)
        if closed:
            self._items = kept
            self._save()
        return closed

    def items(self) -> List[Tuple[str, int]]:
        """Все зоны списком (фраза, счётчик) в порядке появления."""
        return list(self._items)

    def top(self, limit: int = 10) -> List[Tuple[str, int]]:
        """Самые спрашиваемые зоны (фраза, счётчик), от частых к редким.

        Порядок устойчив: при равном счётчике — позиция в списке
        (позднее добавленная — выше). Это и есть «чему научиться»:
        что спрашивали чаще всего.
        """
        ordered = sorted(
            enumerate(self._items),
            key=lambda pair: (-pair[1][1], -pair[0]),
        )
        if limit <= 0:
            return []
        return [item for _, item in ordered[:limit]]

    def count(self) -> int:
        """Сколько фраз накопилось в списке слепых зон."""
        return len(self._items)

    def total(self) -> int:
        """Сколько реплик осталось без ответа всего (сумма счётчиков).

        Пишется в «статус»: видно, сколько вопросов накопилось не зря —
        по ним видно, чему учить.
        """
        return sum(count for _, count in self._items)

    def _trim(self) -> None:
        """Лишние фразы при переполнении: уходит самая неспрашиваемая.

        Сначала — по счётчику (редкие без ответа), при равном счётчике —
        самая старая (первый индекс в списке). Горячие зоны переживают
        потолок; новая фраза не вытесняет сама себя: у неё тот же
        счётчик 1, но индекс последний — уйдёт более старая.
        """
        while len(self._items) > MAX_GAPS:
            index = min(
                range(len(self._items)),
                key=lambda i: (self._items[i][1], i),
            )
            del self._items[index]

    def _save(self) -> None:
        """Сохраняет зоны в файл, если они долговременные.

        Неудачное сохранение не роняет программу: зоны остаются в ОЗУ.
        """
        if self._path is not None:
            records = [[phrase, count] for phrase, count in self._items]
            storage.save_records(self._path, records)

    @staticmethod
    def _parse(records: List[list]) -> List[Tuple[str, int]]:
        """Записи из файла -> слепые зоны: только [строка, число >= 1].

        Чужой формат молча отбрасывается — битый файл не роняет программу.
        """
        items: List[Tuple[str, int]] = []
        for record in records:
            if len(record) < 2:
                continue
            phrase, count = record[0], record[1]
            if not isinstance(phrase, str) or not isinstance(count, int) \
                    or isinstance(count, bool):
                continue
            phrase = text.normalize(phrase)
            if not phrase or count < 1:
                continue
            items.append((phrase, count))
        return items
