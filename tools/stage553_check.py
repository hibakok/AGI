# -*- coding: utf-8 -*-
"""Проверки этапа 553 — БАШНЯ УМА СЛЫШИТ РОЛИ, ЗНАЕТ ФАКТЫ И ГОВОРИТ (agi/mind/deep.py, mind.py,
voice.py; agi/core/apprentice.py mind_propose, grounding.py fact_text/pairs, school.py; agi/console/repl.py).

Что доказывает (только ОЗУ; мелкая Башня SMALL, слова звучат кусками — слияния выучены, как в живом уме):
1. Роли в потоке: слух ставит знак роли перед каждым предложением (человек, Агни, файл);
   контроль: roles=False — знаков нет. Прогноз предмета знак ролью не выдаёт.
2. Роль различает говорящих: два вопроса, два ответа без чередования — по предыдущему слову не
   угадать; после знака роли Башня ждёт слова говорящего. Контроль: поток без знаков — после
   вопроса следующий набор случаен.
3. Школа с фактами и голос: урок вмещается в окно (урок 526); после школьных пар со случайными
   (незапоминающими) фактами speak после заземления называет факт о спросённом — виденные и
   НЕВИДАННЫЕ предметы; контроль: без факта — не называет; молодая и без ролей — молчит.
4. Голос в обороте (apprentice.mind_propose): заземлённый ответ ума с фактом памяти; эхо
   фразы — не голос; без ума — None; анти-самоэхо: при голосе мозга урок ума — ответ учителя.
5. Запись/чтение переносят знаки ролей; «статус» показывает голоса Башни ума.
Запуск: python3 tools/stage553_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core import apprentice, grounding                      # noqa: E402
from agi.mind import text as mind_text                          # noqa: E402
from agi.mind import voice as mind_voice                       # noqa: E402
from agi.mind.deep import AGENT_ROLE, FILE_ROLE, ROLES, USER_ROLE, Deep   # noqa: E402
from agi.mind.hmind import USER                                 # noqa: E402
from agi.mind.lexicon import Lexicon                            # noqa: E402
from agi.mind.mind import AGENT, FILE, Mind                     # noqa: E402
from agi.stream.transformer.config import TOWER_TINY, TowerConfig   # noqa: E402

SMALL = TowerConfig(d=32, dff=64, layers=2, heads=2, ctx=64, warmup=10)
SPEAKER_STEPS = 600     # шагов учёбы на потоке ролей
VOICE_STEPS = 6000      # школьных уроков (каждый — синхронный шаг окном урока; как copy_task этапа 550)
DISTRACTORS = 0       # чужих фактов в файле урока рядом с фактом о спросённом (0 — рецепт copy_task этапа 550)
COPY = TowerConfig(d=64, dff=128, layers=2, heads=4, ctx=48, warmup=20)   # рецепт копирования этапа 550 (d64); слова — один кусок, окно 48 вмещает урок и голос (урок 526)
FAILED = []
PASSED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASSED if ok else FAILED).append(name)
    return ok


def _names(deep, rows) -> list:
    return [deep.names[r] for r in rows]


def train(deep, feed, steps: int) -> None:
    """Кормить и учить, пока Башня не сделает steps шагов (повтор исчерпан — корм снова)."""
    while deep.steps < steps:
        feed()
        deep.learn(4.0)


def _syllables(rng, count: int) -> list:
    """Случайные слова из трёх букв (согласный, гласный, согласный) — предметы и ответы школьных пар."""
    vowels, consonants = "аоиеуы", "вкртсмнлпжз"
    out = []
    while len(out) < count:
        word = rng.choice(consonants) + rng.choice(vowels) + rng.choice(consonants)
        if word not in out:
            out.append(word)
    return out


def _teach_words(deep, words) -> None:
    """Слияния кусков из услышанных слов — кругами «услышать -> выучить», как живой ум:
    частые слова звучат одним куском с границей внутри, а не буквами."""
    for _ in range(30):
        for word in words:
            for _ in range(10):                  # 300 встреч: выше порога слияния, слово — один кусок
                deep.speller.hear(word)
        deep.speller.learn()


class Facts:
    """Память фактов проверки: items() — ключи фактов; версия меняется при добавлении."""

    def __init__(self, items) -> None:
        self._items = list(items)
        self.version = 1

    def items(self) -> list:
        return list(self._items)


def check_roles() -> None:
    """1: знак роли перед каждым предложением потока; контроль roles=False."""
    mind = Mind()
    mind.deep = Deep(mind.lex, TOWER_TINY)
    mind.hear("привет. как дела?", USER)
    mind.hear("привет. хорошо", AGENT)
    mind.hear("кит живёт в океане.", FILE)
    names = _names(mind.deep, mind.deep.ring)
    check("знак человека стоит перед каждым предложением человека",
          names[0] == USER_ROLE and names.count(USER_ROLE) == 2, str(names[:3]))
    check("знак Агни стоит сразу после вопроса человека",
          names.count(AGENT_ROLE) == 2 and names[names.index(AGENT_ROLE) - 1] == "e:." and names[names.index(AGENT_ROLE) - 2] == "e:?")
    check("знак файла перед фразой файла", names.count(FILE_ROLE) == 1)
    forecast = mind.deep.forecast(mind.deep.tail(6), 5)
    lex_names = [mind.lex.name(i) for i in range(len(mind.lex))]
    check("прогноз предмета знак ролью не выдаёт и в словарь ума её не пишет",
          bool(forecast) and all(mind.lex.name(item) not in ROLES for item, _p in forecast)
          and not any(n.startswith("r:") for n in lex_names),
          str([(mind.lex.name(i), round(p, 2)) for i, p in forecast]))
    old = Mind()
    old.deep = Deep(old.lex, TOWER_TINY, roles=False)
    old.hear("привет. как дела?", USER)
    old_names = _names(old.deep, old.deep.ring)
    check("контроль: roles=False — поток без знаков", bool(old_names) and not set(old_names) & set(ROLES))


def _score(deep, context, word: str) -> float:
    """Вероятность слова (произведение вероятностей его строк) после строк context."""
    rows = deep._rows_of([deep.lex.id("w:" + word)], False)
    rows = [row for row in rows if deep.names[row] != "b:\u2581"]   # голая граница у всех слов одна
    context = list(context)
    p = 1.0
    for row in rows:
        each = deep.engine().probs_last(array("q", context))
        p *= each[row]
        context.append(row)
    return p


def check_speakers() -> None:
    """2: по знаку роли Башня различает, кто говорит (два вопроса, два ответа — без чередования:
    по предыдущему слову не угадать). Контроль: поток без знаков — после вопроса набор случаен."""
    rng = random.Random(553)
    human, agent = ("а", "в"), ("б", "г")

    def fresh(roles: bool) -> Deep:
        deep = Deep(Lexicon(), SMALL, roles=roles)
        _teach_words(deep, human + agent)      # частые слова — один кусок с границей внутри, как в живом уме
        return deep

    def feed(deep, roles: bool) -> None:
        for _ in range(6):
            turn = [rng.choice(human), rng.choice(human), rng.choice(agent), rng.choice(agent)]
            for k, word in enumerate(turn):
                if roles:
                    deep.role(USER_ROLE if k < 2 else AGENT_ROLE)
                deep.push(deep.lex.id("w:" + word))

    def human_share(deep, context) -> float:
        mine = sum(_score(deep, context, w) for w in human)
        return mine / max(1e-12, mine + sum(_score(deep, context, w) for w in agent))

    deep = fresh(True)
    train(deep, lambda: feed(deep, True), SPEAKER_STEPS)
    after_human = human_share(deep, [deep._row(USER_ROLE, False)])
    after_agent = human_share(deep, [deep._row(AGENT_ROLE, False)])
    check("после знака человека Башня ждёт слова человека, после знака Агни — слова Агни",
          after_human >= 0.8 and after_agent <= 0.2,
          "доля набора человека: {:.2f} и {:.2f}".format(after_human, after_agent))
    bare = fresh(False)
    train(bare, lambda: feed(bare, False), SPEAKER_STEPS)
    after_question = human_share(bare, bare._rows_of([bare.lex.id("w:а")], False))
    after_answer = human_share(bare, bare._rows_of([bare.lex.id("w:б")], False))
    check("контроль: без знаков роли Башня не различает, чьё слово было последним",
          abs(after_question - after_answer) < 0.3, "доля набора человека после вопроса {:.2f}, после ответа {:.2f}".format(
              after_question, after_answer))


def check_voice() -> None:
    """3: школа со случайными фактами (целые слова) -> голос копирует факт из заземления; контроли;
    словами из кусков — замер (порог — этап 555, tools/stage555_check.py)."""
    rng = random.Random(5531)
    subjects, objects = _syllables(rng, 18), _syllables(rng, 12)   # масштаб copy_task этапа 550 (пары видны ~28 раз)
    mind = Mind()
    deep = Deep(mind.lex, COPY, pieces=False)   # целые слова — доказательство конвейера «урок -> голос» (как copy_task 550)

    def pair(subject: str) -> str:
        return "{} это {}".format(subject, rng.choice(objects))

    def file_text(fact: str) -> str:
        return ". ".join([fact] + [pair(s) for s in rng.sample(subjects, DISTRACTORS)])

    lesson_rows = deep.lesson([(FILE_ROLE, file_text(pair("вока")))], "что такое вока?", pair("вока"))
    check("окно Башни вмещает урок с заземлением (урок 526)", lesson_rows <= COPY.ctx,
          "строк урока {}, окно {}".format(lesson_rows, COPY.ctx))
    while deep.steps < VOICE_STEPS:
        for _ in range(24):
            subject = rng.choice(subjects)
            fact = pair(subject)
            # 30 % уроков без факта — контраст учит, что файл информативен (рецепт копирования, этап 550)
            deep.lesson([(FILE_ROLE, file_text(fact))] if rng.random() < 0.7 else [], "что такое " + subject + "?", fact)
    sample = []

    def ask(question: str, ground) -> tuple:
        mind.hear(question, USER)
        said = deep.speak([(FILE_ROLE, ground)] if ground else [])
        mind.hear(" ".join(said[0]) if said else "не знаю", AGENT)   # оборот завершён — как в живом диалоге
        return said

    def hit(question: str, fact: str, ground) -> bool:
        said = ask(question, ground)
        sample.append((question, said))
        return bool(said) and said[2] and fact.split()[2] in said[0]   # объект факта назван, оборот завершён

    seen = [(s, pair(s)) for s in rng.sample(subjects, 8)]
    seen_hits = sum(hit("что такое " + s + "?", f, file_text(f)) for s, f in seen)
    print("    замер (не порог): виденные пары — объект назван {} из {}; шагов {}; скажем {}".format(
        seen_hits, len(seen), deep.steps, sample[:2]))
    fresh = [s for s in _syllables(random.Random(7), 12) if s not in subjects and s not in objects][:5]
    unseen = [(s, pair(s)) for s in fresh]
    unseen_hits = sum(hit("что такое " + s + "?", f, file_text(f)) for s, f in unseen)
    check("НЕВИДАННЫЕ предметы: голос называет объект факта из заземления (копирование, как в 550)",
          unseen_hits >= 3, "{} из {}; скажем {}".format(unseen_hits, len(unseen), sample[8:10]))
    blind = sum(hit("что такое " + s + "?", f, None) for s, f in unseen)
    check("контроль: без факта в заземлении голос факт не называет", blind <= 1,
          "{} из {}; скажем {}".format(blind, len(unseen), sample[13:15]))
    young = Deep(Lexicon(), SMALL)
    young.lesson([(FILE_ROLE, "вока это рупа")], "что такое вока?", "вока это рупа")
    check("контроль: молодая Башня (разгон не пройден) молчит", young.speak([(FILE_ROLE, "вока это рупа")]) is None,
          "шагов {}".format(young.steps))
    check("контроль: roles=False — голоса нет", Deep(Lexicon(), SMALL, roles=False).speak([]) is None)
    pieces = _copy_with_pieces(subjects, objects)
    print("    замер (порог — tools/stage555_check.py): копирование словами ИЗ КУСКОВ (d64, {} уроков, "
          "слияния выучены, граница внутри куска — этап 555): виденные {}/8, невиданные {}/5".format(
              VOICE_STEPS, pieces[0], pieces[1]))


def _copy_with_pieces(subjects, objects) -> tuple:
    """Замер тем же опытом со словами из кусков: (верно виденных из 8, верно невиданных из 5)."""
    rng = random.Random(5531)
    mind = Mind()
    deep = Deep(mind.lex, COPY)
    _teach_words(deep, subjects + objects + ["это", "что", "такое"])

    def pair(subject: str) -> str:
        return "{} это {}".format(subject, rng.choice(objects))

    def file_text(fact: str) -> str:
        return ". ".join([fact] + [pair(s) for s in rng.sample(subjects, DISTRACTORS)])

    while deep.steps < VOICE_STEPS:
        for _ in range(24):
            subject = rng.choice(subjects)
            fact = pair(subject)
            deep.lesson([(FILE_ROLE, file_text(fact))] if rng.random() < 0.7 else [], "что такое " + subject + "?", fact)

    def hit(question: str, fact: str, ground) -> bool:
        mind.hear(question, USER)
        said = deep.speak([(FILE_ROLE, ground)] if ground else [])
        return bool(said) and said[2] and fact.split()[2] in said[0]

    seen = [(s, pair(s)) for s in rng.sample(subjects, 8)]
    fresh = [s for s in _syllables(random.Random(11), 12) if s not in subjects and s not in objects][:5]
    return (sum(hit("что такое " + s + "?", f, file_text(f)) for s, f in seen),
            sum(hit("что такое " + s + "?", f, file_text(f)) for s, f in [(s, pair(s)) for s in fresh]))


def check_turn() -> None:
    """4: голос в обороте (apprentice.mind_propose) и анти-самоэхо (mind_voice)."""
    mind = Mind()
    mind.deep = Deep(mind.lex, COPY, pieces=False)
    state = type("State", (), {"memory": Facts([("ворона это птица", "птица")]), "mind": mind})()
    fact = grounding.fact_text("ворона это?", state)
    check("факты памяти — строкой для школьной пары ума", fact == "ворона это птица", fact)
    pairs = grounding.pairs("ворона это?", state)
    check("заземление парами «знак роли, текст»", pairs == [(FILE_ROLE, "ворона это птица")], str(pairs))

    def feed() -> None:
        for _ in range(20):
            mind.lesson("что такое ворона?", "ворона это птица", fact)

    train(mind.deep, feed, 300)
    mind.hear("что такое ворона?", USER)
    before = mind.deep.steps
    check("живой шаг оборота: окно «факты, вопрос, ответ» шагается синхронно",
          mind.practise(fact, "ворона это птица") and mind.deep.steps == before + 1,
          "шагов {} -> {}".format(before, mind.deep.steps))
    real = mind.deep.speak
    seen_ground = []
    mind.deep.speak = lambda ground: (seen_ground.append(list(ground)) or (["ворона", "это", "птица"], [0.9, 0.9, 0.9], True))   # подмена: голос говорит факт
    check("голос Башни ума становится предложением (этап 562: ПОСЛЕ учителя)", apprentice.mind_propose("что такое ворона?", state) ==
          (["ворона", "это", "птица"], [0.9, 0.9, 0.9], True))
    check("эхо фразы человека — не голос", apprentice.mind_propose("ворона это птица", state) is None)
    mind.deep.speak = lambda ground: (["ракета", "летит", "в космос"], [0.9, 0.9, 0.9], True)   # мимо знания о теме
    check("этап 562: ответ мимо знания ядра о теме — голос (судит исход оборота, а не согласие ядра; этап 550 запрещал)",
          apprentice.mind_propose("что такое ворона?", state) == (["ракета", "летит", "в космос"], [0.9, 0.9, 0.9], True))
    mind.deep.speak = lambda ground: (["…"], [0.9], True)   # ни одного слова — только знак (этап 562: структурный фильтр)
    check("ответ без единого слова — не голос", apprentice.mind_propose("что такое ворона?", state) is None)
    check("состояние без ума — голоса нет", apprentice.mind_propose("что такое ворона?", type("S", (), {})()) is None)
    mind.deep.speak = real
    check("настоящая Башня ума отвечает словами (качество модели меряет check_voice)",
          bool(real([(FILE_ROLE, fact)])) and real([(FILE_ROLE, fact)])[2], str(real([(FILE_ROLE, fact)])))

    heard = []
    state.mind.hear = lambda text, role=None: heard.append(text)
    state.mind_fixed = "ответ учителя"
    mind_voice.first("что такое ворона?", "голос мозга", "башня", state)
    mind_voice.lesson_of("голос мозга", state)
    check("при голосе мозга урок ума — ответ учителя, не свой голос", heard == ["ответ учителя"], str(heard))
    del state.mind_fixed
    heard.clear()
    mind_voice.first("что такое ворона?", "ответ учителя", "учитель", state)
    mind_voice.lesson_of("ответ учителя", state)
    check("без голоса мозга урок ума — показанный ответ, как прежде", heard == ["ответ учителя"], str(heard))


def check_store() -> None:
    """5: запись/чтение переносят знаки ролей; «статус» показывает голоса Башни ума."""
    mind = Mind()
    mind.deep = Deep(mind.lex, TOWER_TINY)
    mind.hear("привет.", USER)
    mind.lesson("кит это?", "кит это зверь", "кит это зверь")
    deep = mind.deep
    copy = Deep(mind.lex, TOWER_TINY)
    loaded = copy.load_bytes(deep.to_bytes())
    same = loaded and set(ROLES) <= set(copy.names) and copy.ring == deep.ring
    check("запись и чтение переносят знаки ролей и кольцо", same, "строк {}".format(len(copy.names)))
    check("школьная пара идёт в буфер глубины, а не в контекст живого диалога",
          len(deep.buf) > len(deep.recent) and FILE_ROLE not in _names(deep, deep.recent),
          "буфер {}, контекст {}".format(len(deep.buf), len(deep.recent)))
    status = mind.status()
    check("«статус» показывает голоса Башни ума", "голосов башни ума" in status, str(status.get("голосов башни ума")))


def run_all() -> None:
    """Все проверки этапа 553."""
    random.seed(553)
    check_roles()
    check_speakers()
    check_voice()
    check_turn()
    check_store()
    print("stage553: проверок {}, провалов {}".format(len(PASSED) + len(FAILED), len(FAILED)))
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
