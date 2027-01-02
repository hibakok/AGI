"""Единое состояние приложения: память, уроки, журнал, счётчики, слепые зоны.

Все части состояния создаются здесь, в одном месте, — и получают путь
к своему файлу. Параметр ram=True (или paths=None у отдельной части)
делает часть «бумажной»: она живёт только в ОЗУ и ничего не пишет
на диск — так работают проверки и команда «статус».
"""
from __future__ import annotations

import os
import time

from ..perception.album import Album
from ..perception.soundlib import SoundLib
from ..perception.videolib import VideoLib
from ..system import paths
from ..stream import Stream, profile
from ..mind import voice as mind_voice
from .streamplay import StreamPlay
from .streamtalk import StreamTalk
from ..worlds.player import Player
from .anaphora import SubjectThread
from .bio import Bio
from .cantdo import CantDo
from .counters import Counters
from . import seeker
from .counterexamples import Counterexamples
from .doings import Doings
from .embedbook import Bookmarks
from .embedguess import GuessModel
from .explainstore import ExplainStore
from .feed import Feed
from .field import Field
from .forge_feed import ForgeFeed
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
from .outcome import Outcome
from .owngoals import OwnGoals
from .pending import Pending
from .reach import Fresh
from .relationlisten import Relations
from .roleparse import QUESTION_WORDS
from .askforms import Turns
from .absorb import PredictStore
from .apprenticestore import ApprenticeStore
from .brainvoice import BrainVoice
from .absorbtwin import TwinStore
from .sandbox import Sandbox
from .scripts import Scripts
from .letterwords import LetterWords
from .nounwords import NounWords
from .signwords import SignWords
from .unitwords import UnitWords
from .slowmap import SlowMap
from . import statepredict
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
        # Склад вопросных оборотов: вопросы-кандидаты и выученные
        # обороты в data/turns.json (этап 245, столп «Понимание —
        # данные»): «пушкин по профессии был кем» + «гагарин по
        # профессии был кем» — общий внутренний кусок «по профессии»
        # в позиции вопросного слова рождает оборот; третий вопрос
        # этой формы разбирается сразу. Понимание растёт из опыта
        # без правки кода (никакого ключевого слова: оборот — то,
        # что повторилось между сторонами двух вопросов). Склад
        # переживает перезапуск.
        self.turns = (Turns() if ram
                      else Turns(path=paths.turns_path()))
        # ЭТАП 360 (столп «Самоулучшение структуры», фронт 2 ревизии 154 —
        # формы вопросов из опыта): склад СВЯЗОК ВОПРОСА ДЕЙСТВИЯ в
        # data/doings.json — «чем занята щука» + «щука охотится на мелкую
        # рыбу» рождает связку «занята» парой вопрос+урок (прецедент 245:
        # обороты; здесь — связки-глаголы вопроса действия, одиночное
        # слово, которое TURN_MIN askforms не пропускает). Выученная
        # связка работает как врождённое «делает»: вопрос «чем занята X»
        # отвечает сканом фактов-действий предмета. Склад переживает
        # перезапуск (никакого ключевого слова: связка — то, что
        # повторилось в парах вопрос+урок двух предметов).
        self.doings = (Doings() if ram
                       else Doings(path=paths.doings_path()))
        # Подтверждения цепного вывода: фразы, которые вывод обещал словом
        # («если верно — просто скажите мне: …»), в data/pending.json
        # (этап 178, общий кирпичик для цепного «это»-вывода и цепного
        # вывода по связям): повтор фразы после ответа выводом —
        # подтверждение, выведенное становится фактом от слов человека;
        # до этапа обещание было невыполнимым (повтор получал тот же
        # вывод, факт не записывался). Склад переживает перезапуск.
        self.pending = Pending() if ram else Pending(path=paths.pending_path())
        # Сверка догадок с правдой: ожидания сверки и счётчики меры
        # порождения в data/guess.json (этап 193, столп «Порождение
        # из нейро-основы» — шаг 3 «мера и порог растут вместе»):
        # догадка, звучавшая фразе, сверяется с настоящим ответом,
        # когда тот приходит (повтор, закрытие зоны, гигиена старта);
        # потолок длины догадки растёт с доказанной мерой и падает
        # вместе с ней. Своё место по прецеденту pending — маленький
        # склад фраз со своим файлом (модель векторов не трогает).
        self.guess = (GuessModel() if ram
                      else GuessModel(path=paths.guess_path()))
        # Исходы догадки: сигнал «прошлый ответ не помог» в
        # data/outcome.json (этап 233, столп «Ученик мышления» —
        # ревизия 37 разбора: контроль мышления не учился, повтор
        # вопроса после догадки не менял НИЧЕГО, догадка звучала
        # дословно при каждом повторе): повтор фразы, прошлый ответ
        # которой нёс догадку порождения, копит промах по ветвям —
        # и догадка учится ОТСТУПАТЬ (умолкает продолжение, знание
        # ветви остаётся, фраза зовёт научить). Склад переживает
        # перезапуск; путь живого оборота один (repl.turn).
        self.outcome = Outcome() if ram else Outcome(
            path=paths.outcome_path())
        # Склад предсказуемости: попадания и промахи прогнозов вида
        # в data/absorb.json (этап 256, столп «Единое ядро» — шаг 6
        # «поглощение ветвей обучаемым ядром», последний шаг столпа):
        # модель ветвей предсказывает вид ответа ДО мышления — пара
        # «прогноз — настоящий вид» копится по видам; ядро, стабильно
        # предсказывающее работу ветви, ставит её в НАЧАЛО перебора
        # своего сегмента (фразы этого вида перестают платить полную
        # цену прохода по 36 ветвям). Мышление впервые СЖИМАЕТСЯ от
        # собственной предсказуемости: порядок, состав и ответы не
        # меняются (инвариант сегментных стен жив), меняется ТОЛЬКО
        # точка старта перебора — как монтаж этапа 255 менял только
        # точку вызова. Склад переживает перезапуск; деградация честна
        # и обратима: следующий промах пишет другую долю, порядок
        # перечитывается каждый оборот (письменности порядка нет).
        self.absorb = (PredictStore() if ram
                      else PredictStore(path=paths.absorb_path()))
        # Склад ученика (этап 490): Поток сверяется с учителем по видам.
        self.apprentice = (ApprenticeStore() if ram
                           else ApprenticeStore(path=paths.apprentice_path()))
        # Склад поглощаемости: дословные воспроизведения ответов
        # ветвей порождением из нейро-основы в data/twin.json
        # (этап 275, столп «Поглощение порождением» — шаг 1 «двойник
        # ветви», открыт ревизией 75 «Критического разбора»): двойник
        # тихо проходит порождением от хвоста своей прошлой речи
        # и сверяет ПОСЛЕДОВАТЕЛЬНОСТЬ смысловых слов с настоящим
        # ответом ветви; сколько ответов каждого вида воспроизведено
        # дословно — копится по видам. Зеркало, не руль: ответы
        # не меняются, мера растёт тихо — материал будущих шагов
        # столпа (первая ветвь, чью работу порождение заберёт).
        self.twin = (TwinStore() if ram
                     else TwinStore(path=paths.twin_path()))
        # Список прочитанных файлов опыта: «имя -> размер, время правки»
        # в data/feed.json (этап 70 docs/ROADMAP.md, ступень R6 — шаг 1:
        # файл, положенный в папку опыта data/опыт без команды, сам
        # становится опытом; прочитанный файл не перечитывается,
        # менялся — читается снова).
        self.feed = Feed() if ram else Feed(path=paths.feed_path())
        # Закладки длинных абзацев: «ключ -> скормлено предложений»
        # в data/bookmarks.json (этап 206, остаток этапа 198: у файлов
        # опыт имел позицию книги, вставленный абзац терял хвост):
        # вставленный текст длиннее потолка ест порциями по встречам —
        # живой оборот кормит порцию и ставит закладку, консолидация
        # журнала продолжает с неё (см. agi/core/embedbook.py).
        self.bookmarks = (Bookmarks() if ram
                          else Bookmarks(path=paths.bookmarks_path()))
        # Ассоциативное поле: связи слов, выученные совместной
        # встречаемостью из всего опыта, в data/field.json (этап 150,
        # ревизия направления 07.12.2026 — первый кирпич единого
        # пространства смысла: факты всех модальностей и живая речь
        # дают одни и те же взвешенные связи; вопросы «чем похожи X
        # и Y», «с чем связано X» отвечаются полем). Часть фактов —
        # производная памяти (ленивая синхронизация), в файле живёт
        # часть речи: она переживает перезапуск.
        self.field = Field() if ram else Field(path=paths.field_path())
        # ЭТАП 387 (гигиена потолка, прецедент — skillbranch из
        # skillreg): блок предсказателей опыта (нейро-основа embed,
        # символьная модель neurogen, РЕКУРРЕНТНЫЙ субстрат recurrent
        # и их провода book/guess/fail) перенесён ДОСЛОВНО в
        # agi/core/statepredict.py — wire(self, ram) создаёт их
        # в прежнем порядке (гость раньше: guess и absorb уже есть).
        # Ничего кроме места жительства не меняется.
        statepredict.wire(self, ram)
        # Этап 475 (Поток): единая предсказывающая модель — один обучаемый
        # ученик на весь опыт; проверки и ОЗУ — малая модель, пользователь — полная.
        self.stream = Stream(profile(ram), None if ram else paths.data_dir())
        # Этап 487 (Искатель опыта): система сама добывает текст — документация
        # репозитория при рождении, сеть во сне; проверки (ОЗУ/TINY) сети не знают.
        self.seeker = seeker.Seeker(self.stream, paths.data_dir() / "сеть",
                                    allow_net=not ram and os.environ.get("AGI_NONET") != "1"
                                    and not os.environ.get("AGI_STREAM_TINY"))
        from . import selfschool   # локально: мышление (учитель самошколы) знает AppState
        self.selfschool = selfschool.SelfSchool()   # этап 526: во сне модель тренируется отвечать
        self.stream.hook = self._sleep_hook   # сон: добытый текст в Поток, затем самошкола
        # Этап 483 (ствол памяти): ядро сообщает Потоку свой словарь
        # вопросных слов — «сколько стоит кофе!» узнаётся вопросом и без «?».
        self.stream.question_word = QUESTION_WORDS
        from .triples import LINK
        self.stream.link_words = (LINK, "—")   # слова определения: наследование по классу с первого примера
        # Альбом увиденных картинок: «имя -> признаки» в data/album.json
        # (этап 74 docs/ROADMAP.md, ступень R7 — шаг 1: картинка
        # из папки опыта сама становится опытом; признаки переживают
        # перезапуск, классификация сравнивается с прежними встречами).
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
        self.player.adviser = StreamPlay(self.stream)   # этап 513: в мирах ходы предлагает обучаемая модель
        self.streamtalk = StreamTalk(self.stream)   # этап 514: в диалоге реакция человека судит оборот — исход учит модель
        # Этап 550: голос мозга — порог уверенности, выученный исходами оборотов
        # (agi/core/brainvoice.py, data/brainvoice.json): исходы руки «башня»
        # политики голоса двигают порог; мозг говорит, пока его ответу верят.
        self.brainvoice = BrainVoice() if ram else BrainVoice(path=paths.brainvoice_path())
        self.streamtalk.brain = self.brainvoice
        # Этап 530 (новый обучаемый ум): ум, где всё знание выучено из опыта;
        # слышит человека и учителя, читает файлы опыта, спит в паузах (agi/mind).
        self.mind, self.mind_life = mind_voice.make(ram)   # этап 564: второе — строка баннера о жизни без человека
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
            path=paths.bricks_dir(),
            registry=paths.data_dir() / "synthesis.json",
            state=self)  # этап 456: экран поведения ест живой корм
        # Живой корм кузницы: пары «материал -> ответ» из правок диалога
        # в data/forge_feed.json (этап 454): вопрос-вычисление погиб без
        # ответа, человек сказал ответ следующей репликой — правка стала
        # материалом органа роста (петля кузницы та же: гейты, монтаж,
        # ночная смена), а не умерла в слепой зоне. Путь выводится из
        # data_dir (прецедент реестров кузницы: paths.py у своего потолка).
        self.forgefeed = (ForgeFeed() if ram
                          else ForgeFeed(
                              path=paths.data_dir() / "forge_feed.json"))
        # Выведенный словарь знаков: «корень -> знак» в
        # data/signwords.json (этап 341, столп «Самоулучшение
        # структуры»): незнакомое орудное слово предмета
        # («миражами») принятой программой с одним знаком
        # становится словом знака — смысл слова растёт из опыта,
        # переживает перезапуск и сверяется у монтажа (synsign).
        self.signwords = (SignWords() if ram
                          else SignWords(path=paths.signwords_path()))
        # Выведенный словарь букв: «слово -> буква» в
        # data/letterwords.json (этап 343, столп «Самоулучшение
        # структуры»): слово-имя буквы, молчащее для врождённых
        # ворот («бэ», омоним «а» вне пары), принятой программой
        # с одной буквой становится словом буквы — смысл слова
        # растёт из опыта, переживает перезапуск и сверяется
        # у монтажа (synlet).
        self.letterwords = (LetterWords() if ram
                            else LetterWords(path=paths.letterwords_path()))
        # Выведенный словарь существительных: корни в
        # data/nounwords.json (этап 364, столп «Самоулучшение
        # структуры», фронт (1а) ревизии 158): корень подлежащего
        # тройки-определения («сигнал это знак») выучивается
        # существительным — предмет определения по самому языку;
        # слово с этих пор не ложно глагольно хвостом («сигнал» —
        # «ал»), уроки свойств о нём живут; словарь переживает
        # перезапуск и растёт из опыта без всякой команды.
        self.nounwords = (NounWords() if ram
                          else NounWords(path=paths.nounwords_path()))
        # Выведенный словарь единиц: «корень -> знак разреза» в
        # data/unitwords.json (этап 349, столп «Самоулучшение
        # структуры»): слово единицы, молчащее для врождённых
        # маркеров («части»), принятой программой с выведенным
        # селектором становится словом единицы — смысл слова
        # растёт из опыта, переживает перезапуск и сверяется
        # у монтажа (synunit).
        self.unitwords = (UnitWords() if ram
                         else UnitWords(path=paths.unitwords_path()))
        # Склад примеров объяснений: пары «предмет -> слова» в
        # data/explain.json (этап 367, задача «новый род — программы
        # над знанием»): пример-объяснение «объясни X = <слова>»
        # учит дороги знания телом (этап 366), а пара — материал
        # выравнивания (скелет + слоты, explainalign) — она обязана
        # переживать оборот диалога: примеры двух предметов приходят
        # в РАЗНЫЕ реплики. Склад — только материал: рождение
        # программы — дело подгонки запросов (шаги 3–4 задачи).
        self.explain = (ExplainStore() if ram
                        else ExplainStore(path=paths.explain_path()))
        # Счётчики сессии: реплики, команды, фразы (только ОЗУ).
        self.counters = Counters()
        # Свежесть: слова знания, выученного БЕЗ фактов (этап 138,
        # петля R19 — третья правка: выученный маркер, урок «научи»,
        # кирпичик песочницы) — копятся до ближайшего закрытия зон,
        # чтобы инкрементальное закрытие тронуло и зоны без общих
        # слов с новыми фактами (только ОЗУ: перезапуск закрывает всё
        # полным прогоном гигиены).
        self.fresh = Fresh()
        # Нить предмета разговора: последние подлежащие реплик (только
        # ОЗУ, этап 258, столп «Понимание — данные»): фраза, начатая
        # местоимением 3-го лица («он живёт в океане» после «кит это
        # зверь»), разрешается предметом ДО мышления — уроки живой речи
        # с местоимениями пишутся знанием о настоящем предмете, а не
        # умирают кандидатами с фантомным «он». Встреча — единица
        # жизни нити (как счётчики: перезапуск начинает новую).
        self.thread = SubjectThread()
        # Откуда взялся последний ответ и насколько программа уверена —
        # заполняет цикл диалога, показывает команда «почему» (этап 8).
        self.last_reason = None      # str: причина ответа человеком языком
        self.last_confidence = None  # str: «уверен» / «скорее уверен» / «не уверен»
        self.born_monotonic = time.monotonic()  # момент старта (для «статус»)

    def _sleep_hook(self) -> None:
        """Крючок шага сна (stream/background.py): искатель кормит Поток добытым текстом, затем
        самошкола (этап 526) — модель тренируется отвечать на вопросы по своим знаниям. Авария
        самошколы сон не рвёт."""
        self.seeker.drain(
            (lambda text: mind_voice.material(text, self),),
            wait=lambda: not mind_voice.material_ready(self))
        mind_voice.sleep(self)   # этап 530: повтор эпизодов новым умом и ленивая запись
        try:
            self.selfschool.step(self)
        except Exception:  # noqa: BLE001 — уроки не должны останавливать сон
            pass
