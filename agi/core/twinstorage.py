# -*- coding: utf-8 -*-
"""Склад двойника: хранение поглощаемости по видам (этапы 275–278).

Вынесено из absorbtwin.py по потолку строк методики (гигиена этапа
278, прецедент — embedstore.py для embed.py): ХРАНЕНИЕ — договор
формата файла data/twin.json, склад живёт здесь, проход и сверка —
в absorbtwin (модуль поведения). Изоляция: склад знает файл и счётчики,
модуль поведения знает склад и оборот; меняют их разные шаги.

История полей (эволюция формата, не слом):

- этап 275 — плоский {вид: {seqs, totals}}: доля дословных по видам;
- этап 278 — {kinds: {вид: {seqs, totals}}, tail: [слово, …]}:
  хвост последнего ответа (семя прохода двойника), потолок
  TWIN_TAIL слов, валюта — знак «отв:» изолированного пространства
  ответов. Старый формат читается честно: счётчики узнаются по своим
  ключам, хвост пуст — доучится живой речью (прецедент — поле
  «nexts» субстрата этапа 276);
- этап 280 — {…, tails: {вид: [слово, …]}}: СЕМЕЙСТВО ХВОСТОВ
  ПО ВИДАМ (остаток № 4 ревизии 78 «хвост один на все виды»):
  знак конца ответа несёт ВИД (ownmodel.end_mark), узел «конец ->
  первое слово» живёт в СВОЁМ виде — семя прохода двойника тоже
  обязано быть видом (родовой хвост смешивал чужие). Родовой «tail»
  живёт (хвост ПОСЛЕДНЕГО ответа любого вида — контекст обучения
  модели себя после перезапуска, restore_tail этапа 278); старый
  файл без «tails» читается честно — хвосты видов пусты, доучатся
  живой речью.
- этап 289 — {…, voices: {вид: карточка}}: ГОЛОС ВИДА (шаг 4 столпа
  «Поглощение без заминок» — ПУНКТУАЦИЯ ПОГЛОЩЁННОГО ОТВЕТА):
  карточка звучания последнего ответа ветви (знаки по позициям
  смысловых слов + разрезы строк, twinvoice.hear) — поглощённый
  проход применяет её ПОЗИЦИЯМИ (twinvoice.apply) и звучит ветвью,
  не сухими словами. Карточку пишет ТОЛЬКО ветвь (анти-самоэхо:
  поглощённый ответ — эхо опыта, не источник происхождения);
  старый файл без «voices» читается пустыми голосами — доучится
  живой речью (эволюция формата, не слом).
- этап 297 — {…, voices: {ключ: карточка}}: КОПИЛКА ГОЛОСА ПО
  ПРЕДМЕТАМ (живая проба ДО кода — tools/probe297_before.py,
  сцена Е; остаток № 2 ревизий 87+91+92 «Критического разбора»):
  перезапись карточки жива — после осётра карточка вида «сводка»
  несла только его слова (мурена=0, осётр=4). Разнородные карты
  одного вида теряли прежний предмет ЦЕЛИКОМ (маршрут понимания
  читает карточку ПОСЛЕДНЕЙ встречи ветви — чужие разрезы на
  чужой карте). Ключ копилки — «вид :: корень предмета вопроса»
  (разделитель «::» нормализация речи срезает — коллизий со
  словами нет, прецедент ключа глубины embedq3 этапа 293):
  каждый предмет держит СВОЮ карточку, перезапись жива только
  внутри предмета. Без предмета (команды — ask пуст) ключ — сам
  вид, прежнее поведение. Старый файл (ключи без «::») читается
  прежними карточками вида — предмет без своей карточки честно
  берёт карточку вида (эволюция формата, не слом).

Пороги готовности (TWIN_MIN, TWIN_SHARE) живут в absorbtwin —
числа ПОВЕДЕНИЯ (когда вид отдаёт работу), не формата; склад
импортирует их оттуда, как двигатель импортирует потолок словаря
у данных (одна правда на число, import вниз запрещён не ломать:
absorbtwin не импортирует этот модуль верхнего слоя, проводка
однонаправленная storage <- behavior невозможна, потому пороги
передаются в ready()? Нет: предикат нужен складу же (taken,
status) — потому числа живут в absorbtwin и склад берёт их
через late import внутри методов? Проще и честнее: числа —
аргументы константы модуля-владельца, склад читает их атрибутом
модуля при вызове (детали — ready/taken).

Модуль знает файл и ownmodel.OwnModel.MARK (валюта знака «отв:»);
ни про консоль, ни про ветви, ни про состояние он не знает.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional

from ..system import files
from ..system.files import PathLike
from . import ownmodel


class TwinStore:
    """Склад поглощаемости: дословные воспроизведения по видам."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — склад только в ОЗУ (проверки); иначе — долговременный."""
        self._path = path
        # {вид: {"seqs": сколько дословных, "totals": сколько ответов}}
        # — та же валюта видов, что absorb и методстат; счётчики
        # переживают перезапуск, истории фраз двойник не хранит
        # (мера, не слежка).
        self._rows: Dict[str, Dict[str, int]] = {}
        # Хвост последнего ответа (этап 278): слова со знаком «отв:»,
        # потолок TWIN_TAIL; пустой список — ответ был без смысловых
        # слов (мусор хвостом не становится). Переживает перезапуск
        # полем «tail» файла склада; старый файл без поля читается
        # пустым хвостом (эволюция формата, не слом — доучится живой
        # речью, как поле «nexts» субстрата этапа 276).
        self._tail: List[str] = []
        # СЕМЕЙСТВО ХВОСТОВ ПО ВИДАМ (этап 280, остаток № 4 ревизии
        # 78): {вид: хвост последнего ответа вида} — семя прохода
        # двойника СВОЕГО вида (знак конца несёт вид, узел начала
        # не смешивается с чужими). Родовой «tail» живёт отдельно —
        # контекст обучения модели себя после перезапуска.
        self._tails: Dict[str, List[str]] = {}
        # ГОЛОСА ВИДОВ (этап 289, шаг 4 столпа «Поглощение без
        # заминок»): {вид: карточка звучания} — знаки и строки
        # последнего ответа ВЕТВИ того же вида. Пишет только ветвь
        # (анти-самоэхо этапа 200 жив), применяет — поглощение
        # (twinvoice.apply ПОЗИЦИЯМИ к проходу двойника).
        self._voices: Dict[str, dict] = {}
        if self._path is not None:
            self._load()

    # ---- живой оборот ----

    def note(self, kind: str, matched: bool) -> None:
        """Учесть ответ вида: дословно двойник воспроизвёл или нет.

        Пустой вид не учится вовсе (мусор причин не размазывать);
        событие уже проверено кирпичиком note модуля (ответ
        со словами, вид не «прочее»).
        """
        if not kind:
            return
        row = self._rows.setdefault(kind, {"seqs": 0, "totals": 0})
        row["totals"] += 1
        if matched:
            row["seqs"] += 1
        self._save()

    # ---- честная мера ----

    def seqs(self, kind: str) -> int:
        """Сколько ответов вида двойник воспроизвёл дословно."""
        return self._rows.get(kind, {}).get("seqs", 0)

    def totals(self, kind: str) -> int:
        """Сколько ответов вида сверено с двойником."""
        return self._rows.get(kind, {}).get("totals", 0)

    def ready(self, kind: str) -> bool:
        """Готов ли вид отдать работу порождению (этап 277, шаг 3).

        Чистый предикат склада (детерминизм): дословных не меньше
        TWIN_MIN И доля не ниже TWIN_SHARE — пороги те же числа,
        что у поглощения порядка (absorb): повтор, не случайность.
        Пустой склад — ложь: свежая память отвечает прежними
        ветвями (первый оборот любой свежей памяти прежний).
        """
        from . import absorbtwin  # пороги — числа поведения (владелец)

        return (self.seqs(kind) >= absorbtwin.TWIN_MIN
                and self.seqs(kind) / max(1, self.totals(kind))
                >= absorbtwin.TWIN_SHARE)

    def taken(self) -> List[str]:
        """Виды, готовые отдать работу порождению (для статуса)."""
        return sorted(kind for kind in self._rows if self.ready(kind))

    def kinds(self) -> List[str]:
        """Виды с дословными воспроизведениями (для «статуса»)."""
        return sorted(kind for kind, row in self._rows.items()
                      if row.get("seqs", 0) > 0)

    def rows(self) -> Dict[str, Dict[str, int]]:
        """Копия счётчиков (для проверок)."""
        return {kind: dict(row) for kind, row in self._rows.items()}

    # ---- хвост последнего ответа (этап 278) и семейство по видам (280) ----

    def note_tail(self, kind: str, words: List[str]) -> None:
        """Запомнить хвост ответа ВИДА: слова со знаком «отв:».

        Валюта — та же, какой учится модель себя (ownmodel.done
        пишет marked = MARK + слово); знак обязателен: восстановленный
        хвост живёт в ИЗОЛИРОВАННОМ пространстве ответов, чистое
        слово здесь было бы подменой публичного. Потолок TWIN_TAIL
        срезает снизу (последние слова — хвост, а не голова).
        Этап 280: хвост пишется СВОЕМУ виду (семя прохода двойника —
        узел вида, не родовой) и родовым «tail» (контекст обучения
        модели себя после перезапуска); пустой вид — только родовой.
        """
        marked = [word for word in words
                  if word.startswith(ownmodel.OwnModel.MARK)]
        tail = marked[-_tail_cap():]
        self._tail = tail
        if kind:
            self._tails[kind] = list(tail)
        self._save()

    def tail(self, kind: str) -> List[str]:
        """Хвост ПОСЛЕДНЕГО ответа ВИДА копией (этап 280).

        Пустой список — вид ещё не отвечал (или ответ был без
        смысловых слов): честное «не помню», проход пойдёт от
        родового хвоста модели себя (фолбэк absorbtwin.note).
        """
        return list(self._tails.get(kind, []))

    def tail_words(self) -> List[str]:
        """Родовой хвост последнего ответа копией (пусто — «не помню»)."""
        return list(self._tail)

    # ---- голос вида (этап 289, шаг 4 столпа «Поглощение без заминок») ----

    def note_voice(self, kind: str, subject: str, voice: dict) -> None:
        """Запомнить карточку звучания ответа ВЕТВИ вида (этап 289).

        Карточку пишет только ВЕТВЬ (живой оборот до ownmodel.done
        или сразу после — источник всегда настоящий ответ ветви,
        НЕ поглощённый: эхо не может быть источником происхождения
        знаков, анти-самоэхо этапа 200). Пустой вид — не событие;
        пустая карточка (без знаков и разрезов) затирает прежнюю
        честно: ветвь зазвучала без знаков — голос молчит (голос
        — эхо последнего ответа, не история).
        ЭТАП 297 (копилка голоса по предметам; живая проба ДО кода —
        tools/probe297_before.py, сцена Е): карточка живёт КОРЗИНОЙ
        ПРЕДМЕТА (ключ «вид :: корень предмета вопроса»): перезапись
        жива только внутри предмета — смена предмета (мурена ->
        осётр) больше не стирает прежний голос вида (замер пробы:
        после осётра карточка несла только его слова, мурена=0).
        Пустой предмет (команды — ask пуст) пишется ключом вида,
        прежним поведением: однородные виды копилку не делят.
        """
        if not kind:
            return
        from . import twinvoice

        key = _voice_key(kind, subject)
        if twinvoice.carries_signs(voice):
            self._voices[key] = voice
        else:
            self._voices.pop(key, None)
        self._save()

    def voice(self, kind: str, subject: str = "") -> dict:
        """Карточка звучания вида копией (пустая — «не слышала»).

        Поглощение применяет её к НОВОМУ проходу ПОЗИЦИЯМИ:
        слово N — знак слова N, разрез после слова M — строка.
        Пустая карточка — честный голос «чистые слова» (сухость
        прежних этапов: ветвь не несла знаков, выдумывать нельзя).
        ЭТАП 297 (копилка): сперва карточка ПРЕДМЕТА (ключ
        «вид :: предмет»), потом — карточка вида (старый формат
        файла или однородный вид), потом — тишина: предмет без
        своей встречи честно молчит знаками, чужие не навешиваются.
        """
        card = self._voices.get(_voice_key(kind, subject))
        if card is None and subject:
            card = self._voices.get(kind)
        if card is None:
            card = {"signs": {}, "breaks": []}
        return dict(card)

    # ---- хранение ----

    def _save(self) -> None:
        """Сохраняет склад; тихая ошибка не роняет меру (ОЗУ жив).

        Формат (этап 280): {«kinds»: счётчики, «tail»: родовой хвост,
        «tails»: хвосты по видам} — старые форматы этапов 275–278
        читаются тоже (эволюция формата: счётчики узнаются по своим
        ключам «seqs»/«totals», хвосты видов без «tails» пусты).
        """
        if self._path is None:
            return
        try:
            files.write_text(
                self._path,
                json.dumps({"kinds": self._rows, "tail": self._tail,
                            "tails": self._tails,
                            "voices": self._voices},
                           ensure_ascii=False))
        except (OSError, ValueError):
            pass

    def _load(self) -> None:
        """Чтение файла склада: битый или чужой формат — пустой склад.

        Старый формат этапов 275–277 (плоский {вид: счётчики}) читается
        честно: вид «kinds» и хвост «tail» отсутствуют — счётчики
        узнаются по ключам строк. Хвост — список строк со знаком
        «отв:», потолок TWIN_TAIL (лишнее срезается).
        """
        raw = files.read_text(self._path)
        if not raw:
            return
        try:
            data = json.loads(raw)
        except ValueError:
            return
        if not isinstance(data, dict):
            return
        kinds = data.get("kinds") if "kinds" in data else data
        if isinstance(kinds, dict):
            for kind, row in kinds.items():
                if not isinstance(kind, str) or not isinstance(row, dict) \
                        or "seqs" in kind or "tail" in kind:
                    continue
                seqs, totals = row.get("seqs"), row.get("totals")
                if isinstance(seqs, int) and isinstance(totals, int) \
                        and not isinstance(seqs, bool) \
                        and not isinstance(totals, bool) \
                        and 0 <= seqs <= totals and totals >= 1:
                    self._rows[kind] = {"seqs": seqs, "totals": totals}
        tail = data.get("tail")
        if isinstance(tail, list):
            marked = [word for word in tail
                      if isinstance(word, str)
                      and word.startswith(ownmodel.OwnModel.MARK)]
            self._tail = marked[-_tail_cap():]
        # Хвосты по видам (этап 280): старый файл без «tails» читается
        # пустыми хвостами видов — доучатся живой речью (эволюция
        # формата, не слом; прецедент — «nexts» этапа 276).
        tails = data.get("tails")
        if isinstance(tails, dict):
            for kind, words in tails.items():
                if not isinstance(kind, str) or not isinstance(words, list):
                    continue
                marked = [word for word in words
                          if isinstance(word, str)
                          and word.startswith(ownmodel.OwnModel.MARK)]
                if marked:
                    self._tails[kind] = marked[-_tail_cap():]
        # Голоса видов (этап 289): карточка звучания — словарь
        # {signs: {позиция: {sign, word}}, breaks: [позиции]}; знак —
        # словарь с ФОРМОЙ слышанного слова (apply вешает его только
        # на слово той же формы; плоская строка — старый формат,
        # честный голос без формы). Чужой/битый формат — пустая
        # карточка (голос молчит, выдумки нет). Старый файл без
        # «voices» читается пустыми голосами — доучится живой
        # речью (эволюция формата, не слом).
        voices = data.get("voices")
        if isinstance(voices, dict):
            for kind, card in voices.items():
                if not isinstance(kind, str) or not isinstance(card, dict):
                    continue
                signs = card.get("signs")
                breaks = card.get("breaks")
                if not isinstance(signs, dict) or not isinstance(breaks, list):
                    continue
                clean_signs = {}
                for pos, one in signs.items():
                    # Ключ позиции — строка цифр (json хранит ключи
                    # строками): «0», «12». Чужое — срезается.
                    if not isinstance(pos, str) or not pos.isdigit():
                        continue
                    if isinstance(one, str) and len(one) == 1:
                        clean_signs[pos] = one  # старый формат
                        continue
                    if isinstance(one, dict) \
                            and isinstance(one.get("sign"), str) \
                            and len(one.get("sign", "")) == 1 \
                            and isinstance(one.get("word"), str):
                        clean_signs[pos] = {"sign": one["sign"],
                                            "word": one["word"]}
                clean_breaks = [pos for pos in breaks
                                if isinstance(pos, int)
                                and not isinstance(pos, bool)
                                and 0 <= pos < _voice_cap()]
                # ЭТАП 292 (склейка голоса чисел): карточка несёт
                # СКЛЕЙКИ {позиция: чанк} — форма живого чанка ветви
                # («0.282.0,» слова «0 282 0»); apply восстанавливает
                # чанк одним куском. Чужой/битый формат — склейки
                # срезаются (голос без склейки звучит словами по
                # одному — эволюция формата, не слом). Старый файл
                # без «glues» читается без склеек — доучится живой
                # речью.
                glues = card.get("glues")
                clean_glues = {}
                if isinstance(glues, dict):
                    for pos, chunk in glues.items():
                        if isinstance(pos, str) and pos.isdigit() \
                                and isinstance(chunk, str) and chunk:
                            clean_glues[pos] = chunk
                voice = {"signs": clean_signs, "breaks": clean_breaks}
                if clean_glues:
                    voice["glues"] = clean_glues
                if clean_signs or clean_breaks or clean_glues:
                    self._voices[kind] = voice


def _tail_cap() -> int:
    """Потолок слов хвоста — число поведения (absorbtwin.TWIN_TAIL).

    Число живёт у владельца поведения (absorbtwin), как пороги
    готовности: формат файла от него не зависит (лишнее срезается),
    а потолок окна — свойство ПРОХОДА, не хранения.
    """
    from . import absorbtwin

    return absorbtwin.TWIN_TAIL


def _voice_cap() -> int:
    """Потолок позиций карточки голоса (twinvoice._BREAK_CAP — один
    потолок на семью: и hear, и загрузка срезают одинаково)."""
    from . import twinvoice

    return twinvoice._BREAK_CAP


def _voice_key(kind: str, subject: str) -> str:
    """Ключ копилки голоса: «вид :: корень предмета» (этап 297).

    Предмет — КОРЕНЬ слова вопроса (морфология той же корзины, что
    у покорневой сверки twinwalk.rooted: «мурену» и «мурене» —
    один ключ «мурен»): форма падежа не расщепляет копилку.
    Разделитель «::» нормализация речи срезает — коллизий со
    словами видов нет (прецедент ключа глубины embedq3 этапа 293).
    Пустой предмет (команды — ask пуст) — ключ вида: однородные
    виды живут одной карточкой, прежним поведением этапа 289.
    """
    return kind + "::" + subject if subject else kind
