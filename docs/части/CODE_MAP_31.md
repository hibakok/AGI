# Карта кода — часть 31

(открыта этапом 478 — карта получает счётную модель Потока (живую) и её
швы; шапка карты — docs/CODE_MAP.md, список частей — docs/README.md,
склейка навигатором «(продолжение — …)» в конце каждой части.
Архитектура и правила — docs/Поток.md. Карточки нейронной лаборатории
этапов 475–477 — части 29 и 30; с этапа 478 она в живом потоке не работает.)

## Этап 478 — Счёт: живая модель Потока (0.463.0; сессия 269); этап 479 — кусочки (0.464.0)

| Кирпичик | Вход | Выход | Функция |
|---|---|---|---|
| `agi/stream/config.py` — `Config.order/alpha/nodes` | — | числа | порядок контекста счёта (6), доверие контексту (8), бюджет памяти узлов (600 000; TINY — 4 и 20 000) |
| `agi/stream/counter.py` — `Counter.hashes` | номера | хэши уровней 0..L | контексты последних ℓ ≤ L токенов (61-битный хэш) |
| `agi/stream/counter.py` — `Counter.extend` | хэши, токен | новые хэши | контекст после токена (старый список цел) |
| `agi/stream/counter.py` — `Counter.floor` | — | число | вероятность не встреченного номера (равномерный остаток) |
| `agi/stream/counter.py` — `Counter.learn` | номера, measure, every | сумма -ln P или None | один проход: на уровне контекст предсказывает токен (до счёта), потом сосчитывается; ленивая глубина |
| `agi/stream/counter.py` — `Counter.loss` | контекст, номера | сумма -ln P | потеря без учёта (удержание, новизна) |
| `agi/stream/chunks.py` — `Chunks.add`, `encode`, `expand`, `first_of` | элементы / токены / номер | номер / поток элементов / токены / токен | таблица кусков, жадная перекодировка, развёртка, первый токен (этап 479) |
| `agi/stream/chunks.py` — `Chunks.learn_pairs`, `grow`, `covered`, `to_json/from_json` | элементы / мин. счёт / — | — / число / доля / данные | корм рождения, рождение кусков из частых пар (потолок MAX_TOKENS), доля покрытия, хранение |
| `agi/stream/counter.py` — `Counter.heads` | контекст, лимит | [(номер, p)] по убыванию | кандидаты продолжений: смесь порядков + частые номера остатка |
| `agi/stream/counter.py` — `Counter.nodes`, `prune` | бюджет | число узлов / срезанных | память: подсчёт, срез редких узлов высоких порядков (числа Фибоначчи) |
| `agi/stream/cstore.py` — `dumps`, `loads` | счёт / байты | байты / счёт или None | свой двоичный формат (заголовок, узлы, продолжения) под zlib |
| `agi/stream/cstore.py` — `save`, `load` | папка, счёт | — / счёт или None | атомарная запись stream.count (временный файл → замена) |
| `agi/stream/background.py` — `Background._loop` | поток | — | сон в паузах: шаг удержания/обрезки, темп PACE = 5 шагов/с; hook (искатель) — ВНУТРИ окна «модель занята», при прощании не начинается (этап 488) |
| `agi/stream/stream.py` — `Stream.turn` | реплика, ответ | средняя потеря | услышать оборот: счёт с замером (онлайновая потеря) |
| `agi/stream/stream.py` — `Stream.text` | материал | [] | файл/книга: счёт без замера с маркером `<ф>` |
| `agi/stream/stream.py` — `Stream.replay_step` | — | потеря или None | сон: окно истории → потерю удержания; память сверх бюджета режется |
| `agi/stream/stream.py` — `Stream.forecast` | контекст | номера, вероятности, конец или None | жадное порождение кандидатами (порог 0,05, запрет служебных) |
| `agi/stream/stream.py` — `Stream.surprise` | фраза | число или None | новизна: потеря слов после живого контекста с маркером `<п>` — по смеси счёта и весов |
| `agi/stream/stream.py` — `Stream.consolidate` | обороты, бюджет | (n, n) | журнал входит в счёт целиком |
| `agi/stream/stream.py` — `Stream.save/load/flush` | папка | — | stream.json (словарь, статистика, профиль «count») + stream.count |
| `agi/stream/stream.py` — `Stream.status_line` | — | строка | токены, словарь, шаги, фон, потеря/перплексия, узлы, кусочки и покрытие |
| `agi/stream/stream.py` — `Stream._chunk`, `_rebuild`, `_chunk_start/_chunk_step/_chunk_peek/_chunk_commit`, `_learn_share`, `_chunk_loss` | токены / элементы / окно | поток элементов; вероятность токена; вес взгляда | второй взгляд (этап 479): элементы в счёт, рождение во сне, смесь взглядов |
| `agi/stream/stream.py` — `Stream.save/load` | папка | — | + stream.json («chunks», «share») и stream.chunks (кусочный счёт) |
| `agi/core/streammind.py` — `hear_material` | состояние, текст | — | шов файла опыта: порция книги → Stream.text (авария не рвёт чтение) |
| `agi/core/streammind.py` — `novelty` | фраза, состояние | число или None | новизна фразы для любопытства и целей |
| `agi/core/filefeed.py` — `_read_one` | файл, состояние | отчёт, спор | порция книги (`fed`) отдаётся потоку: «. ».join(предложения порции) |
| `tools/stage478_check.py`, `tools/streamlab.py`, `scripts/bench478_count.py`, `tools/stage479_check.py` | — | — | 34 + 20 проверок, лаборатория живой модели, замер на документации с обрезкой |
| `agi/stream/features.py` — `suffix`, `head_of`, `featurize` | слово / контекст, маркеры | номер / голова / ключи | признаки контекста весов (этап 480): суффикс, голова фразы, слово, пропуски, классы (отрицательные ключи) |
| `agi/stream/classes.py` — `Classes.of`, `rebuild`, `size`, `to_json/from_json` | номер слова / словарь + счёт | класс / число слов | классы слов — LSH-подписи продолжений среди частых слов; пересчёт во сне; хранение |
| `agi/stream/weights.py` — `Weights.learn`, `losses`, `loss`, `view`, `View.p_of` | номера, словарь, классы, lead | сумма -ln P / список / View | обучаемый взгляд: softmax по кандидатам ∪ «остальное», шаг AdaGrad; вероятности продолжений |
| `agi/stream/weights.py` — `Weights.candidates`, `stale`, `nodes`, `prune` | признаки / бюджет | кандидаты / — / число / срезанные | сильные клетки (≤ w_cands), забыть клетки классов, бюджет памяти |
| `agi/stream/wstore.py` — `dumps`, `loads`, `save`, `load` | веса / байты / папка | байты / веса или None | stream.weights: свой формат под zlib |
| `agi/stream/tokens.py` — `Vocab.freq`, `smooth`, `top`, `counts`, `sentence_marks` | номер / n | доля / сглаженная доля / частые / счётчики / маркеры фраз | априорные доли для весов, опоры классов, головы фраз |
| `agi/stream/counter.py` — `Counter.probs` | контекст, номера | вероятности | по-токенно для замера смеси |
| `agi/stream/stream.py` — `Stream.event` | текст события | — | чувства с маркером `<с>` в поток (без замера, веса — во сне) |
| `agi/stream/stream.py` — `Stream._weights_learn`, `_learn_wshare`, `_weights_line` | токены / потери | потеря / — / строка | учёба весов; доля весов в смеси — по потерям взглядов на живом обороте и в сне; часть «статуса» |
| `agi/stream/counter.py` — `Counter.sure`, `agi/stream/weights.py` — `Weights.sure` | — | доля 0…1 | доля токенов последней учёбы, предсказанных уверенно (p ≥ 0,55) ДО учёта |
| `agi/stream/stream.py` — `Stream._absorb_line`, `_ema`, `absorb_c/absorb_w` | — | строка / число | «речь предсказана заранее» в «статусе»: мера поглощения рукописных ветвей |
| `agi/stream/journal.py` — `turns_of` | строки журнала, skip | обороты | разбор журнала (вынесен из stream.py — потолок строк) |
| `agi/perception/words.py` — `image_words`, `frame_words`, `video_words`, `sound_words` | размеры, вектор / вектор / векторы, сцены / громкости, паузы, мс | слова | корзины признаков картинки, кадра, сцен видео и звука словами для Потока |
| `agi/core/streammind.py` — `hear_event` | состояние, слова | — | шов чувств: Stream.event, авария не рвёт восприятие |
| `agi/core/imagefeed.py` — `read_image`, `soundfeed.py` — `read_sound`, `videofeed.py` — `read_video` (швы) | файл/папка, состояние | отчёт, спор | после признаков — слова чувств в поток |
| `tools/stage480_check.py`, `scripts/bench480_weights.py` | — | — | 38 проверок весов и восприятия; замер малый опыт / полный / сочетания |

(конец; предыдущая часть — docs/части/CODE_MAP_30.md)
