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
)


def run_stage_checks() -> None:
    """Запускает проверки всех модулей этапов из STAGE_MODULES.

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
    for name in STAGE_MODULES:
        if shared:
            os.environ["AGI_DATA"] = shared
        importlib.import_module(name).run_all()
