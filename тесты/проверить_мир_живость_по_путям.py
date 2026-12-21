#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки path-sensitive backward liveness ссылочных LocalId и SSA."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bootstrap"))
sys.path.insert(0, str(ROOT / "тесты"))

from main import подготовить  # noqa: E402
from мир import построить_МИР  # noqa: E402
from живость_ссылок_по_путям_мир import анализировать_модуль  # noqa: E402
from проверить_мир_происхождение import (  # noqa: E402
    synthetic_cfg_merge,
    synthetic_return_reference,
)
from общее import ОшибкаМиюр  # noqa: E402

УСПЕХОВ = 0


def require(condition: bool, message: str):
    global УСПЕХОВ
    if not condition:
        raise AssertionError(message)
    УСПЕХОВ += 1
    print("[УСПЕХ] " + message, flush=True)


def загрузить(путь: str):
    _, _, ir = подготовить(str(ROOT / путь))
    return построить_МИР(ir).типизированная_модель


def функция(отчёт, имя="главная"):
    return next(x for x in отчёт["функции"] if x["имя"] == имя)


def блок(отчёт_функции, номер):
    return next(x for x in отчёт_функции["блоки"] if x["блок"] == номер)


def вариант(отчёт_блока, номер=0):
    return next(x for x in отчёт_блока["вариантов"] if x["вариант"] == номер)


def main() -> int:
    # 1. Schema explicitly identifies the path-product backward dataflow.
    branch = анализировать_модуль(synthetic_cfg_merge())
    require(
        branch["формат"] == "миюр-живость-ссылок-по-путям" and branch["версия"] == "0.1",
        "живость ссылок по путям публикует отдельную версионированную схему отчёта",
    )
    require(
        branch["режим"] == "backward_may_on_cfg_path_state_product",
        "отчёт объявляет обратный may-анализ произведения CFG × состояние пути",
    )

    # 2–5. At the merge, reference LocalId 3 is live on both variants, but the
    # source LoanId is distinct. Neither sibling loan leaks into the other path.
    merged = функция(branch, "слияние")
    merge_block = блок(merged, 3)
    require(len(merge_block["вариантов"]) == 2,
            "слияние CFG представлено двумя вариантами графа состояний")
    v0 = вариант(merge_block, 0)
    v1 = вариант(merge_block, 1)
    origins = {tuple(v0["LiveLoanIn"]), tuple(v1["LiveLoanIn"])}
    require(origins == {(1,), (2,)},
            "каждая ветвь слияния сохраняет только собственный живой LoanId")
    require(v0["LiveLocalIn"] == [3] and v1["LiveLocalIn"] == [3],
            "один ссылочный LocalId отслеживается отдельно в обеих альтернативах")
    require(v0["полнота_путей"] and v1["полнота_путей"],
            "ветви без widening сохраняют полное покрытие путей")
    require(v0["переходы"] == [] and v1["переходы"] == [],
            "конечные варианты слияния не имеют исходящих рёбер произведения")

    # 6–7. The first branch redefines LocalId 3 before any use of its incoming
    # value, so the initial LoanId 0 is dead at branch entry and LoanId 1 is live
    # only after its own borrow is created.
    branch_a = вариант(блок(merged, 1))
    branch_b = вариант(блок(merged, 2))
    require(branch_a["LiveLoanIn"] == [] and branch_b["LiveLoanIn"] == [],
            "перезаписанное входное значение ссылки мёртво на входе обеих ветвей")
    a_borrow = next(x for x in branch_a["позиции"] if x["операция"] == "заимствовать")
    b_borrow = next(x for x in branch_b["позиции"] if x["операция"] == "заимствовать")
    require(a_borrow["живые_после"]["живые_loan_id"] == [1]
            and b_borrow["живые_после"]["живые_loan_id"] == [2],
            "новый заём ветви становится живым после инструкции заимствования")

    # 8. Loan created in the common predecessor is alive only as an SSA
    # temporary up to the reference-local binding and is killed at later defs.
    common = вариант(блок(merged, 0))
    borrow0 = next(x for x in common["позиции"] if x["операция"] == "заимствовать")
    bind0 = next(x for x in common["позиции"] if x["операция"] == "объявить_локаль")
    require(borrow0["живые_до"]["живые_loan_id"] == []
            and borrow0["живые_после"]["живые_loan_id"] == [0],
            "результат заимствования жив как временное SSA-значение сразу после создания")
    require(0 in bind0["живые_до"]["живые_loan_id"]
            and 0 not in bind0["живые_после"]["живые_loan_id"],
            "LoanId ссылки, перезаписанной на всех продолжениях, завершается после связывания")

    # 9. Copies transfer liveness from the source LocalId to the destination;
    # the loan survives the source's last use because another alias remains live.
    copied = функция(анализировать_модуль(загрузить("примеры/копирование_общих_ссылок.дмю")))
    copied_points = [p for b in copied["блоки"] for v in b["вариантов"] for p in v["позиции"]]
    require(any(
        p["живые_до"]["живые_local_id"] == [3]
        and p["живые_до"]["живые_loan_id"] == [0]
        for p in copied_points
    ), "копия ссылки остаётся живой через целевой LocalId после завершения прежних псевдонимов")
    require(any(
        p["живые_после"]["живые_loan_id"] == []
        and p["живые_до"]["живые_loan_id"] == [0]
        for p in copied_points
    ), "последнее использование псевдонима завершает заём на данном пути")

    # 10. Returning a reference keeps its SSA loan live at the terminator.
    returned = функция(анализировать_модуль(synthetic_return_reference()), "вернуть_ссылку")
    term = вариант(блок(returned, 0))["завершение"]
    require(term["живые_до_терминатора"]["живые_loan_id"] == [0],
            "терминатор возврата удерживает исходное ссылочное SSA-значение живым")
    require(term["живые_до_терминатора"]["живые_ssa"] == [0],
            "терминатор возврата указывает точное живое SSA-значение")

    # 11. Loops are solved on the product graph until a fixed point.
    loop = функция(анализировать_модуль(загрузить("примеры/nll_нативный_управление.дмю")))
    require(loop["статистика"]["обработок_узлов"] > loop["статистика"]["узлов_графа_состояний"],
            "обратная рабочая очередь повторно посещает узлы через обратные рёбра CFG")

    # 12. Widening is conservative and marked in the report.
    widened = функция(анализировать_модуль(synthetic_cfg_merge(), лимит_вариантов=1), "слияние")
    widened_merge = блок(widened, 3)
    require(len(widened_merge["вариантов"]) == 1
            and not widened_merge["вариантов"][0]["полнота_путей"],
            "узел после widening явно сообщает о неполной точности путей")
    require({1, 2}.issubset(set(widened_merge["вариантов"][0]["LiveLoanIn"])),
            "widening консервативно объединяет живые источники займов")

    # 13. No-reference program, all shipped .дмю examples and self-host source.
    hello = функция(анализировать_модуль(загрузить("примеры/привет.дмю")))
    require(all(not v["LiveLoanIn"] and not v["LiveLoanOut"]
                for b in hello["блоки"] for v in b["вариантов"]),
            "программа без ссылок получает пустые множества живых LoanId")
    sources = sorted((ROOT / "примеры").glob("*.дмю"))
    sources += sorted((ROOT / "тесты").glob("*.дмю"))
    for source in sources:
        report = анализировать_модуль(загрузить(str(source.relative_to(ROOT))))
        require(report["формат"] == "миюр-живость-ссылок-по-путям",
                f"анализ живости по путям принимает {source.relative_to(ROOT)}")

    # 14. Bad variant limits are rejected.
    for bad in (0, -1, 4097, True):
        try:
            анализировать_модуль(synthetic_cfg_merge(), лимит_вариантов=bad)
        except ОшибкаМиюр:
            require(True, f"недопустимый лимит состояний пути {bad!r} отклоняется")
        else:
            require(False, f"недопустимый лимит состояний пути {bad!r} должен быть отклонён")

    # 15. Russian CLI JSON/text interfaces.
    cli_json = subprocess.run(
        [sys.executable, str(ROOT / "bootstrap" / "main.py"), "живость-путей",
         "примеры/повторное_заимствование.дмю", "--формат", "json"],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=120,
    )
    require(cli_json.returncode == 0, "русская команда «миюр живость-путей --формат json» работает")
    exported = json.loads(cli_json.stdout)
    require(exported["формат"] == "миюр-живость-ссылок-по-путям" and exported["версия"] == "0.1",
            "CLI экспортирует схему path-sensitive живости")
    cli_text = subprocess.run(
        [sys.executable, str(ROOT / "bootstrap" / "main.py"), "живость-путей",
         "примеры/повторное_заимствование.дмю"],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=120,
    )
    require(cli_text.returncode == 0 and "живые LocalId на входе" in cli_text.stdout
            and "живые LoanId на входе" in cli_text.stdout,
            "текстовый отчёт показывает живые локали и займы для каждого варианта пути")

    print(f"\nЖивость ссылок по путям MIR: {УСПЕХОВ}/{УСПЕХОВ} проверок пройдено.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.TimeoutExpired as exc:
        print(f"[ОШИБКА] превышен лимит времени теста: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except AssertionError as exc:
        print(f"[ОШИБКА] {exc}", file=sys.stderr)
        raise SystemExit(1)
