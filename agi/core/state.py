"""Единое состояние приложения: память, уроки, журнал, счётчики, слепые зоны.

Все части состояния создаются здесь, в одном месте, — и получают путь
к своему файлу. Параметр ram=True (или paths=None у отдельной части)
делает часть «бумажной»: она живёт только в ОЗУ и ничего не пишет
на диск — так работают проверки и команда «статус».
"""
from __future__ import annotations

import time

from ..perception.album import Album
from ..perception.soundlib import SoundLib
from ..perception.videolib import VideoLib
from ..system import paths
from ..worlds.player import Player
from .bio import Bio
from .branchpredict import BranchPredictor
from .cantdo import CantDo
from .counters import Counters
from .counterexamples import Counterexamples
from .feed import Feed
from .field import Field
from .gaps import Gaps
from .goals import Goals
from .insights import Insights
from .journal import Journal
from .lessons import Lessons
from .linkgoals import LinkGoals
from .loopmeter import LoopMeter
from .markers import Markers
from .meets import Meets
from .memory import Memory
from .methodstats import MethodStats
from .opinion import Views
from .owngoals import OwnGoals
from .pending import Pending
from .predict import Predictor
from .reach import Fresh
from .relationlisten import Relations
from .selfpredict import SelfPredictor
from .sensepredict import SensePredictor
from .sandbox import Sandbox
from .scripts import Scripts
from .slowmap import SlowMap
from .synonyms import Synonyms


class AppState:
    """Все данные, которые живут, пока программа работает.

    ram=True — всё только в ОЗУ (проверки, «статус»: файлы не трогаются).
    """

    def __init__(self, ram: bool = False):
        # Долговременная память: факты из data/memory.json
        # (сохраняются при каждом изменении).
        self.memory = Memory() if ram else Memory(path=paths.memory_path())
        # Уроки пользователя: «фраза -> ответ» из data/lessons.json
        # (этап 3 docs/ROADMAP.md — простое обучение).
        self.lessons = Lessons() if ram else Lessons(path=paths.lessons_path())
        # Правила пользователя: «когда слова -> ответ» из data/scripts.json
        # (этап 8 docs/ROADMAP.md — мини-язык сценариев).
        self.scripts = Scripts() if ram else Scripts(path=paths.scripts_path())
        # Журнал сессии: реплики диалога в data/journal.log
        # (этап 4 docs/ROADMAP.md — самонаблюдение).
        self.journal = Journal() if ram else Journal(path=paths.journal_path())
        # Цели пользователя: список «что сделать» в data/goals.json
        # (этап 5 docs/ROADMAP.md — цели и шаги).
        self.goals = Goals() if ram else Goals(path=paths.goals_path())
        # Синонимы пользователя: пары «слово = слово» в data/synonyms.json
        # (этап 9 docs/ROADMAP.md — словарь синонимов).
        self.synonyms = Synonyms() if ram else Synonyms(path=paths.synonyms_path())
        # Слепые зоны: фразы без ответа в data/gaps.json
        # (этап 11 docs/ROADMAP.md — самообучение, «чему научиться»).
        self.gaps = Gaps() if ram else Gaps(path=paths.gaps_path())
        # История встреч: дата, ответов и доля надёжности в data/meets.json
        # (этап 28 docs/ROADMAP.md — динамика развития во времени:
        # Агни сравнивает себя с собой между встречами).
        self.meets = Meets() if ram else Meets(path=paths.meets_path())
        # Память о поднятых кандидатах-фактах: слова, уже звучавшие
        # в баннере, в data/insights.json (этап 43 docs/ROADMAP.md —
        # анти-повтор: баннер не повторяет одну закономерность
        # от встречи к встрече).
        self.insights = Insights() if ram else Insights(path=paths.insights_path())
        # Контрпримеры: слова, чьи выводы отвергнуты, в data/counterexamples.json
        # (этап 50 docs/ROADMAP.md — откат при опровержении: вывод не
        # упрямится, отвергнутое не поднимается снова).
        self.counterexamples = (Counterexamples() if ram
                                else Counterexamples(path=paths.counterexamples_path()))
        # Выученные маркеры вопроса: слова, окружающие знакомые субъекты
        # в почти понятых вопросах, в data/markers.json (этап 66
        # docs/ROADMAP.md — словарь маркеров растёт из самой речи,
        # без правки кода; ступень R4 — последний шаг).
        self.markers = (Markers() if ram
                        else Markers(path=paths.markers_path()))
        # Статистика методов ответа: какой источник как отвечал
        # и где пользователь поправлял, в data/methodstats.json (этап 96
        # docs/ROADMAP.md, ступень R10 — шаг 1: система учится учиться;
        # остывший вид Агни сам понижает в приоритете — без правки кода).
        self.stats = (MethodStats() if ram
                      else MethodStats(path=paths.methodstats_path()))
        # Карта медленных ветвей ответа: свои часы живого пути
        # в data/slowmap.json (этап 135 docs/ROADMAP.md, ступень R19 —
        # шаг 1: узкое место система находит в себе сама — каждый
        # оборот реплики меряется без команд; вопрос «что у тебя
        # медленно» и строка в «статусе» показывают находку).
        self.slowmap = (SlowMap() if ram
                        else SlowMap(path=paths.slowmap_path()))
        # Мера петли самоулучшения: журнал живых оборотов «находка →
        # правка» в data/loopmeter.json (этап 139 docs/ROADMAP.md,
        # ступень R20 — шаг 1: знание закрыло зоны, цель закрыта,
        # способность написана и принята самой; обороты на встречу
        # и возраст делают рост петли числом — «как быстро ты
        # самоулучшаешься» отвечает по журналу).
        self.loopmeter = (LoopMeter() if ram
                          else LoopMeter(path=paths.loopmeter_path()))
        # Собственные цели Агни: пробел со спросом становится целью,
        # в data/owngoals.json (этап 98 docs/ROADMAP.md, ступень R11 —
        # шаг 1: сама ставит цель, напоминает в баннере, наученное
        # закрывает цель событием). meter — журнал петель (этап 139,
        # R20 — шаг 1): петля цели «постановка → закрытие» меряется
        # от постановки до закрытия, календарём через перезапуски.
        self.owngoals = (OwnGoals(meter=self.loopmeter) if ram
                         else OwnGoals(path=paths.owngoals_path(),
                                       meter=self.loopmeter))
        # Связь-цели: разрыв структуры знания становится целью,
        # в data/linkgoals.json (этап 175, шаг 5 столпа единого
        # пространства смысла — «поле в целях»): пара понятий с общим
        # словом-мостом и без связи между ними («кот это зверь» +
        # «пёс это зверь») становится обязательством «связать кот
        # и пёс» — без всякого спроса пользователя, изнутри самого
        # знания; баннер зовёт узнать ТОЧНУЮ недостающую связь,
        # замкнувшаяся цель закрывается событием с благодарностью
        # (прямым фактом или путём вывода — как закрытие целей-слов,
        # одно правило на все источники знания). meter — журнал петель
        # (этап 139): оборот «разрыв структуры → цель → знание»
        # меряется от постановки до замыкания, календарём через
        # перезапуски.
        self.linkgoals = (LinkGoals(meter=self.loopmeter) if ram
                          else LinkGoals(path=paths.linkgoals_path(),
                                         meter=self.loopmeter))
        # Склад связей-глаголов: фразы-кандидаты и выученные связи
        # в data/relations.json (этап 177, столп единого пространства
        # смысла — знания мира с отношениями): «париж находится
        # в франции» выучивается без связи «это» — связь («находится
        # в») понимается повтором структуры двух фраз, третья фраза
        # разбирается сразу; вопросы «где находится X» / «что
        # находится в Y» отвечаются по фактам связей. Склад
        # переживает перезапуск (никакого ключевого слова: связь —
        # то, что повторилось между сторонами).
        self.relations = (Relations() if ram
                          else Relations(path=paths.relations_path()))
        # Подтверждения цепного вывода: фразы, которые вывод обещал словом
        # («если верно — просто скажите мне: …»), в data/pending.json
        # (этап 178, общий кирпичик для цепного «это»-вывода и цепного
        # вывода по связям): повтор фразы после ответа выводом —
        # подтверждение, выведенное становится фактом от слов человека;
        # до этапа обещание было невыполнимым (повтор получал тот же
        # вывод, факт не записывался). Склад переживает перезапуск.
        self.pending = Pending() if ram else Pending(path=paths.pending_path())
        # Список прочитанных файлов опыта: «имя -> размер, время правки»
        # в data/feed.json (этап 70 docs/ROADMAP.md, ступень R6 — шаг 1:
        # файл, положенный в папку опыта data/опыт без команды, сам
        # становится опытом; прочитанный файл не перечитывается,
        # менялся — читается снова).
        self.feed = Feed() if ram else Feed(path=paths.feed_path())
        # Ассоциативное поле: связи слов, выученные совместной
        # встречаемостью из всего опыта, в data/field.json (этап 150,
        # ревизия направления 07.12.2026 — первый кирпич единого
        # пространства смысла: факты всех модальностей и живая речь
        # дают одни и те же взвешенные связи; вопросы «чем похожи X
        # и Y», «с чем связано X» отвечаются полем). Часть фактов —
        # производная памяти (ленивая синхронизация), в файле живёт
        # часть речи: она переживает перезапуск.
        self.field = Field() if ram else Field(path=paths.field_path())
        # Предсказатель опыта: порядок слов живой речи в data/predict.json
        # (этап 170, ревизия 08.12.2026 — первый механизм, чья способность
        # растёт от опыта в рантайме: перед репликой честно прогнозирует
        # её смысловые слова из контекста прошлой речи, после — сверяет
        # прогноз с репликой и копит точность; учится на живых репликах
        # и при старте на журнале прошлых встреч; ни одного ключевого
        # слова — любой речи). Модель и счётчики переживают перезапуск.
        self.predict = Predictor() if ram else Predictor(path=paths.predict_path())
        # Модель себя: порядок слов СОБСТВЕННЫХ ответов в
        # data/selfpredict.json (этап 172, разрыв 7 — шаг 3): второй
        # предсказатель опыта, предмет — собственные ответы. Перед
        # мышлением честный прогноз слов того, что программа скажет
        # через секунду (контекст — хвост реплики пользователя и своего
        # прошлого ответа), после — сверка с реально сказанным; учится
        # на живых ответах и при старте на журнале прошлых встреч.
        # Мера «насколько я предсказываю себя» растёт тихо, ответ
        # не меняя (модель и счётчики переживают перезапуск).
        self.selfpredict = (SelfPredictor() if ram
                            else SelfPredictor(path=paths.selfpredict_path()))
        # Модель ветвей: вид СОБСТВЕННОГО ответа до мышления в
        # data/branchpredict.json (этап 173, разрыв 7 — углубление
        # модели себя по ПРИЧИНЕ ответа): третий предсказатель опыта,
        # предмет — КАКАЯ ВЕТВЬ мышления ответит. До мышления честный
        # прогноз вида будущего ответа (контекст — хвост вопроса и вид
        # своего прошлого ответа), после — сверка с настоящей причиной
        # (answerkind.kind). Способность растёт от опыта в рантайме;
        # ответ и выбор ветвей прогноз не меняет (мера растёт тихо).
        # Модель переживает перезапуск своим файлом; вид живёт только
        # в живом обороте (журнал хранит текст, а не причину — без
        # ключевых слов текст вида не выдаёт).
        self.branchpredict = (BranchPredictor() if ram
                              else BranchPredictor(
                                  path=paths.branchpredict_path()))
        # Предсказатель восприятия: порядок событий чувств в
        # data/sensepredict.json (этап 174, разрыв 7 — шаг 5): четвёртый
        # предсказатель опыта, предмет — ПОТОК ВОСПРИЯТИЯ. События
        # файлов опыта («текст», «картинка», …), кадров видео («смена»,
        # «продолжение») и отрезков звука («громче», «тише», «тишина») —
        # один поток единого опыта: перед каждым событием честный
        # прогноз по прошлому событию, после — сверка и учёт порядка.
        # Способность расти от опыта впервые выходит ЗА ПРЕДЕЛЫ ТЕКСТА;
        # чтение файлов и сам поток восприятия прогноз не меняет
        # (зеркало, не руль). Модель переживает перезапуск своим файлом;
        # консолидации журнала нет (журнал — текст диалога).
        self.sensepredict = (SensePredictor() if ram
                             else SensePredictor(
                                 path=paths.sensepredict_path()))
        # Альбом увиденных картинок: «имя -> признаки» в data/album.json
        # (этап 74 docs/ROADMAP.md, ступень R7 — шаг 1: картинка
        # из папки опыта сама становится опытом; признаки переживают
        # перезапуск, классификация сравнивает с прежними встречами).
        self.album = Album() if ram else Album(path=paths.album_path())
        # Видеотека увиденных видео: «имя -> сцены и признаки кадров»
        # в data/video.json (этап 85 docs/ROADMAP.md, ступень R8 — шаг 1:
        # папка кадров из папки опыта — временнóй поток; сцены
        # переживают перезапуск, вопросы о событиях видео ответят
        # по видеотеке с источником «из видео»).
        self.videolib = (VideoLib() if ram
                         else VideoLib(path=paths.videolib_path()))
        # Аудиотека услышанных звуков: «имя -> громкости, отрезки, паузы»
        # в data/sound.json (этап 87 docs/ROADMAP.md, ступень R8 — шаг 3:
        # WAV из папки опыта — временной поток громкости; отрезки
        # переживают перезапуск, вопросы о событиях звука ответят
        # по аудиотеке с источником «из звука»).
        self.soundlib = (SoundLib() if ram
                         else SoundLib(path=paths.soundlib_path()))
        # Игрок мира-испытателя: опыт действия «состояние -> действие
        # -> награда» в data/play.json (этап 101 docs/ROADMAP.md,
        # ступень R13 — шаг 1: система играет серию партий и учится
        # из попыток сама; улучшенные ходы переживают перезапуск).
        self.player = Player() if ram else Player(path=paths.play_path())
        # Летопись роста: события научения «метка встречи, вид,
        # предмет» в data/bio.json (этап 108 docs/ROADMAP.md, ступень
        # R15 — шаг 1: автобиография без потолка выжимки — «чему ты
        # научился за последние N встреч» отвечает точным списком).
        self.bio = Bio() if ram else Bio(path=paths.bio_path())
        # Мнения пользователя: «предмет -> [сказанные оценки]»
        # в data/views.json (этап 112 docs/ROADMAP.md, ступень R16 —
        # шаг 1: оценочные фразы («кофе вкусный») слышатся без команды,
        # живут отдельно от знания и отвечают различением «вы
        # считаете — я думаю», без поддакивания).
        self.views = Views() if ram else Views(path=paths.views_path())
        # Реестр не-умений: «предмет -> счётчик просьб» в
        # data/cantdo.json (этап 122 docs/ROADMAP.md, ступень R18 —
        # шаг 1: просьба способности («считай римские числа») честно
        # признаётся пробелом с точным названием, спрос копится —
        # из просьб вырастают кандидаты на новые кирпичики).
        # meter — журнал петель (этап 139, R20 — шаг 1): время спроса
        # копится для возраста оборота «спрос → кирпичик принят».
        self.cantdo = (CantDo(meter=self.loopmeter) if ram
                       else CantDo(path=paths.cantdo_path(),
                                   meter=self.loopmeter))
        # Песочница новичка: кирпичики новых способностей в
        # data/кирпичики (этап 123 docs/ROADMAP.md, ступень R18 —
        # шаг 2: система сама пишет способность по чертежу, сама
        # проверяет её таблицей мастерской и сама принимает в себя —
        # петля «пробел → пишу кирпичик → проверяю → принимаю»;
        # монтаж ленивый — старт программы не тяжелее).
        # Этап 156: реестр синтезированных способностей получает только
        # песочница состояния (чужие песочницы проверок изолированы
        # от чужого опыта — находка отладки этапа 156).
        self.sandbox = Sandbox() if ram else Sandbox(
            path=paths.bricks_dir(), registry=paths.data_dir() / "synthesis.json")
        # Счётчики сессии: реплики, команды, фразы (только ОЗУ).
        self.counters = Counters()
        # Свежесть: слова знания, выученного БЕЗ фактов (этап 138,
        # петля R19 — третья правка: выученный маркер, урок «научи»,
        # кирпичик песочницы) — копятся до ближайшего закрытия зон,
        # чтобы инкрементальное закрытие тронуло и зоны без общих
        # слов с новыми фактами (только ОЗУ: перезапуск закрывает всё
        # полным прогоном гигиены).
        self.fresh = Fresh()
        # Откуда взялся последний ответ и насколько программа уверена —
        # заполняет цикл диалога, показывает команда «почему» (этап 8).
        self.last_reason = None      # str: причина ответа человеком языком
        self.last_confidence = None  # str: «уверен» / «скорее уверен» / «не уверен»
        self.born_monotonic = time.monotonic()  # момент старта (для «статус»)
