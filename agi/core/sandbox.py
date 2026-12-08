# -*- coding: utf-8 -*-
"""Песочница новичка: сама пишу кирпичик, сама проверяю, сама принимаю (этап 123, R18 — шаг 2).

Ступень R18 «Программирование: новые способности» (docs/Лестница
AGI.md, этаж 6 «Собственный код» — столп миссии: программирование —
ключ к всемогуществу, требование 9 цели). До этого этапа просьба
способности честно отвечала «не умею» и копила спрос (этап 122,
реестр не-умений). Теперь петля ЗАМЫКАЕТСЯ: спрос и вопрос рождают
кирпичик — система пишет НАСТОЯЩИЙ модуль по чертежу
(agi/core/blueprints.py), прогоняет на живом коде таблицу проверок
мастерской и только зелёным открывает дорогу в мышление. Рабочий
код (agi/) при этом не меняется: кирпичики живут в песочнице —
папке data/кирпичики, отдельно от программы.

Как проходит петля (все шаги — сама, без человека):

1. ПРОБЕЛ: просьба «считай римские числа» (спрос реестра) или вопрос
   «сколько будет XIV + VI» — способности нет;
2. ПИШУ: генератор собирает код по чертежу и пишет файл кирпичика
   (в ОЗУ-режиме проверок — исполняет код без файла);
3. ПРОВЕРЯЮ: таблица проверок чертежа прогоняется на живом модуле —
   каждая строка «функция, аргументы, ожидание»;
4. ПРИНИМАЮ: все зелёные — кирпичик монтируется в мышление, событие
   пишется в летопись роста («мой кирпичик»), не-умение снимается
   из реестра (resolve — реестр честен только про то, чего
   действительно нет); есть красная — кирпичик НЕ принимается,
   и ответ честно отказывается им пользоваться.

Правила честности песочницы:

- уверенность «уверен» — только при всех зелёных проверках, и их
  живое число называется в источнике: «мой новый кирпичик «римские
  числа», проверен 45 проверками»;
- монтируются только СВОИ файлы: первая строка кирпичика несёт
  маркер (blueprints.MARK) — случайный .py в папке кирпичиков
  не исполняется вовсе;
- проверки прогоняются заново при каждом запуске (лениво, в момент
  первого вопроса) — битый или испорченный файл не монтируется,
  а новая просьба переписывает его начисто (самовосстановление);
- файл переживает перезапуск, но монтаж ленивый: старт программы
  не тяжелеет ни на миг (скан папки — в момент первого вопроса);
- тема без чертежа («считай фрустум») песочницу не касается —
  прежний честный путь этапа 122: «не умею» + спрос в реестре;
- наученное пользователем главнее: уроки, правила и факты отвечают
  раньше (порядок мышления), кирпичик — вычислитель, а не замена
  памяти.

Кирпичики модуля (по методике: вход, выход, функция):

- Sandbox(path) — реестр песочницы: path=None — только ОЗУ (так
  работают проверки), иначе — папка data/кирпичики;
- make(blueprint, state) — вся петля: (модуль, зелёные проверки,
  новинка) / None (проверки красные);
- reply(phrase, state) — ответ мышления: (текст, причина,
  уверенность) / None (фраза не про кирпичики);
- mounted_count / subjects — сколько и каких способностей принято
  (для «статуса»).

Модуль — ветвь мышления (как cantdo): знает фразу, состояние
и чертежи; ни про консоль, ни про хранение путей он не знает.
"""
from __future__ import annotations

import types
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from . import blueprints, cantdo, sandboxload

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .blueprint import Blueprint
    from .state import AppState

# Что возвращает make: (модуль кирпичика, зелёные проверки, новинка).
# Новинка (fresh) — True, только если файл написан сейчас: событие
# летописи и снятие не-умения звучат один раз, не на каждом старте.
Crafted = Tuple[types.ModuleType, int, bool]


def _checks_word(count: int) -> str:
    """«Проверка» в творительном падеже после числа: 1 проверкой,
    2–4 проверками, 5+ проверок (смотри всё число: 21 проверкой)."""
    if count % 100 in (11, 12, 13, 14):
        return "проверками"
    if count % 10 == 1:
        return "проверкой"
    return "проверками"


class Sandbox:
    """Песочница новичка: кирпичики, которые система написала сама."""

    def __init__(self, path: Optional[PathLike] = None,
                 registry: Optional[PathLike] = None):
        """path=None — только ОЗУ (так работают проверки и «статус»):
        кирпичики исполняются без файлов и живут до конца запуска.
        Иначе — папка data/кирпичики: написанные файлы переживают
        перезапуск, монтаж ленивый (первый скан — в момент вопроса).
        registry — путь реестра синтезированных способностей
        (data/synthesis.json, этап 156): только песочница состояния
        получает его (чужие песочницы проверок изолированы от чужого
        опыта); None — восстановление синтеза не зовётся вовсе.
        """
        self._path = Path(path) if path is not None else None
        self._registry = Path(registry) if registry is not None else None
        self._mounted: Dict[str, Tuple[types.ModuleType, int]] = {}
        self._scanned = False

    def make(self, blueprint: "Blueprint",
             state: Optional["AppState"] = None) -> Optional[Crafted]:
        """Вся петля: пишу, проверяю, принимаю. (модуль, зелёные,
        новинка) / None.

        Уже принято — возвращается сразу (новинка False). Файл есть
        и проверки зелёные — монтируется из файла без перезаписи
        (способность пережила перезапуск). Файла нет или проверки
        красные — код пишется по чертежу заново и проверяется:
        зелёные — принятие (летопись роста + снятие не-умения,
        если state передан), красные — честный None. Неудача записи
        и чужие ошибки не роняют программу: песочница молчит,
        мышление идёт дальше по порядку.
        """
        if blueprint.subject in self._mounted:
            module, green = self._mounted[blueprint.subject]
            return module, green, False
        made = self._from_file(blueprint)
        fresh = made is None
        if fresh:
            made = self._write_and_load(blueprint)
        if made is None:
            return None
        module, green = made
        self._mounted[blueprint.subject] = (module, green)
        if fresh and state is not None:
            # Принятие в себя — событие роста и честный реестр:
            # новинка пишется один раз, не-умение снимается (все
            # псевдонимы — просят одну и ту же способность).
            state.bio.note("мой кирпичик", "«{}» — написала кирпичик "
                           "сама (проверки зелёные: {} из {})".format(
                               blueprint.subject, green,
                               len(blueprint.checks)))
            # Этап 139 (ступень R20 — шаг 1: мера петли): замкнутый
            # оборот «спрос → кирпичик» пишется в журнал живых петель
            # (возраст — от первого известного спроса до принятия,
            # моими часами; все точки принятия — здесь и врождённые
            # чертежи, и чертежи из знания — countlearn зовёт этот
            # же кирпичик).
            state.loopmeter.spun_skill(blueprint.subject,
                                       blueprint.aliases)
            for alias in blueprint.aliases:
                state.cantdo.resolve(alias)
            # Этап 138 (петля R19 — третья правка): принятый кирпичик —
            # знание БЕЗ факта: фразы проб новой способности теперь
            # отвечаются, а версии памяти не растут. Слова предмета
            # и примера копятся в свежести до ближайшего закрытия зон —
            # зоны-пробы («сколько будет xiv + vi») закроются им, как
            # закрывал полный прогон.
            for word in "{} {}".format(
                    blueprint.subject, getattr(blueprint, "example", "")
                    or "").split():
                state.fresh.learn(word)
        return module, green, fresh

    def reply(self, phrase: str,
              state: "AppState") -> Optional[Tuple[str, str, str]]:
        """Ответ мышления: (текст, причина, уверенность) / None.

        None — фраза не про кирпичики (мышление идёт дальше: cantdo
        честно скажет «не умею» о темах без чертежей). Иначе три пути:
        1) вопрос-вычисление принятого кирпичика («сколько будет
        XIV + VI» — вычисляет с источником «мой новый кирпичик,
        проверен N проверками»; текстовые кирпичики этапа 127 узнают
        просьбу своего способа — «напиши заглавными мир»); 2) фраза,
        которую узнаёт несмонтированный чертёж, — петля проходит
        ЦЕЛИКОМ сейчас и отвечает только что принятым кирпичиком;
        3) просьба способности с чертежом («считай римские числа»)
        — петля проходит сейчас, ответ честно рассказывает, что
        способности не было и она написана самой.
        """
        self._ensure()
        # 1. Принятые кирпичики: фраза их предмета.
        for subject, (module, green) in list(self._mounted.items()):
            found = self._phrase(module, phrase)
            if found is None:
                continue
            return (self._answer(module, subject, green, found),
                    self._reason(subject, green), "уверен")
        # 2. Проба чертежей: фраза, которую чертёж узнаёт сам.
        for blueprint in blueprints.ALL:
            if blueprint.subject in self._mounted:
                continue
            probe = self._probe(blueprint)
            if probe is None:
                continue
            found = self._phrase(probe, phrase)
            if found is None:
                continue
            made = self.make(blueprint, state)
            if made is None:
                return self._refused(blueprint)
            module, green, _fresh = made
            return ("Такой способности у меня не было — написала "
                    "кирпичик сама: «{}», проверки зелёные: {} из {}. "
                    "{}".format(blueprint.subject, green,
                                len(blueprint.checks),
                                self._answer(module, blueprint.subject,
                                             green, found)),
                    self._reason(blueprint.subject, green), "уверен")
        # 3. Просьба способности, у которой есть чертёж.
        subject = cantdo.ask_subject(phrase)
        blueprint = blueprints.find(subject) if subject else None
        if blueprint is None:
            return None
        made = self.make(blueprint, state)
        if made is None:
            return self._refused(blueprint)
        module, green, fresh = made
        if fresh:
            text = ("Такой способности у меня не было — и я написала "
                    "её сама: кирпичик «{}», проверки зелёные: {} из {}. "
                    "Теперь спросите «{}» — вычислю своим кирпичиком."
                    .format(blueprint.subject, green,
                            len(blueprint.checks),
                            self._example(blueprint)))
        else:
            text = ("«{}» — моя способность: кирпичик я написала сама, "
                    "проверки зелёные ({} из {}). Спросите «{}» — "
                    "вычислю.".format(blueprint.subject, green,
                                      len(blueprint.checks),
                                      self._example(blueprint)))
        return text, self._reason(blueprint.subject, green), "уверен"

    def unmake(self, subject: str) -> bool:
        """Снимает способность: размонтирует и удаляет файл. True / False.

        Этап 160 (переучивание синтеза): путь «назад» — смонтированный
        кирпичик снимается, файл в data/кирпичики удаляется, следующий
        make пишет заново. Неснятый предмет и врождённые чертежи —
        честный False (код системы — константа, не опыт); чужие ошибки
        удаления не роняют снятие.
        """
        self._ensure()
        if subject not in self._mounted:
            return False
        if blueprints.find(subject) is not None:
            return False  # врождённый чертёж — не снимается
        del self._mounted[subject]
        if self._path is not None:
            try:
                (self._path / (subject.replace(" ", "_") + ".py")).unlink(
                    missing_ok=True)
            except OSError:
                pass  # файл мог пропасть — снятие честно состоялось
        return True

    def mounted_count(self) -> int:
        """Сколько способностей принято (скан папки — лениво)."""
        self._ensure()
        return len(self._mounted)

    def subjects(self) -> List[str]:
        """Предметы принятых кирпичиков (в порядке принятия)."""
        self._ensure()
        return list(self._mounted)

    def registry_path(self):
        """Путь реестра синтезированных способностей / None (этап 156).

        Реестр есть только у песочницы состояния; ОЗУ-песочница
        (проверки, «статус») возвращает None — её способности живут
        встречей и чужой опыт не трогают.
        """
        return self._registry

    def program_of(self, subject: str) -> Optional[Tuple[str, ...]]:
        """Программа синтезированного кирпичика: базовые имена / None.

        Бутстрап синтеза (этап 158): способность, найденная поиском
        из примеров, становится КИРПИЧЕМ нового поиска — мышлению
        нужен её рецепт. Только синтезированные модули несут PROGRAM
        (кортеж имён врождённых кирпичей, build пишет программу
        развёрнутой); у врождённых чертежей программы нет — None.
        """
        self._ensure()
        mounted = self._mounted.get(subject)
        if mounted is None:
            return None
        program = getattr(mounted[0], "PROGRAM", None)
        return tuple(program) if program else None

    def _reason(self, subject: str, green: int) -> str:
        """Источник ответа кирпичика: живое число зелёных проверок."""
        return "мой новый кирпичик «{}», проверен {} {}".format(
            subject, green, _checks_word(green))

    @staticmethod
    def _phrase(module: types.ModuleType,
                phrase: str) -> Optional[Tuple[str, str, str]]:
        """Фраза глазами кирпичика: (вид, разбор, текст ответа) / None.

        Три протокола семейств кирпичиков (этап 129: каталог вырос
        до третьего семейства — счёт, у каждого свой честный разбор):
        - числа (римские, позиционные): expression(phrase) ->
          (a, op, b), ответ render(a, op, b) с переводом сторон;
        - текст (регистр, переворот): ask(phrase) -> предмет-строка,
          ответ render(предмет) с преобразованием рядом;
        - составная просьба (шифр Цезаря — этап 128: предмет + число
          способа; подсчёт — этап 129: носитель счёта + фраза-носитель
          + предмет): ask(phrase) -> кортеж значений, ответ
          render(*кортеж) — состав кортежа свой у каждого семейства,
          песочница честно передаёт его целиком.
        None — фраза не про этот предмет: кирпичик не перехватывает
        чужие просьбы и вопросы (изоляция семейств).
        """
        if hasattr(module, "expression"):
            found = module.expression(phrase)
            if found is None:
                return None
            a, op, b = found
            return ("число", found, module.render(a, op, b))
        subject = module.ask(phrase)
        if subject is None:
            return None
        if isinstance(subject, tuple):
            # Составная просьба: кортеж значений идёт в render
            # целиком — состав у семейства свой (этап 129: обобщение
            # протокола этапа 128 с двух значений на любую длину).
            return ("текст", subject, module.render(*subject))
        return ("текст", subject, module.render(subject))

    @staticmethod
    def _answer(module: types.ModuleType, subject: str, green: int,
                found: Tuple[str, str, str]) -> str:
        """Текст ответа кирпичика по виду фразы (число / текст).

        Числа честно показывают перевод сторон («XIV это 14, VI
        это 6 — …»), текст — преобразование рядом («Мир заглавными —
        МИР»); заголовок называет кирпичик и живое число проверок.
        """
        kind, _parsed, rendered = found
        if kind == "число":
            return "Мой кирпичик «{}» вычислил: {}".format(
                subject, rendered)
        return rendered

    @staticmethod
    def _example(blueprint: "Blueprint") -> str:
        """Предметный пример-подсказка после принятия кирпичика.

        Этап 124 (каталог растёт): «Теперь спросите …» — пример
        ОБЯЗАН быть про предмет чертежа (римским — «сколько будет
        XIV + VI», двоичным — «переведи из двоичной 101»), иначе
        подсказка двоичной способности зовёт спросить римские —
        подсказка лжёт. Пример — данные чертежа (пример вопроса,
        который кирпичик узнает): у римского и двоичного задан
        в модуле чертежа константой EXAMPLE.
        """
        return getattr(blueprint, "example", "") or "сколько будет XIV + VI"

    def _refused(self, blueprint: "Blueprint") -> Tuple[str, str, str]:
        """Честный отказ: проверки не зелёные — не принимаю."""
        return ("Я попыталась написать кирпичик «{}» сама, но мои "
                "проверки на нём не стали зелёными — не принимаю его "
                "в себя: способность с красными проверками была бы "
                "выдумкой о себе.".format(blueprint.subject),
                "мой кирпичик «{}» не прошёл проверки".format(
                    blueprint.subject),
                "не уверен")

    def _write_and_load(self, blueprint: "Blueprint"
                        ) -> Optional[Tuple[types.ModuleType, int]]:
        """Пишет код по чертежу и грузит: (модуль, зелёные) / None."""
        source = blueprint.code
        if self._path is not None:
            path = self._path / blueprints.file_name(blueprint)
            if not files.write_text(path, source):
                return None
            module = sandboxload.import_from(path, blueprint.subject)
        else:
            module = self._execute(source, blueprint.subject)
        if module is None:
            return None
        green, _total = self._verify(module, blueprint)
        if green < len(blueprint.checks):
            return None
        return module, green

    def _from_file(self, blueprint: "Blueprint"
                   ) -> Optional[Tuple[types.ModuleType, int]]:
        """Монтирует из существующего файла: (модуль, зелёные) / None.

        Файла нет, битый, чужой (без маркера) или красные проверки —
        None (петля пойдёт писать заново). Так способность переживает
        перезапуск, а испорченный файл самовосстанавливается.
        """
        if self._path is None:
            return None
        path = self._path / blueprints.file_name(blueprint)
        if not path.exists() or not sandboxload.marked(path):
            return None
        module = sandboxload.import_from(path, blueprint.subject)
        if module is None:
            return None
        green, _total = self._verify(module, blueprint)
        if green < len(blueprint.checks):
            return None
        return module, green

    def _ensure(self) -> None:
        """Ленивый скан папки кирпичиков (один раз на запуск) + реестр синтеза.

        Каждый файл с маркером исполняется, предмет ищется в каталоге
        чертежей, проверки прогоняются заново (иммунная система).
        После скана — восстановление синтезированных способностей
        (restore_synthesized): папки может не быть, а реестр есть.
        """
        if self._scanned:
            return
        self._scanned = True
        if self._path is not None:
            folder = self._path
            try:
                names = sorted(one.name for one in folder.glob("*.py"))
            except OSError:
                names = []
            for name in names:
                path = folder / name
                if not sandboxload.marked(path):
                    continue
                module = sandboxload.import_from(path, name)
                subject = getattr(module, "SUBJECT", None) if module else None
                blueprint = blueprints.find(subject) if subject else None
                if blueprint is None or \
                        blueprint.subject in self._mounted:
                    continue
                green, _total = self._verify(module, blueprint)
                if green == len(blueprint.checks):
                    self._mounted[blueprint.subject] = (module, green)
        self.restore_synthesized()

    def restore_synthesized(self) -> None:
        """Монтирует синтезированные способности из реестра (этап 156).

        Реестр data/synthesis.json хранит программы, найденные поиском
        из примеров (synthesis.restore пересобирает чертёж и монтирует
        тем же make — без state: восстановление не событие роста).
        Зовётся ТОЛЬКО песочницей состояния (registry передан в
        конструкторе): чужие песочницы проверок изолированы от чужого
        реестра (находка отладки этапа 156: глобальный путь протекал
        в изолированные проверки).
        """
        from . import synthesis  # лениво: sandbox не знает о синтезе

        if self._registry is not None:
            synthesis.restore(self, self._registry)

    def _verify(self, module: types.ModuleType,
                blueprint: "Blueprint") -> Tuple[int, int]:
        """Прогоняет таблицу проверок на живом модуле: (зелёные, все)."""
        green = 0
        for name, args, expected in blueprint.checks:
            try:
                got = getattr(module, name)(*args)
            except Exception:  # ошибка кирпичика — красная проверка
                break
            if got == expected:
                green += 1
            else:
                break
        return green, len(blueprint.checks)

    def _probe(self, blueprint: "Blueprint") -> Optional[types.ModuleType]:
        """Пробный модуль чертежа (только разобрать фразу, без файла).

        Этап 137 (петля R19 — вторая правка по своим часам): кэш
        переехал В ЧЕРТЁЖ (blueprint.probe) — один compile на процесс.
        Часы нашли: код чертежа неизменен после рождения, а каждая
        новая встреча (новое состояние) и каждая проверка мастерской
        заново исполняли все чертежи — ветвь «команда» стала самым
        долгим местом ответа. Локальный кэш песочницы честно помогал
        одной встрече, но умирал вместе с ней; чертёж живёт один
        на процесс — теперь и проба одна на процесс. Тонкая обёртка
        оставлена для будущих нужд песочницы (проба с её контекстом).
        """
        return blueprint.probe()

    # Загрузка кирпичиков (исполнение, импорт, маркер) живёт в
    # sandboxload (гигиена этапа 158: потолок строк методики);
    # тонкая обёртка оставлена старым вызовам мастерской (этап 137
    # зовёт Sandbox._execute(box, код, имя) — прежняя сигнатура).
    def _execute(self, source: str,
                 name: str) -> Optional[types.ModuleType]:
        """Исполняет код в новый модуль (ОЗУ, без файла)."""
        return sandboxload.execute(source, name)


def reply(phrase: str, state: "AppState") -> Optional[Tuple[str, str, str]]:
    """Ответ новых способностей: (текст, причина, уверенность) / None.

    Тонкая обёртка над песочницей состояния — по прецеденту всех
    ветвей мышления (cantdo.reply, gameplay.reply): мышление зовёт
    одно имя, а данные живут в AppState (state.sandbox).
    """
    return state.sandbox.reply(phrase, state)
