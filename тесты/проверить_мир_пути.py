#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки path-sensitive provenance и bounded widening на MIR CFG."""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bootstrap"))
sys.path.insert(0, str(ROOT / "тесты"))

from main import подготовить  # noqa: E402
from мир import построить_МИР  # noqa: E402
from пути_займов_мир import анализировать_модуль  # noqa: E402
from проверка_конфликтов_мир import (  # noqa: E402
    анализировать_модуль as анализировать_конфликты,
    _карта_живости_по_путям,
)
from живость_ссылок_по_путям_мир import анализировать_модуль as анализировать_живость_по_путям  # noqa: E402
from проверить_мир_происхождение import synthetic_cfg_merge  # noqa: E402
from общее import ОшибкаМиюр  # noqa: E402
from мир_модель import БазовыйБлокМИР, ЗавершениеМИР  # noqa: E402

УСПЕХОВ = 0


def require(condition: bool, message: str):
    global УСПЕХОВ
    if not condition:
        raise AssertionError(message)
    УСПЕХОВ += 1
    print("[УСПЕХ] " + message, flush=True)


def загрузить(относительный: str):
    _, _, ir = подготовить(str(ROOT / относительный))
    return построить_МИР(ir).типизированная_модель


def функция(отчёт, имя: str):
    return next(x for x in отчёт["функции"] if x["имя"] == имя)


def блок(функция_отчёта, номер: int):
    return next(x for x in функция_отчёта["блоки"] if x["блок"] == номер)


def main() -> int:
    модель = synthetic_cfg_merge()
    отчёт = анализировать_модуль(модель)
    fn = функция(отчёт, "слияние")
    merge = блок(fn, 3)
    require(отчёт["формат"] == "миюр-пути-займов" and отчёт["версия"] == "0.1",
            "path-state анализ публикует отдельную версионированную схему")
    require(merge["вариантов_на_входе"] == 2 and not merge["потеряна_точность"],
            "слияние двух ветвей сохраняет два раздельных состояния без widening")

    # At B3, branch A carries LoanId(1), branch B carries LoanId(2); neither
    # path state contains the sibling branch's loan.
    snapshots = next(x for x in merge["позиции"] if x["позиция"] == 0)["варианты"]
    sources = {
        frozenset(
            источник["loan_id"]
            for local in вариант["ссылочные_локали"]
            for источник in local["источники"]
            if источник["вид"] == "заём"
        )
        for вариант in snapshots
    }
    require(frozenset({1}) in sources and frozenset({2}) in sources,
            "LocalId на merge хранит альтернативы LoanId раздельно для каждой ветви")
    require(all(not ({1, 2} <= set(вариант["займы_в_состоянии"])) for вариант in snapshots),
            "взаимоисключающие LoanId не считаются сосуществующими в одном варианте")

    # The conflict diagnostic pass may now discard pairs absent on all complete
    # path variants, but keeps the diagnostic as a non-blocking experiment.
    конфликт = анализировать_конфликты(модель)
    require(конфликт["статистика"]["конфликтов"] == 0,
            "взаимоисключающие займы двух ветвей не создают ложный конфликт на merge")
    require(конфликт["статистика"]["исключено_несовместимых_по_путям"] > 0,
            "конфликтный анализ считает пары, исключённые path-state проверкой")

    # Conflict analysis consumes the path-sensitive backward live sets, not
    # the function-wide union from the legacy may-liveness report.
    path_live = анализировать_живость_по_путям(модель)
    live_map = _карта_живости_по_путям(функция(path_live, "слияние"))
    branch_variants = live_map[(3, 0)]
    require(len(branch_variants) == 2
            and {tuple(sorted(x["займы_до"])) for x in branch_variants} == {(1,), (2,)},
            "карта конфликтного анализа хранит живые LoanId отдельно по каждому CFG-пути")
    require(all(x["полнота"] for x in branch_variants),
            "путь считается полным только при полном path-state и liveness покрытии")

    # With a deliberately tiny cap, the analysis widens to one conservative
    # union state and explicitly marks the loss of path precision.
    widened = анализировать_модуль(модель, лимит_вариантов=1)
    widened_merge = блок(функция(widened, "слияние"), 3)
    require(widened_merge["вариантов_на_входе"] == 1 and widened_merge["потеряна_точность"],
            "превышение лимита объединяет альтернативы и помечает потерю точности")
    widened_state = next(x for x in widened_merge["позиции"] if x["позиция"] == 0)["варианты"][0]
    require({1, 2}.issubset(set(widened_state["займы_в_состоянии"])),
            "widening сохраняет консервативное объединение всех источников")

    # Precision loss must flow to successors. A later block must never treat
    # the widened state as if it were path-complete.
    исходная_функция = модель.функции[0]
    исходные_блоки = list(исходная_функция.блоки)
    исходные_блоки[3] = replace(
        исходные_блоки[3], завершение=ЗавершениеМИР("переход", цель=4), преемники=(4,)
    )
    исходные_блоки.append(БазовыйБлокМИР(4, (), ЗавершениеМИР("возврат"), (3,), ()))
    модель_с_преемником = replace(
        модель, функции=(replace(исходная_функция, блоки=tuple(исходные_блоки)),)
    )
    после_widening = анализировать_модуль(модель_с_преемником, лимит_вариантов=1)
    require(блок(функция(после_widening, "слияние"), 4)["потеряна_точность"],
            "признак widening распространяется к последующим блокам CFG")

    # A loop reaches a stable finite state set. The test also exercises a CFG
    # back edge rather than a linear-only path.
    loop_model = загрузить("примеры/nll_нативный_управление.дмю")
    loop = анализировать_модуль(loop_model)
    loop_fn = функция(loop, "главная")
    require(len(loop_fn["достижимые_блоки"]) == 7,
            "path-state dataflow проходит ветви и обратное ребро цикла")
    require(loop_fn["статистика"]["обработок_блоков"] >= loop_fn["статистика"]["достижимых_блоков"],
            "worklist повторно обрабатывает блоки до устойчивого состояния")

    # No-reference programs and all checked-in source files must remain valid.
    hello = анализировать_модуль(загрузить("примеры/привет.дмю"))
    require(hello["статистика"]["вариантов_состояния"] > 0,
            "программа без займов получает одно пустое состояние пути")

    sources = sorted((ROOT / "примеры").glob("*.дмю"))
    sources += sorted((ROOT / "тесты").glob("*.дмю"))
    sources.append(ROOT / "компилятор" / "миюр.дмю")
    for source in sources:
        report = анализировать_модуль(загрузить(str(source.relative_to(ROOT))), лимит_вариантов=32)
        require(report["формат"] == "миюр-пути-займов",
                f"path-state анализ работает для {source.relative_to(ROOT)}")

    try:
        анализировать_модуль(модель, лимит_вариантов=0)
    except ОшибкаМиюр:
        require(True, "нулевой лимит вариантов отвергается с русской ошибкой")
    else:
        require(False, "нулевой лимит вариантов должен быть отклонён")

    cli = subprocess.run(
        [sys.executable, str(ROOT / "bootstrap" / "main.py"), "пути",
         "примеры/повторное_заимствование.дмю", "--формат", "json"],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=90,
    )
    require(cli.returncode == 0, "CLI «миюр пути --формат json» успешно завершается")
    data = json.loads(cli.stdout)
    require(data["формат"] == "миюр-пути-займов" and data["режим"] == "ограниченный_дизъюнктивный_forward_may",
            "CLI экспортирует альтернативные CFG-состояния в документированном JSON")

    print(f"\nMIR Path States: {УСПЕХОВ}/{УСПЕХОВ} проверок пройдено.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.TimeoutExpired as exc:
        print(f"[ОШИБКА] превышен лимит времени: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except AssertionError as exc:
        print(f"[ОШИБКА] {exc}", file=sys.stderr)
        raise SystemExit(1)
