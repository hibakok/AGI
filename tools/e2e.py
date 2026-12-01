"""Сквозные проверки: живой запуск программы и переживание перезапуска.

Каждая проверка запускает «python -m agi» по-настоящему (checklib.
run_program), подаёт реплики на вход и смотрит ответы. Данные пишутся
в изолированную папку (AGI_DATA), которую заводит tools/selfcheck.py.
Мастерская ИИ, не часть программы.
"""
from __future__ import annotations

from pathlib import Path

from checklib import expect, run_program


def check_e2e() -> None:
    """Сквозной запуск: программа стартует, отвечает и завершается без ошибок."""
    first = run_program("выход\n")
    expect("сквозной: старт и чистое завершение", first.returncode == 0,
           first.stderr.strip()[:200])
    expect("сквозной: печатает прощание", "До встречи" in first.stdout)
    second = run_program("привет\nкто\nвыход\n")
    expect("сквозной: баннер на месте",
           "Агни" in second.stdout and "универсальный" in second.stdout)
    expect("сквозной: рассказ о себе", "Что я уже умею" in second.stdout)


def check_persist_e2e() -> None:
    """Сквозная проверка: факт живёт между запусками программы."""
    first = run_program("запомни проверка_запуска = ок\nвыход\n")
    expect("хранение: программа сохранила факт",
           first.returncode == 0 and "Запомнено" in first.stdout,
           first.stderr.strip()[:200])
    second = run_program("вспомни проверка_запуска\nвыход\n")
    expect("хранение: факт пережил перезапуск",
           "проверка_запуска = ок" in second.stdout)


def check_learning_persist_e2e() -> None:
    """Сквозная проверка: урок переживает перезапуск программы."""
    first = run_program("научи эхо = я тебя слышу\nвыход\n")
    expect("обучение: программа выучила урок",
           first.returncode == 0 and "Выучил" in first.stdout,
           first.stderr.strip()[:200])
    second = run_program("ЭХО!!!\nвыход\n")
    expect("обучение: урок пережил перезапуск",
           "я тебя слышу" in second.stdout,
           second.stdout[-200:])


def check_synonyms_e2e() -> None:
    """Сквозная проверка: синонимы переживают перезапуск и ведут к факту."""
    first = run_program("запомни столица = главный город\n"
                        "синоним главный город = столица\nвыход\n")
    expect("синонимы: программа сохранила пару",
           first.returncode == 0 and "Синонимы запомнены" in first.stdout,
           first.stderr.strip()[:200])
    second = run_program("что такое главный город\nпочему\nвыход\n")
    expect("синонимы: синоним ведёт к факту после перезапуска",
           "столица = главный город" in second.stdout,
           second.stdout[-300:])
    expect("синонимы: «почему» называет синоним",
           "через синоним" in second.stdout, second.stdout[-300:])
    third = run_program("синонимы\nвыход\n")
    expect("синонимы: словарь виден в новом запуске",
           "главный город = столица" in third.stdout, third.stdout[-200:])


def check_transitive_e2e() -> None:
    """Сквозная проверка: транзитивные синонимы переживают перезапуск."""
    first = run_program("запомни столица = главный город\n"
                        "синоним столица = град\n"
                        "синоним град = сити\nвыход\n")
    expect("транзитивные: программа запомнила факт и две пары",
           first.returncode == 0 and first.stdout.count("Синонимы запомнены") == 2,
           first.stderr.strip()[:200])
    second = run_program("что такое сити\nпочему\nвыход\n")
    expect("транзитивные: дальний синоним ведёт к факту после перезапуска",
           "столица = главный город" in second.stdout, second.stdout[-300:])
    expect("транзитивные: «почему» называет синоним вживую",
           "через синоним" in second.stdout, second.stdout[-300:])


def check_reverse_e2e() -> None:
    """Сквозная проверка: обратные цепочки переживают перезапуск.

    Использует собственные слова («слон», «животное», «организм»),
    которых нет у других сквозных проверок: общий изолированный каталог
    данных накапливает их факты, а проверка не должна зависеть от порядка.
    """
    first = run_program("запомни слон = большое животное\n"
                        "запомни животное = живой организм\nвыход\n")
    expect("обратные: программа сохранила оба факта",
           first.returncode == 0 and first.stdout.count("Запомнено") == 2,
           first.stderr.strip()[:200])
    second = run_program("что такое живой организм\nпочему\nвыход\n")
    expect("обратные: слово в чужих значениях после перезапуска",
           "животное = живой организм" in second.stdout, second.stdout[-300:])
    expect("обратные: «почему» объясняет обратную цепочку вживую",
           "обратной цепочке" in second.stdout, second.stdout[-300:])
    third = run_program("что такое животное\nвыход\n")
    expect("обратные: прямой факт дописывает ссылки вверх вживую",
           "На «животное» ссылаются" in third.stdout, third.stdout[-300:])


def check_conflicts_e2e() -> None:
    """Сквозная проверка: конфликт объясняется в живом диалоге."""
    run = run_program("научи погода = по-урочному\nкогда погода = по-правилу\n"
                      "запомни погода = по-факту\nпогода\nпочему\nвыход\n")
    expect("конфликты: в живом диалоге побеждает урок",
           run.returncode == 0 and "по-урочному" in run.stdout,
           run.stderr.strip()[:200])
    expect("конфликты: «почему» объясняет приоритет вживую",
           "подошло ещё" in run.stdout and "уроки главнее" in run.stdout,
           run.stdout[-300:])


def check_journal_e2e() -> None:
    """Сквозная проверка: журнал пишется на диск и переживает перезапуск."""
    from agi.system import paths

    first = run_program("привет\nдневник\nвыход\n")
    expect("самонаблюдение: «дневник» в живом запуске",
           first.returncode == 0 and "Дневник сессии" in first.stdout,
           first.stderr.strip()[:200])
    journal_file = Path(paths.journal_path())
    text = journal_file.read_text(encoding="utf-8") if journal_file.exists() else ""
    expect("самонаблюдение: файл журнала создан",
           "П: привет" in text and "А:" in text, text[:200])
    expect("самонаблюдение: строка-разделитель сессии на месте",
           "=== сессия" in text, text[:100])
    second = run_program("дневник\nвыход\n")
    expect("самонаблюдение: журнал пережил перезапуск",
           "П: привет" in second.stdout, second.stdout[-200:])


def check_goals_e2e() -> None:
    """Сквозная проверка: цели переживают перезапуск, напоминание в баннере."""
    first = run_program("цель добавь позвонить маме\nвыход\n")
    expect("цели: программа добавила цель",
           first.returncode == 0 and "Цель добавлена" in first.stdout,
           first.stderr.strip()[:200])
    second = run_program("цели\nвыход\n")
    expect("цели: цель пережила перезапуск",
           "позвонить маме" in second.stdout, second.stdout[-200:])
    expect("цели: незавершённая цель видна в баннере",
           "незавершённых целей" in second.stdout.lower(), second.stdout[:200])
    third = run_program("цель готово 1\nвыход\n")
    expect("цели: цель можно отметить во втором запуске",
           "выполнена" in third.stdout, third.stdout[-200:])
    fourth = run_program("выход\n")
    expect("цели: выполненная цель не напоминает о себе",
           "незавершённых целей" not in fourth.stdout.lower(), fourth.stdout[:200])


def check_scripts_e2e() -> None:
    """Сквозная проверка: правило переживает перезапуск программы."""
    first = run_program("когда дождь = беру зонт\nвыход\n")
    expect("правила: программа запомнила правило",
           first.returncode == 0 and "Правило запомнено" in first.stdout,
           first.stderr.strip()[:200])
    second = run_program("на улице дождь\nвыход\n")
    expect("правила: правило пережило перезапуск",
           "беру зонт" in second.stdout, second.stdout[-200:])


def check_recall_e2e() -> None:
    """Сквозная проверка: факт отвечает на вопрос в следующем запуске."""
    first = run_program("запомни москва = столица России\nвыход\n")
    expect("факты: программа сохранила факт",
           first.returncode == 0 and "Запомнено" in first.stdout,
           first.stderr.strip()[:200])
    second = run_program("что такое москва?\nвыход\n")
    expect("факты: факт отвечает на вопрос в свободной речи",
           "столица России" in second.stdout, second.stdout[-200:])


def check_why_e2e() -> None:
    """Сквозная проверка: «почему» объясняет источник последнего ответа."""
    first = run_program("привет\nпочему\nвыход\n")
    expect("почему: объясняет источник ответа",
           first.returncode == 0 and "рефлекс" in first.stdout,
           first.stderr.strip()[:200])
    expect("почему: называет уверенность",
           "Уверенность" in first.stdout, first.stdout[-200:])
    second = run_program("почему\nвыход\n")
    expect("почему: без ответов — честно говорит",
           "ещё не было" in second.stdout, second.stdout[-200:])


def check_chains_e2e() -> None:
    """Сквозная проверка: цепочка фактов переживает перезапуск и отвечает."""
    first = run_program("запомни москва = столица России\n"
                        "запомни столица = главный город\nвыход\n")
    expect("цепочки: программа сохранила оба факта",
           first.returncode == 0 and first.stdout.count("Запомнено") == 2,
           first.stderr.strip()[:200])
    second = run_program("что такое москва\nпочему\nвыход\n")
    expect("цепочки: ответ идёт по цепочке после перезапуска",
           "столица России" in second.stdout and "по цепочке" in second.stdout,
           second.stdout[-300:])
    expect("цепочки: «почему» объясняет цепочку",
           "по цепочке" in second.stdout, second.stdout[-300:])
    expect("цепочки: уверенность снижена по длине цепочки (этап 10)",
           "Уверенность: скорее уверен" in second.stdout, second.stdout[-300:])


def check_composite_e2e() -> None:
    """Сквозная проверка: составной вопрос из двух частей."""
    first = run_program("запомни москва = столица России\n"
                        "запомни париж = столица Франции\nвыход\n")
    expect("составные: программа сохранила оба факта",
           first.returncode == 0 and first.stdout.count("Запомнено") == 2,
           first.stderr.strip()[:200])
    second = run_program("что такое москва и что такое париж\nвыход\n")
    expect("составные: обе части получают ответ",
           "столица России" in second.stdout and "столица Франции" in second.stdout,
           second.stdout[-300:])
    third = run_program("что такое москва и что такое абориген\nвыход\n")
    expect("составные: часть без факта — честное «нечего сказать»",
           "столица России" in third.stdout and "нечего сказать" in third.stdout,
           third.stdout[-300:])


def check_paths_e2e() -> None:
    """Сквозная проверка: подсчёт путей в живом диалоге (этап 10).

    Использует собственные слова («прототип», «модель», «копия»),
    которых нет у других сквозных проверок: общий изолированный каталог
    данных накапливает их факты, а проверка не должна зависеть от порядка.
    """
    first = run_program("запомни прототип = модель копия\n"
                        "запомни модель = первый образец\n"
                        "запомни копия = повтор оригинала\nвыход\n")
    expect("пути: программа сохранила все три факта",
           first.returncode == 0 and first.stdout.count("Запомнено") == 3,
           first.stderr.strip()[:200])
    second = run_program("что такое прототип\nпочему\nвыход\n")
    expect("пути: ответ показывает два пути",
           "2 пути" in second.stdout
           and "модель = первый образец" in second.stdout
           and "копия = повтор оригинала" in second.stdout,
           second.stdout[-300:])
    expect("пути: «почему» называет число путей",
           "+2 пути по цепочке" in second.stdout, second.stdout[-300:])


def check_fuzzy_e2e() -> None:
    """Сквозная проверка: урок с опечаткой переживает перезапуск (этап 11).

    Первый запуск учит урок «доброе утро», второй спрашивает фразу
    с опечаткой («доброе утроо») — выученный ответ должен прозвучать,
    а «почему» честно признать опечатку и lowered уверенность.
    """
    first = run_program("научи доброе утро = Доброе утро! Чаю?\nвыход\n")
    expect("опечатки: программа выучила урок",
           first.returncode == 0 and "Выучил" in first.stdout,
           first.stderr.strip()[:200])
    second = run_program("доброе утроо\nпочему\nвыход\n")
    expect("опечатки: урок отвечает на фразу с опечаткой",
           "Доброе утро! Чаю?" in second.stdout, second.stdout[-300:])
    expect("опечатки: «почему» называет опечатку вживую",
           "правк" in second.stdout and "скорее уверен" in second.stdout,
           second.stdout[-300:])
    # Короткая фраза с опечаткой честно не узнаётся.
    third = run_program("научи дом = мой ответ\nдым\nвыход\n")
    expect("опечатки: короткий урок не узнаёт чужую фразу",
           "нечего ответить" in third.stdout, third.stdout[-300:])


def check_gaps_e2e() -> None:
    """Сквозная проверка: слепые зоны переживают перезапуск и закрываются.

    Этап 11 docs/ROADMAP.md. Первый запуск задаёт фразы без ответа
    (зоны копятся в data/gaps.json), второй — видит их в «чему
    научиться» и закрывает уроком, третий — отвечает выученным
    и показывает пустой список зон.
    """
    first = run_program("абракадабра\nфотоаппарат как устроен\nвыход\n")
    expect("зоны: фразы без ответа не роняют программу",
           first.returncode == 0 and "нечего ответить" in first.stdout,
           first.stderr.strip()[:200])
    second = run_program("чему научиться\nвыход\n")
    expect("зоны: список зон пережил перезапуск",
           "слепые зоны (2)" in second.stdout
           and "абракадабра" in second.stdout
           and "фотоаппарат" in second.stdout,
           second.stdout[-300:])
    expect("зоны: подсказка «как закрыть» видна вживую",
           "научи" in second.stdout and "запомни" in second.stdout,
           second.stdout[-300:])
    third = run_program("чему научиться 1 = есть ответ\nвыход\n")
    expect("зоны: зона закрывается уроком по номеру",
           "Зона закрыта" in third.stdout, third.stdout[-300:])
    fourth = run_program("фотоаппарат как устроен\nвыход\n")
    expect("зоны: закрытая фраза теперь отвечает",
           "есть ответ" in fourth.stdout, fourth.stdout[-300:])
    fifth = run_program("чему научиться\nвыход\n")
    expect("зоны: закрытая зона исчезла из списка",
           "абракадабра" in fifth.stdout and "фотоаппарат" not in fifth.stdout,
           fifth.stdout[-300:])


def check_known_words_e2e() -> None:
    """Сквозная проверка (этап 12): знакомые слова отвечают вживую.

    Первый запуск сохраняет факт и спрашивает незнакомую фразу со знакомым
    словом — ответ делится знанием. Второй запуск доказывает, что фраза
    стала слепой зоной и пережила перезапуск: «чему научиться» показывает
    её, «почему» объясняет источник, закрытие уроком убирает оглядку.
    """
    first = run_program("запомни планета = небесное тело\n"
                        "что такое красная планета\nпочему\nвыход\n")
    expect("слова: живой ответ делится знанием",
           first.returncode == 0 and "Про «планета» я знаю" in first.stdout
           and "небесное тело" in first.stdout,
           first.stderr.strip()[:200])
    expect("слова: незнакомое слово названо вживую",
           "А про «красная» — не знаю." in first.stdout, first.stdout[-400:])
    expect("слова: «почему» объясняет оглядку по словам",
           "знакомые слова фразы: планета" in first.stdout, first.stdout[-400:])
    second = run_program("чему научиться\nвыход\n")
    expect("слова: фраза осталась слепой зоной после перезапуска",
           "что такое красная планета" in second.stdout, second.stdout[-300:])
    third = run_program("научи что такое красная планета = это марс\n"
                        "что такое красная планета\nвыход\n")
    expect("слова: урок целиком закрывает фразу",
           "это марс" in third.stdout, third.stdout[-300:])


def check_hint_e2e() -> None:
    """Сквозная проверка: авто-подсказка обучения появляется вживую.

    Три фразы без ответа подряд — третья реплика дописывает подсказку
    «научите меня… «чему научиться»» (HINT_AFTER в agi/console/repl.py).
    """
    run = run_program("абракадабра\nфраза два\nфраза три\nвыход\n")
    expect("зоны: авто-подсказка после трёх фраз без ответа",
           "научите меня" in run.stdout and "чему научиться" in run.stdout,
           run.stdout[-400:])


def check_similar_e2e() -> None:
    """Сквозная проверка (этап 12): похожие зоны и закрытие правилом.

    Первый запуск копит зоны с общим словом, второй показывает группу
    в «чему научиться», третий закрывает обе зоны одним правилом
    и честно сообщает число закрытых. Использует собственные слова
    («кофе», «раф»), которых нет у других сквозных проверок.
    """
    first = run_program("сколько стоит кофе!\nгде купить кофе?\nвыход\n")
    expect("похожие: фразы без ответа не роняют программу",
           first.returncode == 0 and "нечего ответить" in first.stdout,
           first.stderr.strip()[:200])
    second = run_program("чему научиться\nвыход\n")
    expect("похожие: группа зон показывается вживую",
           "Похожие зоны" in second.stdout and "«кофе» (2 зоны)" in second.stdout,
           second.stdout[-400:])
    third = run_program("когда кофе = это напиток из зёрен\nчему научиться\nвыход\n")
    expect("похожие: «когда» закрывает обе зоны и сообщает число",
           "Оно закрыло 2 слепые зоны." in third.stdout,
           third.stdout[-400:])
    # После закрытия: слово «кофе» исчезает из списка зон (смотрим хвост
    # после сообщения о закрытии — сам текст правила «кофе» содержит).
    after = third.stdout.split("Оно закрыло 2 слепые зоны.", 1)[1]
    expect("похожие: закрытые зоны исчезли из списка",
           "кофе" not in after, after[:200])


def check_zone_close_e2e() -> None:
    """Сквозная проверка (этап 13): знание закрывает зоны вживую.

    Первый запуск спрашивает незнакомую фразу (зона), запоминает факт
    для неё целиком — факт закрывает зону и честно сообщает об этом,
    «чему научиться» больше не показывает фразу. Второй запуск делает
    то же через пару синонимов: фраза зоны начинает находить факт
    через словарь. Использует собственные слова («полярное сияние»,
    «вишня», «черешня»), которых нет у других сквозных проверок
    (общий каталог данных накапливает их факты, а проверки не должны
    зависеть от порядка).
    """
    first = run_program("что такое полярное сияние\n"
                        "запомни полярное сияние = свечение неба\n"
                        "чему научиться\nвыход\n")
    expect("закрытие: факт закрывает зону и сообщает число",
           first.returncode == 0 and
           "Этот факт закрыл 1 слепую зону." in first.stdout,
           first.stderr.strip()[:200])
    # Смотрим хвост после сообщения о закрытии: сама фраза факта «полярное
    # сияние» в сообщении есть, а в списке зон её быть уже не должно.
    after = first.stdout.split("Этот факт закрыл 1 слепую зону.", 1)[1]
    expect("закрытие: зона исчезла из «чему научиться»",
           "что такое полярное сияние" not in after, after[:200])
    second = run_program("запомни вишня = ягода\n"
                         "что такое черешня\n"
                         "синоним черешня = вишня\n"
                         "чему научиться\nвыход\n")
    expect("закрытие: пара синонимов закрывает зону вживую",
           "Эта пара закрыла 1 слепую зону." in second.stdout,
           second.stdout[-300:])
    tail = second.stdout.split("Эта пара закрыла 1 слепую зону.", 1)[1]
    expect("закрытие: зона исчезла и тут",
           "что такое черешня" not in tail, tail[:200])


def check_hygiene_e2e() -> None:
    """Сквозная проверка (этап 13): гигиена слепых зон при старте.

    Зона может «протухнуть»: файлы данных правили вручную или принесли
    из старой версии — зона висит в списке, а фраза уже отвечает.
    Имитируем это честно: живой запуск выучивает урок и записывает
    настоящую зону, потом в data/gaps.json дописывается зона, которую
    отвечает этот урок. Следующий запуск закрывает её сам: баннер
    сообщает число, «чему научиться» не тащит решённое из прошлого,
    закрытие переживает перезапуск, а без протухших зон баннер молчит.
    Папка данных своя (AGI_DATA), чтобы чужие зоны не путали счёт.
    """
    import json
    import os
    import shutil
    import tempfile

    from agi.system import paths

    folder = tempfile.mkdtemp(prefix="agi_hygiene_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        # Живой запуск: урок «эхо» выучен, зона «что такое марс» записана.
        first = run_program("научи эхо = я тебя слышу\nчто такое марс\nвыход\n")
        expect("гигиена: подготовка прошла",
               first.returncode == 0 and "Выучил" in first.stdout,
               first.stderr.strip()[:200])
        expect("гигиена: зона и вправду записалась",
               "что такое марс" in run_program("чему научиться\nвыход\n").stdout)
        # Ручная правка данных (как будто зона из старой версии):
        # зона «эхо» уже отвечает уроком, но висит в списке зон.
        gaps_file = Path(paths.gaps_path())
        records = json.loads(gaps_file.read_text(encoding="utf-8"))
        records.append(["эхо", 3])
        gaps_file.write_text(
            json.dumps(records, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        second = run_program("чему научиться\nвыход\n")
        expect("гигиена: баннер сообщает число закрытых",
               "При старте закрыто слепых зон, которые уже отвечаются: 1"
               in second.stdout, second.stdout[:300])
        expect("гигиена: решённая зона не тащится из прошлого",
               "эхо" not in second.stdout
               and "что такое марс" in second.stdout,
               second.stdout[-300:])
        third = run_program("чему научиться\nвыход\n")
        expect("гигиена: закрытие пережило перезапуск и баннер молчит",
               "При старте закрыто" not in third.stdout
               and "эхо" not in third.stdout,
               third.stdout[:300])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)
