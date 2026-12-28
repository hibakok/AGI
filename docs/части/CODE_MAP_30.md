# Карта кода — часть 30

(открыта этапом 477 — двоичная модель Поток-Б: пакет bit* в agi/stream.
Шапка карты — docs/CODE_MAP.md, список частей — docs/README.md, склейка
навигатором «(продолжение — …)» в конце каждой части. Архитектура, уроки
и замеры — docs/Поток.md, раздел 7.)

## Этап 477 — Поток-Б: двоичная модель (0.462.0; сессия 268)

Лабораторная модель (в живой диалог не встроена). Веса — знаки ±1,
произведения — подсчётом совпадений битов, остаточный поток вещественный.
Правила слоёв пакета прежние: импорты только вниз; математика знаков —
только в bitvec.py и bitmat.py.

| Кирпичик | Вход | Выход | Функция |
|---|---|---|---|
| `agi/stream/bitvec.py` — `ones`, `tops` | длина | широкая маска | единицы / старшие биты каждого байта |
| `agi/stream/bitvec.py` — `text_of` | числа, порог | текст '0'/'1' | знаки чисел функциями C (байты float32) |
| `agi/stream/bitvec.py` — `wide_of`, `bits_of` | текст | широкое целое / биты | упаковка знаков: байт на знак / бит на знак |
| `agi/stream/bitvec.py` — `text_of_wide`, `text_of_top`, `text_of_bits` | целое, длина | текст | обратное чтение (байты 0/1; старший бит поля; биты) |
| `agi/stream/bitvec.py` — `columns` | тексты по токенам | тексты по номерам знака | транспонирование функцией zip |
| `agi/stream/bitvec.py` — `dot_bits` | два целых, длина | сумма произведений знаков | длина − 2·подсчёт(a ^ b) |
| `agi/stream/bitvec.py` — `majority` | голоса, порог, длина | широкое решение | байт 1, где голосов ≥ порог (одной операцией) |
| `agi/stream/bitvec.py` — `half_of`, `over_half`, `over_each` | голоса «за», всего | широкое решение | «за» больше «против» по каждому полю; с разрешителем ничьей |
| `agi/stream/bitmat.py` — `BitMat.__init__` | размеры, rng, lr, wd | матрица | случайные знаки, вещественный мастер |
| `agi/stream/bitmat.py` — `BitMat.refresh` | — | — | строки (биты), столбцы (биты, байты) и их сумма |
| `agi/stream/bitmat.py` — `BitMat.forward_sign` | текст входа | текст выхода | знак(W·X) голосами по столбцам |
| `agi/stream/bitmat.py` — `BitMat.forward_counts` | биты входа | счёты | W·X точно, подсчётом по строкам |
| `agi/stream/bitmat.py` — `BitMat.back_counts` | биты градиента выхода | счёты | W^T·Y точно, подсчётом по столбцам |
| `agi/stream/bitmat.py` — `BitMat.vote` | тексты входа и градиента по партии | — | голос каждой строки: знак суммы по партии (один вызов на шаг) |
| `agi/stream/bitmat.py` — `BitMat.step` | — | — | мастер: затухание и шаг против знака голоса; перестроение |
| `agi/stream/bitmat.py` — `BitMat.state`, `load_state` | — / мастер | мастер / признак | хранение мастера |
| `agi/stream/bitblock.py` — `mean_abs` | числа | число | средний модуль — масштаб знакового приближения |
| `agi/stream/bitblock.py` — `BitBlock.params` | — | параметры | температуры голов, масштабы остатков, усилители норм (Адам) |
| `agi/stream/bitblock.py` — `BitBlock.new_cache` | — | кэш | ключи и значения по головам |
| `agi/stream/bitblock.py` — `BitBlock.collect`, `vote`, `collect_clear` | пара матрицы / — | — | сбор «вход, градиент» матриц и голосование по партии |
| `agi/stream/bitblock.py` — `BitBlock.forward` | x, кэш | x2, состояние | позиция слоя: знаки, внимание top-k, FFN, остатки |
| `agi/stream/bitblock.py` — `BitBlock.backward` | состояние, dOut, кэш, голоса K/V, t | dx | позиция назад: STE знаками, голоса к ключам и значениям |
| `agi/stream/bitconfig.py` — `BitConfig`, `BIT`, `BIT_TINY` | — | числа | размеры двоичной модели |
| `agi/stream/bitnet.py` — `BitNet` | конфигурация, словарь, rng | сеть | сборка; наследует Net.run, logits, generate |
| `agi/stream/bitnet.py` — `BitNet.vote`, `step`, `bit_size` | — | — / число | голоса всех матриц, шаг счётчиков, число весов |
| `agi/stream/bittrain.py` — `window_grads` | сеть, окно, словарь | потеря | ход окна: градиенты вещественных, тексты матриц |
| `agi/stream/bittrain.py` — `batch_train` | партия окон | потеря | голоса, шаг матриц, шаг Адама |
| `agi/stream/bittrain.py` — `head_loss`, `eval_loss` | скрытое, цель / окна | потеря | потеря без обучения (перплексия = e^потери) |
| `agi/stream/linalg.py` — `rms` | вектор | число | сумма квадратов функцией C (этап 477) |
| `tools/bitlab.py`, `tools/stage477_check.py`, `scripts/bench477_primitives.py` | — | — | лаборатория равного времени, 34 проверки, замеры |

(продолжение — docs/части/CODE_MAP_31.md; предыдущая часть — docs/части/CODE_MAP_29.md)
