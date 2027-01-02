# -*- coding: utf-8 -*-
"""Мост между живой программой и новым обучаемым умом (agi/mind).

Ум (этап 530) слышит каждую реплику человека и каждый ответ учителя, читает
тексты файлов опыта и спит в паузах диалога. Он ничего не решает в обороте
старого ума: копит собственный опыт, переживает перезапуск и показывает себя
командой «ум». Любая его ошибка гасится здесь — диалог продолжается.

Кирпичики: make(ram) -> (ум, строка баннера о прошлой жизни; новорождённый или прочитанный
с диска — прежде консоль забирает папку у процесса жизни, этап 564);
live_on(state) -> True, если после прощания ум передан процессу жизни (этап 564);
hear(text, state) — реплика человека; lesson(reply, state) — ответ учителя;
file(text, state) — текст файла опыта; sleep(state) — шаг сна и ленивая запись;
farewell(state) — запись при прощании и снятие замка консоли; cmd_mind(args, state) -> ответ команды;
picture(picture, name, state) — картинка файла опыта (этап 533); first(text,
teacher, kind, state) -> ответ к показу — голос ума первым (этап 534); lesson_of(reply,
state) — урок ума после показа; deep_resume(state)/deep_pause(state) — нить фонового
сна глубины в паузе диалога (этап 539).
"""
from __future__ import annotations

from pathlib import Path

from ..system import paths
from . import choice, deepsleep, life, text as mind_text
from .mind import AGENT, BULK_MIN, FILE, USER, Mind

SAVE_EVERY = 400      # сколько фраз между ленивыми записями на диск
MIN_SPEAK = 0.5       # уверенность, с которой ум говорит в обороте раньше учителя (этап 534)
OWN_REASONS = ("помню ответ", "это бывает вместе", "по аналогии", "оценка по опыту", "прочитано")   # собственные ответы ума из опыта («прочитано» — этап 563)
SLEEP_BUDGET = 0.1    # секунд сна на шаг паузы диалога
FILE_DEEP = 1.0       # секунд учёбы глубины сразу после прочтения файла (этап 538; остальное — фоновый сон, этап 539)
MATERIAL_BACKLOG = 200_000  # предметов глубины, ждущих учёба; выше — очередь искателя не забирается


def make(ram: bool):
    """Создать ум: проверки (ram=True) — только ОЗУ, живая программа — data/ум. Живая программа
    прежде забирает папку у процесса жизни (этап 564: просьба остановиться, замок консоли) и
    читает дневник прошлой жизни. -> (ум, строка баннера о прошлой жизни: "" — жизни не было).
    mind.owned — консоль владеет папкой; False — открыта другая копия программы (ум такой
    копии замка не ставит, папку жизни не передаёт)."""
    folder = None if ram else str(paths.data_dir() / "ум")
    note = ""
    owned = True
    if folder is not None and life.enabled():
        if life.take_over(folder):
            note = life.report(folder)
            owned = life.claim(folder, life.CONSOLE)
        else:
            owned = False
    mind = Mind(folder)
    mind.owned = owned
    if not ram:
        mind.load()
    return mind, note


def _last(text: str, state) -> None:
    state.mind_last = text


def hear(text: str, state) -> None:
    """Реплика человека: ум слышит её первым."""
    _last(text, state)
    try:
        state.mind.hear(text, USER)
    except Exception:  # noqa: BLE001 — ошибка ума не рвёт диалог
        pass


def arrive(text: str, state, corrected: bool = False) -> None:
    """Следующая реплика закрывает прошлый выбор ответа исходом и учит политику."""
    try:
        choice.close(state, text, corrected)
    except Exception:  # noqa: BLE001 — ошибка обучения не рвёт диалог
        pass


def lesson(reply: str, state) -> None:
    """Ответ учителя: для ума это урок — он связывает его с вопросом человека."""
    try:
        state.mind.hear(reply, AGENT)
    except Exception:  # noqa: BLE001
        pass


def file(text: str, state) -> None:
    """Текст файла опыта: ум читает его как книгу; глубина сразу учится на нём
    (бюджет FILE_DEEP секунд), остальное услышанное доучит нить фонового сна."""
    try:
        items = mind_text.tokens(text)
        state.mind.hear_items(items, FILE, bulk=len(items) >= BULK_MIN)   # этап 540: громоздкий текст — только счёт и глубина
        state.mind.deep.learn(FILE_DEEP)
    except Exception:  # noqa: BLE001
        pass


def material(text: str, state) -> None:
    """Автономный опыт искателя (этап 546): всегда быстрый путь — счёт и глубина,
    без эпизодов, векторов и связей. Доучивает фоновая нить, поэтому диалог не ждёт.
    Порция живого диалога (seeker.Portion с парами «вопрос, ответ», этап 561) слышится
    по ролям — dialogue()."""
    pairs = getattr(text, "dialogues", ())
    if pairs:
        dialogue(pairs, state)
        return
    try:
        items = mind_text.tokens(text)
        state.mind.hear_items(items, FILE, bulk=True)
        state.mind.material += len(items)
    except Exception:  # noqa: BLE001 — автономный опыт не рвёт сон
        pass


def dialogue(pairs, state) -> int:
    """Опыт живых диалогов (этап 561): каждый вопрос — под знаком человека, каждый ответ —
    под знаком Агни; громоздким путём (счёт и глубина), без эпизодов — чужой разговор не
    притворяется разговором с этим человеком. -> сколько предметов услышано."""
    heard = 0
    for ask, reply in pairs:
        for text, role in ((ask, USER), (reply, AGENT)):
            try:
                items = mind_text.tokens(text)
                state.mind.hear_items(items, role, remember=False, bulk=True)
            except Exception:  # noqa: BLE001 — автономный опыт не рвёт сон
                continue
            state.mind.material += len(items)
            heard += len(items)
    return heard


def material_ready(state) -> bool:
    """Можно ли подать новую порцию: буфер глубины ещё не достиг учебного потолка."""
    return len(state.mind.deep.buf) < MATERIAL_BACKLOG


def picture(picture, name: str, state) -> None:
    """Картинка файла опыта (этап 533): ум смотрит её; имя файла — подпись,
    слова подписи связываются с кусочками картинки. Ошибка ума не рвёт чтение файлов."""
    try:
        from . import text as mind_text
        state.mind.look(picture, " ".join(mind_text.words(name)))
    except Exception:  # noqa: BLE001
        pass


def first(text: str, teacher: str, teacher_kind: str, state) -> str:
    """Голос ума первым (этап 534): ум отвечает в обороте РАНЬШЕ учителя, когда
уверен и ответ его собственный — из опыта. Показан ответ ума; ответ учителя
станет его уроком (lesson_of), только если учитель не отказался («не знаю»
уроком не бывает — иначе ум запомнил бы чужое незнание). Не уверен — показан
ответ учителя, и он же — урок, как прежде. Возврат — ответ к показу."""
    fixed = getattr(state, "mind_fixed", None)   # этап 553: голос мозга показан — урок ума уже назначен (ответ учителя)
    state.mind_teacher = fixed
    state.mind_spoken = False
    state.mind_choice = None
    try:
        if teacher_kind in ("без ответа", "запасной"):
            state.mind_teacher = ""             # этап 543/563: отказ учителя уроком не бывает (прежде он запоминался как ответ; этап 563 закрыл и запасной отказ — он вспоминался на следующий день вместо ответа из чтения)
        if not (text.rstrip().endswith("?") or state.mind.question_like(text)):   # этап 543: вопрос без «?» узнаётся по выученным словам пробела
            return teacher                  # утверждение ум слушает и учит, а не отвечает на него
        items = [item for item, _ in mind_text.tokens(text)]
        def allowed(one) -> bool:                 # этап 549: старый голос или доказанная новым источником пара
            return one[1] >= MIN_SPEAK and (one[2].startswith(OWN_REASONS)
                                            or state.mind.policy.proven(text, one))
        (answer, confidence, reason), candidates = state.mind.answer_with_options(items, allowed)
        selected = next((one for one in candidates if one[:3] == (answer, confidence, reason)), None)
        spoke = bool(answer) and confidence >= MIN_SPEAK
        if not spoke:
            selected = None
        unanswered = teacher_kind == "без ответа"
        choice.remember(state, text, candidates, selected,
                        "" if unanswered else teacher, spoke, unanswered and not spoke)
        if not spoke:
            return teacher
        state.mind.spoken += 1
        state.mind_teacher = fixed if fixed is not None else (teacher if not unanswered else "")
        return "{}\n(мой ответ из опыта: {}; уверенность {:.0%})".format(answer, reason, confidence)
    except Exception:  # noqa: BLE001 — ошибка ума не рвёт диалог
        return teacher


def lesson_of(reply: str, state) -> None:
    """Ответ, показанный в обороте, — урок ума (этап 530). Если говорил ум
    (этап 534), урок — ответ учителя; отказ учителя уроком не бывает."""
    try:
        text = getattr(state, "mind_teacher", None)
        lesson(text if text is not None else reply, state)
    except Exception:  # noqa: BLE001
        pass


def sound(listened, name: str, state) -> None:
    """Звук файла опыта (этап 537): ум слушает его; имя файла — подпись,
    слова подписи связываются с кусочками звука. Ошибка ума не рвёт чтение файлов."""
    try:
        from . import text as mind_text
        state.mind.listen(listened, " ".join(mind_text.words(name)))
    except Exception:  # noqa: BLE001
        pass


def sleep(state) -> None:
    """Шаг паузы диалога: повторить самые удивившие эпизоды, лениво записать."""
    try:
        state.mind.rehearse(SLEEP_BUDGET)
        if state.mind.dirty and state.mind.since_save >= SAVE_EVERY:
            state.mind.save()
    except Exception:  # noqa: BLE001
        pass


def deep_resume(state) -> None:
    """Пауза диалога (этап 539): нить фонового сна учит глубину, пока человек молчит."""
    sleeper = getattr(state, "mind_sleeper", None)
    if sleeper is None:
        sleeper = state.mind_sleeper = deepsleep.Sleeper(state.mind.deep)
    sleeper.resume()


def deep_pause(state) -> None:
    """Реплика получена (этап 539): фоновый сон остановлен, глубина свободна для прогноза."""
    sleeper = getattr(state, "mind_sleeper", None)
    if sleeper is not None:
        sleeper.pause()


def farewell(state) -> None:
    """Прощание: остановить нить фонового сна, затем записать ум, если он учился, и снять
    замок консоли (этап 564: папка свободна для процесса жизни)."""
    try:
        sleeper = getattr(state, "mind_sleeper", None)
        if sleeper is not None:
            sleeper.stop()
        if state.mind.dirty:
            state.mind.save()
    except Exception:  # noqa: BLE001
        pass
    if getattr(state.mind, "owned", False) and state.mind.folder is not None:
        life.release(state.mind.folder)


def live_on(state) -> bool:
    """Прощание (этап 564): передать ум процессу жизни — он живёт и учится без человека, пока
    консоль закрыта. -> True, если процесс жизни порождён (папка консоли, жизнь разрешена)."""
    folder = state.mind.folder
    if folder is None or not getattr(state.mind, "owned", False) or not life.enabled():
        return False
    return life.spawn(Path(__file__).resolve().parents[2], folder) is not None


def cmd_mind(args: str, state) -> str:
    """ум [слово]: меры ума, его собственный ответ на последнюю реплику и
    соседи слова по смыслу и его связи (ум кот); ум картинка ПУТЬ — что ум видит
    на картинке файла; ум звук ПУТЬ — что ум слышит в звуке файла; ум покажи СЛОВО —
    картинка из памяти ума; ум сыграй N —
    сыграть N партий в «поляну» и показать, сколько выиграно."""
    mind = state.mind
    lines = ["Ум (всё выучено из опыта): " + ", ".join(
        "{} {}".format(value, key) for key, value in mind.status().items()) + "."]
    lines.append(mind.policy.line())
    last = getattr(state, "mind_last", "")
    if last:
        answer, confidence, reason = mind.answer(last)
        if answer:
            lines.append("На «{}» я сама ответила бы: {} (уверенность {:.0%}, {})".format(last, answer, confidence, reason))
        else:
            lines.append("На «{}» у меня своего ответа нет ({}).".format(last, reason))
    word = args.strip()
    if word.startswith("картинка "):
        return "\n".join(lines + [_look(word[len("картинка "):].strip(), state)])
    if word.startswith("звук "):
        return "\n".join(lines + [_hear(word[len("звук "):].strip(), state)])
    if word.startswith("сыграй") or word.startswith("сыграть"):
        return "\n".join(lines + [_play(word.split(" ", 1)[1].strip() if " " in word else "", state)])
    if word.startswith("оцени "):
        return "\n".join(lines + [_judge(word[len("оцени "):].strip(), state)])
    if word.startswith("покажи "):
        target = word[len("покажи "):].strip()
        shown = mind.imagine(target)
        lines.append("Вот что я помню о «{}»:\n{}".format(target, shown) if shown
                     else "Показать «{}» не могу: таких кусочков у меня нет.".format(target))
        return "\n".join(lines)
    if word:
        near = mind.near(word)
        lines.append("По смыслу рядом с «{}»: {}.".format(
            word, ", ".join("{} ({})".format(name, score) for name, score in near) or "пока ничего"))
        linked = mind.links(word)
        lines.append("В связи с «{}» бывает: {}.".format(
            word, ", ".join("{} ({})".format(name, score) for name, score in linked) or "пока ничего"))
    return "\n".join(lines)


def _judge(phrase: str, state) -> str:
    """Ум оцени ФРАЗА: оценка утверждения по опыту ума — да / вероятно / скорее нет / не знаю и свидетельство."""
    verdict, confidence, proof = state.mind.judge_text(phrase)
    if not proof:
        return "На «{}» у меня своего ответа нет ({}).".format(phrase, verdict)
    return "На «{}» я ответила бы: {} (уверенность {:.0%}); свидетельство — «{}».".format(phrase, verdict, confidence, proof)


def _look(path: str, state) -> str:
    """Ум смотрит картинку файла: что это по прежнему опыту, затем запоминает её."""
    from ..perception import image
    picture = image.load(path)
    if picture is None:
        return "Картинку «{}» посмотреть не смогла.".format(path)
    answer, confidence, reason = state.mind.recognize(picture)
    state.mind.look(picture)
    if answer:
        return "На картинке «{}» я узнала: {} (уверенность {:.0%}, {}).".format(path, answer, confidence, reason)
    return "Что на картинке «{}» — не знаю ({}); запомнила её кусочки.".format(path, reason)



def _play(count: str, state) -> str:
    """Ум сыграй N: сыграть N партий в «поляну», выбирая ходы предсказанием исхода."""
    from ..worlds import duel, world
    name = ""
    if "крестик" in count or "нолик" in count:
        count = count.replace("крестики", "").replace("нолики", "").strip()
        name, make, actions = "крестики-нолики", duel.Game, None
    else:
        name, make, actions = "поляну", world.World, world.ACTIONS
    try:
        games = max(1, min(200, int(count))) if count else 20
    except ValueError:
        return "Сколько партий сыграть? Например: ум сыграй 20 или ум сыграй крестики 20."
    before = state.mind.acting.wins
    lengths = []
    for _ in range(games):
        lengths.append(state.mind.play(make, actions)[1])
    won = state.mind.acting.wins - before
    return "Сыграла {} партий в {}: выиграно {}, средняя длина партии {:.1f} хода.".format(
        games, name, won, sum(lengths) / max(1, len(lengths)))


def _hear(path: str, state) -> str:
    """Ум слушает звук файла: что это по прежнему опыту, затем запоминает его."""
    from ..perception import wav
    listened = wav.listen(path)
    if listened is None:
        return "Звук «{}» послушать не смогла.".format(path)
    answer, confidence, reason = state.mind.recognize_sound(listened)
    state.mind.listen(listened)
    if answer:
        return "В звуке «{}» я узнала: {} (уверенность {:.0%}, {}).".format(path, answer, confidence, reason)
    return "Что за звук «{}» — не знаю ({}); запомнила его кусочки.".format(path, reason)
