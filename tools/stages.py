# -*- coding: utf-8 -*-
"""Список модулей проверок этапов + их запуск (вынесено из selfcheck.py).

Гигиена лимита строк (этап 67+): selfcheck.py снова упёрся в 500 —
по методике «файл растёт — делим» список этапов и запуск переехали
сюда (прецедент — cmd_memory.py у реестра команд). Модули проверок
этапов 15+ (tools/stage<N>_check.py) — каждый открывает свои проверки
одной функцией run_all(). Новый этап добавляется одной строкой
в STAGE_MODULES (прецедент — реестр команд в console/commands.py):
selfcheck.py больше не растёт с числом этапов вовсе.
"""
from __future__ import annotations

import importlib
from typing import List, Optional

STAGE_MODULES = (
    "stage15_check", "stage16_check", "stage17_check", "stage18_check",
    "stage19_check", "stage20_check", "stage21_check", "stage22_check",
    "stage23_check", "stage24_check", "stage25_check", "stage26_check",
    "stage27_check", "stage28_check", "stage29_check", "stage30_check",
    "stage31_check", "stage32_check", "stage33_check", "stage34_check",
    "stage35_check", "stage36_check", "stage37_check", "stage38_check",
    "stage39_check", "stage40_check", "stage41_check", "stage42_check",
    "stage43_check", "stage44_check", "stage45_check", "stage46_check",
    "stage47_check", "stage48_check", "stage49_check", "stage50_check",
    "stage51_check", "stage52_check", "stage53_check", "stage54_check",
    "stage55_check", "stage56_check", "stage57_check", "stage61_check", "stage62_check",
    "stage63_check", "stage64_check", "stage65_check", "stage66_check",
    "stage67_check", "stage68_check", "stage69_check", "stage70_check",
    "stage71_check", "stage72_check", "stage73_check", "stage74_check",
    "stage75_check", "stage76_check", "stage77_check", "stage78_check",
    "stage79_check", "stage80_check", "stage81_check",
    "stage82_check", "stage83_check", "stage84_check", "stage85_check",
    "stage86_check", "stage87_check", "stage88_check", "stage89_check",
    "stage90_check", "stage91_check", "stage92_check", "stage93_check",
    "stage94_check", "stage95_check", "stage96_check", "stage97_check",
    "stage98_check", "stage99_check", "stage100_check",
    "stage101_check", "stage102_check", "stage104_check",
    "stage105_check", "stage106_check", "stage107_check",
    "stage108_check", "stage109_check", "stage110_check",
    "stage111_check", "stage112_check", "stage113_check",
    "stage114_check", "stage115_check", "stage116_check",
    "stage117_check", "stage118_check", "stage119_check",
    "stage120_check", "stage121_check", "stage122_check",
    "stage123_check",
    "stage124_check",
    "stage125_check",
    "stage126_check",
    "stage127_check",
    "stage128_check",
    "stage129_check",
    "stage130_check",
    "stage131_check",
    "stage132_check",
    "stage133_check",
    "stage134_check",
    "stage135_check",
    "stage136_check",
    "stage137_check",
    "stage138_check",
    "stage139_check",
    "stage140_check",
    "stage142_check",
    "stage143_check",
    "stage144_check",
    "stage145_check",
    "stage146_check",
    "stage147_check",
    "stage148_check",
    "stage149_check",
    "stage150_check",
    "stage151_check",
    "stage152_check",
    "stage153_check",
    "stage154_check",
    "stage155_check",
    "stage156_check",
    "stage157_check",
    "stage158_check",
    "stage159_check",
    "stage160_check",
    "stage161_check",
    "stage162_check",
    "stage163_check",
    "stage164_check",
    "stage165_check",
    "stage166_check",
    "stage167_check",
    "stage168_check",
    "stage169_check",
    "stage170_check",
    "stage171_check",
    "stage172_check",
    "stage173_check",
    "stage174_check",
    "stage175_check",
    "stage176_check",
    "stage177_check",
    "stage178_check",
    "stage179_check",
    "stage180_check",
    "stage181_check",
    "stage182_check",
    "stage183_check",
    "stage184_check",
    "stage186_check",
    "stage190_check",
    "stage191_check",
    "stage192_check",
    "stage193_check",
    "stage194_check",
    "stage195_check",
    "stage196_check",
    "stage197_check",
    "stage198_check",
    "stage199_check",
    "stage200_check",
    "stage201_check",
    "stage202_check",
    "stage203_check",
    "stage204_check",
    "stage205_check",
    "stage206_check",
    "stage207_check",
    "stage209_check",
    "stage210_check",
    "stage212_check",
    "stage213_check",
    "stage214_check",
    "stage215_check",
    "stage217_check",
    "stage218_check",
    "stage219_check",
    "stage220_check",
    "stage221_check",
    "stage222_check",
    "stage223_check",
    "stage224_check",
    "stage224b_check",
    "stage225_check",
    "stage226_check",
    "stage227_check",
    "stage228_check",
    "stage229_check",
    "stage230_check",
    "stage231_check",
    "stage232_check",
    "stage233_check",
    "stage234_check",
    "stage235_check",
    "stage236_check",
    "stage237_check",
    "stage238_check",
    "stage239_check",
    "stage240_check",
    "stage241_check",
    "stage242_check",
    "stage243_check",
    "stage244_check",
    "stage245_check",
    "stage246_check",
    "stage247_check",
    "stage248_check",
    "stage249_check",
    "stage250_check",
    "stage252_check",
    "stage253_check",
    "stage254_check",
    "stage255_check",
    "stage256_check",
    "stage257_check",
    "stage258_check",
    "stage259_check",
    "stage260_check",
    "stage261_check",
    "stage262_check",
    "stage263_check",
    "stage264_check",
    "stage265_check",
    "stage266_check",
    "stage267_check",
    "stage268_check",
    "stage269_check",
    "stage270_check",
    "stage271_check",
    "stage272_check",
    "stage273_check",
    "stage274_check",
    "stage275_check",
    "stage276_check",
    "stage277_check",
    "stage278_check",
    "stage279_check",
    "stage280_check",
    "stage281_check",
    "stage282_check",
    "stage283_check",
    "stage284_check",
    "stage285_check",
    "stage286_check",
    "stage287_check",
    "stage288_check",
    "stage289_check",
    "stage290_check",
    "stage291_check",
    "stage292_check",
    "stage293_check",
    "stage294_check",
    "stage295_check",
    "stage296_check",
    "stage297_check",
    "stage298_check",
    "stage299_check",
    "stage300_check",
    "stage301_check",
    "stage302_check",
    "stage303_check",
    "stage304_check",
    "stage305_check",
    "stage306_check",
    "stage307_check",
    "stage308_check",
    "stage309_check",
    "stage310_check",
    "stage311_check",
    "stage312_check",
    "stage313_check",
    "stage314_check",
    "stage315_check",
    "stage316_check",
    "stage317_check",
    "stage318_check",
    "stage319_check",
    "stage320_check",
    "stage321_check",
    "stage322_check",
    "stage323_check",
    "stage324_check",
    "stage325_check",
    "stage326_check",
    "stage327_check",
    "stage328_check",
    "stage329_check",
    "stage330_check",
    "stage331_check",
    "stage332_check",
    "stage333_check",
    "stage334_check", "stage335_check",
    "stage336_check", "stage337_check", "stage338_check",
    "stage339_check", "stage340_check",
    "stage341_check", "stage342_check",
    "stage343_check", "stage344_check",
    "stage345_check", "stage346_check", "stage347_check",
    "stage348_check", "stage349_check", "stage350_check",
    "stage351_check", "stage353_check", "stage354_check",
    "stage360_check", "stage361_check",
    "stage362_check", "stage363_check", "stage364_check",
    "stage355_check", "stage356_check", "stage357_check",
    "stage358_check", "stage359_check",
    "stage365_check",
    "stage366_check", "stage367_check", "stage368_check",
    "stage369_check",
    "stage370_check",
    "stage371_check", "stage372_check",
    "stage373_check", "stage374_check", "stage375_check",
    "stage376_check", "stage377_check", "stage378_check",
    "stage379_check", "stage380_check", "stage381_check",
    "stage382_check", "stage383_check", "stage384_check",
    "stage385_check", "stage386_check", "stage387_check", "stage388_check",
    "stage389_check", "stage390_check", "stage391_check",
    "stage392_check", "stage393_check", "stage394_check",
    "stage395_check", "stage396_check", "stage397_check",
    "stage398_check",
    "stage399_check",
    "stage400_check",
    "stage401_check",
    "stage402_check",
    "stage404_check",
    "stage405_check",
    "stage406_check",
    "stage407_check",
    "stage408_check",
    "stage409_check",
    "stage410_check",
    "stage412_check",
    "stage413_check",
    "stage414_check",
    "stage415_check",
    "stage416_check",
    "stage418_check",
    "stage419_check",
    "stage420_check",
    "stage421_check",
    "stage422_check",
    "stage425_check",
    "stage426_check",
    "stage427_check",
    "stage428_check",
    "stage429_check",
    "stage430_check",
    "stage431_check",
    "stage432_check",
    "stage433_check",
    "stage434_check",
    "stage435_check",
    "stage436_check",
    "stage437_check",
    "stage438_check",
    "stage439_check",
    "stage440_check",
    "stage441_check",
    "stage442_check",
    "stage443_check",
    "stage444_check",
    "stage445_check",
    "stage448_check",
    "stage450_check",
    "stage451_check",
    "stage452_check",
    "stage453_check",
    "stage454_check",
    "stage455_check",
    "stage456_check",
    "stage457_check",
    "stage458_check",
    "stage459_check",
    "stage460_check",
    "stage461_check",
    "stage462_check",
    "stage463_check",
    "stage464_check",
    "stage465_check",
    "stage466_check",
    "stage467_check",
    "stage468_check",
    "stage469_check",
    "stage470_check",
    "stage471_check",
    "stage472_check",
    "stage473_check",
    "stage474_check", "stage475_check", "stage476_check", "stage477_check",
    "stage478_check", "stage479_check", "stage480_check",
    "stage481_check", "stage482_check", "stage483_check", "stage484_check", "stage485_check",
    "stage486_check", "stage487_check", "stage488_check", "stage489_check",   # 486 пропущен сессией 276 — добавлен сессией 278
    "stage490_check",   # этап 490: ученик в цикле (сессия 281)
    "stage491_check",   # этап 491: ночная школа и взгляд повтора (сессия 281)
    "stage492_check",   # этап 492: взгляд связки — память связей с одного показа (сессия 282)
    "stage493_check",   # этап 493: память состояния Коры — рекуррентное скрытое состояние (сессия 283)
    "stage494_check",   # этап 494: Мотор — нейросеть на машинном коде, порождённом программой (сессия 284)
    "stage495_check",   # этап 495: Внимание на Моторе — индукционные головки по окну 64 (сессия 285)
    "stage496_check",   # этап 496: Быстрое Внимание — слитые ядра окна и AVX2+FMA (сессия 286)
    "stage497_check",   # этап 497: Многоядерный сон Внимания — работники-процессы и среднее весов (сессия 287)
    "stage498_check",   # этап 498: Глубокий Поток — декодер-трансформер на ядрах Мотора, RMS-норма, градиенты (сессия 288)
    "stage499_check",   # этап 499: честная цель Башни, правило на масштабе, шов в Поток (сессия 289; внесён этапом 501 — прежде CI его не гнал)
    "stage500_check",   # этап 500: ядра «записанными блоками» (сессия 290; внесён этапом 501 — прежде CI его не гнал)
    "stage501_check",   # этап 501: живой опыт Башни — первый проход без круга, свой резервуар репетиции (сессия 291)
    "stage503_check",   # этап 503: скидка Кнезера–Ней в счёте Потока (сессия 292)
    "stage504_check",   # этап 504: опыт не ждёт медленного — подача опыта и нить круга Башни (сессия 293)
    "stage505_check",   # этап 505: память о человеке — обороты с человеком репетируются чаще сетевого текста (сессия 293)
    "stage506_check",   # этап 506: код стандартной библиотеки — источник опыта (сессия 293)
    "stage507_check",   # этап 507: дампа Википедии — источник опыта без лимита API (сессия 294)
    "stage508_check",   # этап 508: правило обучения на масштабе — пожизненный спад шага, распад матрицам (сессия 295)
    "stage509_check",   # этап 509: открытый словарь — подслова, выученные из опыта (сессия 296)
    "stage510_check",   # этап 510: голос Башни — собственное порождение обучаемой модели (сессия 296)
    "stage511_check",   # этап 511: позиция поверх кэша ключей — голос Башни без пересчёта окна (сессия 297)
    "stage512_check",   # этап 512: рост Башни — большая сеть, повторяющая поведение малой; живая модель растёт по отметкам жизни (сессия 297)
    "stage513_check",   # этап 513: Поток действует — обучаемая модель выбирает ходы мира и учится на исходе партии (сессия 298)
    "stage514_check",   # этап 514: Поток действует в диалоге — реакция человека судит оборот, исход учит модель (сессия 299)
    "stage515_check",   # этап 515: крестики-нолики — мир с соперником в том же контуре действия (сессия 299)
    "stage516_check",   # этап 516: обдумывание — выбор из кандидатов судьёй исхода, который обобщает (сессия 300)
    "stage517_check",   # этап 517: память разговора — голос модели отвечает по разговору, а не по одной фразе (сессия 301)
    "stage518_check",   # этап 518: пиксели картинки — токены Потока; голос модели видит само изображение (сессия 301)
    "stage519_check",   # этап 519: связи — вопрос в другой форме отвечает знанием из одного услышанного предложения (сессия 302)
    "stage520_check",   # этап 520: схемы связей — вывод по общему признаку и мера замещения рукописных ветвей (сессия 302)
    "stage521_check",   # этап 521: политика голоса — кто отвечает, решает бандит UCB1 на исходе оборота (сессия 303)
    "stage522_check",   # этап 522: живой шаг Башни — синхронный шаг модели на живом обороте; слияние круга прибавляет его, а не затирает (сессия 304)
    "stage523_check",   # этап 523: исход учит модель — запись исхода оборота шагает Башню синхронно; голос Башни по исходу в политике голоса (сессия 304)
    "stage528_check", "stage530_check",   # этап 528: опровержение — уверенно неверная проба самошколы судится «неудачен», политика её не пробует (сессия 305)
    "stage527_check",   # этап 527: жатва вопросов из услышанного — пул вопросов самошколы растёт с опытом (сессия 305)
    "stage526_check",   # этап 526: самошкола — во сне модель тренируется отвечать, проба судится учителем, урок — синхронный шаг (сессия 305)
    "stage525_check",   # этап 525: обдумывание голоса Башни — альтернативные начала судятся исходом (сессия 304)
    "stage524_check",   # этап 524: проба на свежей фразе — ограниченное исследование руки «башня» без доказательств; счёт не пробует (урок золота) (сессия 304)
    "stage560_check",   # этап 560: состав опыта решает схемы — кора копирует новые предметы из контекста, когда уроки нельзя заучить (300 предметов), и не копирует, когда можно (18) (сессия 319)
    "stage556_check", "stage557_check", "stage558_check",   # этап 556: память-кора — выученный вентиль «глубина или счёт» по скрытому состоянию коры (сессия 317)
    "stage561_check",   # этап 561: пища ума — диета источников, книги Gutenberg, живые диалоги Stack Exchange, подача по ролям (сессия 320)
    "stage562_check",   # этап 562: кора говорит сама — учитель читается корой как инструмент (демонстрация в заземлении), veto согласия ядра снято, пол пробы FLOOR_MIN, урок коры из удачного последствия (сессия 321)
    "stage563_check",   # этап 563: ум читает — прочитанное становится знанием (орган чтения, путь ответа «прочитано», вопросные слова из пар «вопрос -> ответ») (сессия 322)
    "stage564_check",   # этап 564: жизнь ума без человека (владение папкой ума, процесс жизни, передача, дневник) (сессия 323)
    "stage566_check",   # этап 566: кора ума растёт по опыту — лестница ширины и экспертов, рост без круга в полёте, голос по кэшу (сессия 325)
    "stage565_check",   # этап 565: школа чтения — ум сам учит кору выбирать ответ в заземлении уроками из пар памяти чтения (сессия 324)
    "stage555_check",   # этап 555: кора пользуется контекстом — граница внутри первого куска слова, сборка слова в прогнозе, формат DP3 (сессия 317)
    "stage554_check",   # этап 554: многоядерный сон ума — работники-процессы учат Башню ума одновременно, среднее весов, повтор живых шагов (сессия 316)
    "stage531_check", "stage532_check", "stage533_check", "stage534_check", "stage535_check", "stage536_check", "stage537_check", "stage538_check", "stage539_check", "stage540_check", "stage541_check", "stage542_check", "stage543_check", "stage545_check", "stage546_check", "stage547_check", "stage548_check", "stage549_check", "stage550_check", "stage551_check", "stage552_check", "stage553_check",   # этап 553: Башня ума слышит роли, знает факты и говорит — знаки ролей, школа окном урока, живой шаг, голос, анти-самоэхо (сессия 315); этап 552: потокобезопасный мотор — блок аргументов ядра свой у каждой нити (сессия 314); этап 551: куски и повтор — свой словарь строк Башни, произношение слов кусками BPE, кольцо повтора (сессия 314); этап 550: мозг ведёт — заземлённый голос и выученный порог (сессия 313); этап 538: глубокий взгляд ума — Башня как орган ума (сессия 309); этап 531: второй взгляд ума — обучаемые векторы предметов, перенос по кусочкам слова, состязание взглядов и смесь (сессия 307)
)


def stage_module(number: int) -> str:
    """Номер этапа -> имя его модуля проверок (stage<N>_check).

    Кирпичик яруса «окно контроля» (этап 352): незнакомый номер —
    честная ошибка KeyError с именем ожидаемого модуля — молчаливое
    «проверили, всё хорошо» без самого модуля запрещено.
    """
    name = "stage{}_check".format(number)
    if name not in STAGE_MODULES:
        raise KeyError("модуля проверок этапа {} нет ({} не в STAGE_MODULES)".format(
            number, name))
    return name


def pick_stages(spec: str) -> List[str]:
    """Строка «351» / «345,350» / «345-351» -> имена модулей проверок.

    Ярус «окно контроля» (этап 352): перечисление и диапазон — язык
    самих отчётов этапов («контроли 345–348 побитово прежние»),
    поэтому окно задаётся той же записью. Порядок сохраняется
    как в строке; пустая строка и пустой диапазон — ошибка.

    Сессия 218 (рана окна): у ряда этапов НЕТ своего модуля
    (проверки живут в соседнем — например, 352 в 353, 417 в 416),
    и диапазон «403-422» честным был лишь в отчётах: на деле —
    ОТКАЗ «модуля этапа 403 нет». Диапазон теперь ПРОПУСКАЕТ
    отсутствующие номера (и честно называет их одной строкой);
    одиночное «--stage 403» по-прежнему отказ громко — там нет
    диапазона, значит назван конкретный этап, и его отсутствие
    обязано звучать ошибкой, а не тишиной.
    """
    names: List[str] = []
    skipped: List[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            first, last = part.split("-", 1)
            for number in range(int(first), int(last) + 1):
                if ("stage{}_check".format(number) in STAGE_MODULES):
                    names.append("stage{}_check".format(number))
                else:
                    skipped.append(number)
        else:
            names.append(stage_module(int(part)))
    if not names:
        raise ValueError("пустое окно контроля: {}".format(spec))
    if skipped:
        print("Диапазон {} пропустил этапы без модулей: {} "
              "(их проверки живут в соседних модулях).".format(
                  spec, ", ".join(str(one) for one in skipped)))
    return names


def run_stage_checks(modules: Optional[List[str]] = None) -> None:
    """Запускает проверки модулей этапов (по умолчанию — всех).

    Этап 352 (трёхъярусная система проверок): modules — окно контроля
    (подмножество STAGE_MODULES, выборки pick_stages); полное множество
    гоняет только CI (selfcheck.py --full).

    Этап 235 (спящий баг порядка, найден живым прогоном): проверки
    этапов изолируют свои live-запуски правкой AGI_DATA и снимают
    переменную в finally ШЕСТЬЮ разными шаблонами (del, pop,
    if saved ...) — часть шаблонов теряет ОБЩУЮ папку selfcheck,
    и все последующие live-проверки пишут в data/ репозитория
    (чужие данные ломают их сценарии). Лечение в одном месте:
    перед каждым модулем AGI_DATA восстанавливается на общую папку
    selfcheck — внутри модуля правила прежние, порядок модулей
    перестаёт влиять на их исход.
    """
    import os

    import checklib

    shared = os.environ.get("AGI_DATA")
    for name in (STAGE_MODULES if modules is None else modules):
        if shared:
            os.environ["AGI_DATA"] = shared
        importlib.import_module(name).run_all()
