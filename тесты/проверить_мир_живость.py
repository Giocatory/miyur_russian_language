#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки backward may-liveness LoanId на типизированном MIR CFG."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bootstrap"))
sys.path.insert(0, str(ROOT / "тесты"))

from main import подготовить  # noqa: E402
from мир import построить_МИР  # noqa: E402
from живость_займов_мир import анализировать_модуль  # noqa: E402
from проверить_мир_происхождение import (  # noqa: E402
    synthetic_cfg_merge, synthetic_return_reference,
)
from мир_модель import (  # noqa: E402
    LoanId, ЗаёмМИР, МестоМИР, ОператорМИР, ВидОперацииМИР,
    ЗавершениеМИР, БазовыйБлокМИР, ЛокальМИРТипизированная,
    ФункцияМИРТипизированная, МодульМИРТипизированный,
)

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


def загрузить_текст(исходник: str):
    with tempfile.TemporaryDirectory(prefix="миюр_живость_") as каталог:
        путь = Path(каталог) / "проверка.дмю"
        путь.write_text(исходник, encoding="utf-8")
        _, _, ir = подготовить(str(путь))
        return построить_МИР(ir).типизированная_модель


def функция(отчёт, имя: str):
    return next(x for x in отчёт["функции"] if x["имя"] == имя)


def блок(функция_отчёта, номер: int):
    return next(x for x in функция_отчёта["блоки"] if x["блок"] == номер)


def synthetic_unused_loan():
    """Заём создан, но ссылка нигде не читается и не возвращается."""
    локали = (
        ЛокальМИРТипизированная(0, 0, "владелец", "строка", True, False, "тест"),
    )
    место = МестоМИР("место", "строка", корень=0)
    заём = ЗаёмМИР(LoanId(0), 0, место, False)
    создать = ОператорМИР(
        ВидОперацииМИР.ЗАИМСТВОВАТЬ, "&строка", результат=0,
        место=место, заём=заём,
    )
    функция_мир = ФункцияМИРТипизированная(
        "неиспользуемый", "ничто", (), локали,
        (БазовыйБлокМИР(0, (создать,), ЗавершениеМИР("возврат"), (), ()),), 0,
    )
    return МодульМИРТипизированный("<неиспользуемый заём>", (функция_мир,))


def main() -> int:
    # 1–3. A borrow is live after its creation and through its return use,
    # but it is not live before it exists or after the terminator.
    returned = анализировать_модуль(synthetic_return_reference())
    ф = функция(returned, "вернуть_ссылку")
    b0 = блок(ф, 0)
    точка_создания = next(x for x in b0["позиции"] if x["позиция"] == 0)
    точка_терминатора = next(x for x in b0["позиции"] if x["позиция"] == 1)
    require(точка_создания["живые_займы_до"] == [],
            "LoanId не считается живым до инструкции создания займа")
    require(точка_создания["живые_займы_после"] == [0],
            "заём жив сразу после создания, если его значение используется")
    require(точка_терминатора["живые_займы_до"] == [0]
            and точка_терминатора["живые_займы_после"] == [],
            "возвращаемая ссылка удерживает заём до терминатора, но не после него")

    # 4. A loan with no uses is reported as unused and never live.
    unused = анализировать_модуль(synthetic_unused_loan())
    unused_fn = функция(unused, "неиспользуемый")
    require(unused_fn["статистика"]["неиспользуемых_займов"] == 1,
            "неиспользуемый заём распознаётся как не имеющий живых точек")
    require(unused_fn["займы"][0]["жив_где_либо"] is False,
            "неиспользуемый LoanId не попадает в LiveLoanIn/Out")

    # A function with no borrow operations produces empty live-loan sets.
    no_loans = анализировать_модуль(загрузить("примеры/привет.дмю"))
    require(no_loans["статистика"]["займов"] == 0
            and no_loans["статистика"]["живых_займов"] == 0,
            "программа без ссылок корректно получает пустые live-наборы")

    # 5–7. Merged provenance propagates liveness backwards. The conservative
    # may-analysis can over-approximate across sibling branches; this is stated
    # explicitly in the report and is not used for conflict rejection yet.
    merged = анализировать_модуль(synthetic_cfg_merge())
    merge_fn = функция(merged, "слияние")
    merge_block = блок(merge_fn, 3)
    require(merge_block["живые_займы_на_входе"] == [1, 2],
            "на блоке слияния LiveLoanIn объединяет источники обеих ветвей")
    require(блок(merge_fn, 1)["живые_займы_на_выходе"] == [1, 2]
            and блок(merge_fn, 2)["живые_займы_на_выходе"] == [1, 2],
            "may-liveness консервативно распространяет оба источника к предшественникам")
    require("may-анализом" in " ".join(merged["ограничения"]),
            "отчёт явно предупреждает о возможном завышении на слияниях ветвей")

    # Loan 0 is used to initialize the reference local, then that local is
    # overwritten on both branches; the old source must not stay live after it.
    block0 = блок(merge_fn, 0)
    после_привязки = next(x for x in block0["позиции"] if x["позиция"] == 2)
    require(0 not in после_привязки["живые_займы_после"],
            "перезаписанный исходный LoanId перестаёт быть живым после последнего use")

    # 8–9. Child loans keep parent loans alive and explicitly mark them as
    # suspended while the child remains live.
    reborrow = анализировать_модуль(загрузить("примеры/повторное_заимствование.дмю"))
    reborrow_fn = функция(reborrow, "главная")
    parent_suspension = [
        точка for б in reborrow_fn["блоки"] for точка in б["позиции"]
        if 1 in точка["живые_займы_после"]
        and {"вид": "заём", "loan_id": 0} in точка["приостановленные_родители_до"]
    ]
    require(bool(parent_suspension),
            "живой дочерний reborrow удерживает и помечает родительский LoanId")
    nested = [
        точка for б in reborrow_fn["блоки"] for точка in б["позиции"]
        if 3 in точка["живые_займы_после"] or 4 in точка["живые_займы_после"]
    ]
    require(any(2 in точка["живые_займы_после"] for точка in nested),
            "вложенные reborrow-теги транзитивно удерживают родительский LoanId")

    # Shared parents are retained but not suspended by shared reborrows.
    shared_parent = анализировать_модуль(загрузить_текст('''функция главная() -> цел:
    пусть число = 7
    пусть родитель: &цел = &число
    пусть ребёнок: &цел = &родитель
    печать(родитель)
    печать(ребёнок)
    вернуть 0
'''))
    shared_fn = функция(shared_parent, "главная")
    require(any(
        {"вид": "заём", "loan_id": 0} in точка["удерживаемые_родители_до"]
        and {"вид": "заём", "loan_id": 0} not in точка["приостановленные_родители_до"]
        for б in shared_fn["блоки"] for точка in б["позиции"]
    ), "shared reborrow удерживает, но не приостанавливает общий родительский заём")

    # 10. An external parameter remains an external source through a child loan.
    param = анализировать_модуль(
        загрузить("примеры/повторное_заимствование_параметров.дмю")
    )
    param_fn = функция(param, "обновить_пару")
    require(any(
        {"вид": "внешний_параметр", "local_id": 0} in точка["живые_источники_до"]
        for б in param_fn["блоки"] for точка in б["позиции"]
    ), "живость сохраняет внешний ссылочный параметр как отдельный источник")

    # 11. CFG with a back edge reaches a stable fixed point.
    loop = анализировать_модуль(загрузить("примеры/nll_нативный_управление.дмю"))
    loop_fn = функция(loop, "главная")
    require(loop_fn["статистика"]["обработок_блоков"] > loop_fn["статистика"]["достижимых_блоков"],
            "обратный проход завершает worklist-анализ CFG с циклом")
    b0 = блок(loop_fn, 0)
    b3 = блок(loop_fn, 3)
    require(2 not in b0["живые_займы_на_входе"]
            and 2 not in b0["живые_займы_на_выходе"]
            and 2 not in b3["живые_займы_на_входе"]
            and 2 in b3["живые_займы_на_выходе"],
            "заём, созданный после ветвления, не протекает назад к предшественникам и становится живым после def")

    # 12. Public CLI exposes a JSON schema and a readable text summary.
    cli_json = subprocess.run(
        [sys.executable, str(ROOT / "bootstrap" / "main.py"), "живость",
         "примеры/повторное_заимствование.дмю", "--формат", "json"],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=90,
    )
    require(cli_json.returncode == 0, "русская команда «миюр живость --формат json» запускается")
    cli_report = json.loads(cli_json.stdout)
    require(cli_report["формат"] == "миюр-живость-займов" and cli_report["версия"] == "0.2",
            "CLI выдаёт версионированную схему MIR Loan Liveness")
    cli_text = subprocess.run(
        [sys.executable, str(ROOT / "bootstrap" / "main.py"), "живость",
         "примеры/повторное_заимствование.дмю"],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=90,
    )
    require(cli_text.returncode == 0 and "LiveLoanIn=" in cli_text.stdout,
            "текстовый отчёт CLI показывает LiveLoanIn/Out")

    print(f"\nMIR Loan Liveness: {УСПЕХОВ}/{УСПЕХОВ} проверок пройдено.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.TimeoutExpired as exc:
        print(f"[ОШИБКА] проверка превысила лимит времени: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except AssertionError as exc:
        print(f"[ОШИБКА] {exc}", file=sys.stderr)
        raise SystemExit(1)
