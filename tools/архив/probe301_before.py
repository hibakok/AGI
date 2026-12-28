# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА 301 ДО КОДА — «ФОРМА СЛОВА В КЛЮЧАХ»: три корня одного семейства.

Столп «Поглощение без заминок», кандидаты плана 11: «многословный
класс определений» (граница формы, названная ревизиями 97–98) и
остаток № 3 ревизии 98 (классовое родство ОДНОСЛОВНОЕ). Разведка
добавила третий корень того же семейства — ФОРМА СЛОВА В КЛЮЧАХ
ВОПРОСНОГО ШВА: запись и чтение ключа разными падежами предмета.

Сценарий проб 298–300 (осётр — готовый вид сводки, сырой предмет
учится уроком), все замеры — живой оборот repl.turn:

- сцена А «карта»: «мурена это морская рыба» — карта wordclass
  НЕ ПРЕДМЕТ (owns=False, kin=False): значение «морская рыба»
  многословно, карта его не берёт. Ярус наставника мёртв для
  предмета с многословным классом ВООБЩЕ;
- сцена Б «шов формой»: первая встреча «что ты знаешь про мурену»:
  шов этапа 300 ПИШЕТСЯ ключом ask_now = «отв:мурену» (форма
  ВОПРОСА, пересчёт после учёбы — этап 284), а ЧТЕНИЕ прохода
  спрашивает ask-время = «отв:мурена» (форма УРОКА: до ответа
  словарь слова не знал, resolve по корзине взял слово урока).
  Расщепление: шов мёртв в чтении ПЕРВОЙ встречи (замер:
  row_seam(«отв:мурена») = {} при живой записи «отв:мурену»);
- сцена В «краткий корень»: «кит это морская рыба», вопрос
  «что ты знаешь про кита» — ask-время ПУСТ: точного слова нет
  (до ответа словарь не знал «отв:кита»), а корень «кита» (4
  буквы, остаток «кит» 3 < MIN_STEM) НЕ отщепляется — корзины
  нет, вопрос предмета мёртв ДО всякой мысли. Контроль «осётр»
  (остаток 4) — корзина жива, путь прежний;
- сцена Г «контроль»: готовый вид осётра и его ask живы —
  прежнее поведение не должно измениться.

Запуск: python tools/probe301_before.py
Выход: ноль — разрывы ЗАФИКСИРОВАНЫ (материал этапа 301).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import absorbtwin, embedqfirst, ownmodel, twinwalk, wordclass  # noqa: E402


def say(state, phrase):
    """Одна реплика живого оборота (repl.turn)."""
    return repl.turn(phrase, state)


def scene_map(state):
    """Сцена А: карта классов — многословное значение не живёт."""
    say(state, "мурена это морская рыба")
    classes = wordclass.classes(state)
    owns = wordclass.owns(classes, "мурен")
    kin = wordclass.kin(classes, "мурен", "осётр")
    print("сцена А: карта={} owns(мурен)={} kin(мурен, осётр)={}".format(
        classes, owns, kin))
    return owns, kin


def scene_seam(state, model):
    """Сцена Б: шов записан формой вопроса, читается формой урока."""
    say(state, "что ты знаешь про мурену")  # первая встреча
    end = ownmodel.OwnModel.end_mark("сводка")
    by_lesson = embedqfirst.row_seam(model, ["отв:мурена"], end)
    by_quest = embedqfirst.row_seam(model, ["отв:мурену"], end)
    print("сцена Б: шов формой урока «отв:мурена» = {}".format(by_lesson))
    print("сцена Б: шов формой вопроса «отв:мурену» = {}".format(by_quest))
    walked = twinwalk.walk(model, absorbtwin._seed(state, "сводка"),
                           model.own.ask_words(),
                           absorbtwin._classes(state))
    print("сцена Б: проход 1-й встречи = {}".format(walked[:8]))
    return bool(by_quest) and not by_lesson, walked[:2]


def scene_root(state, model):
    """Сцена В: краткий корень «кита» — ask-времени нет вовсе."""
    say(state, "кит это морская рыба")
    reply = say(state, "что ты знаешь про кита")
    ask = model.own.ask_words()
    print("сцена В: ответ ветви: {}".format(reply.splitlines()[0]))
    print("сцена В: ask-время = {} (пусто — корень краток)".format(ask))
    return not ask


def scene_control(state, model):
    """Сцена Г: контроль осётра — корзина длинная, путь прежний."""
    ask = model.own.ask_words()
    print("сцена Г: контроль ask={} (жив)".format(ask))
    return bool(ask)


def main():
    state = AppState(ram=True)
    for _ in range(3):
        say(state, "осётр это рыба")
        say(state, "что ты знаешь про осётра")
    say(state, "что ты знаешь про осётра")  # 4-я встреча: склад жив
    model = state.embed
    print("=== вид сводки осётра готов: {} ===".format(
        state.twin.ready("сводка")))
    owns, kin = scene_map(state)
    seam_split, head = scene_seam(state, model)
    root_dead = scene_root(state, model)
    control = scene_control(state, model)
    broken_map = not owns and not kin
    broken_walk = head != ["всё", "знаю"]
    print("ПРОТОКОЛ: карта={} шов={} корень={}".format(
        broken_map, seam_split, root_dead))
    print("ПРОТОКОЛ: разрывы зафиксированы — форма слова в ключах "
          "(многословный класс, шов формой, краткий корень; "
          "материал этапа 301).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
