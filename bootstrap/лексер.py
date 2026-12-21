# Лексер языка миюр. Отступы — как в Python, ключевые слова — русские.
from общее import (
    Лексема, ОшибкаМиюр, КЛЮЧЕВЫЕ,
    Т_КОНЕЦ, Т_ПЕРЕВОД, Т_ОТСТУП, Т_СНЯТИЕ, Т_ИМЯ, Т_ЦЕЛ, Т_ВЕЩ, Т_СТРОКА,
    Т_ПЛЮС, Т_МИНУС, Т_УМНОЖИТЬ, Т_ДЕЛИТЬ, Т_ОСТАТОК,
    Т_РАВНО, Т_РАВНО_РАВНО, Т_НЕ_РАВНО, Т_МЕНЬШЕ, Т_МЕНЬШЕ_РАВНО,
    Т_БОЛЬШЕ, Т_БОЛЬШЕ_РАВНО, Т_ПЛЮС_РАВНО, Т_МИНУС_РАВНО,
    Т_УМНОЖИТЬ_РАВНО, Т_ДЕЛИТЬ_РАВНО, Т_ДВОЕТОЧИЕ, Т_ЗАПЯТАЯ, Т_ТОЧКА,
    Т_ЛЕВАЯ_СКОБКА, Т_ПРАВАЯ_СКОБКА, Т_ЛЕВАЯ_КВАДРАТ, Т_ПРАВАЯ_КВАДРАТ,
    Т_СТРЕЛКА, Т_АМПЕРСАНД, Т_ИСТИНА, Т_ЛОЖЬ,
)


class Лексер:
    def __init__(self, исходник: str, имя_файла: str = ""):
        self.s = исходник
        self.n = len(исходник)
        self.i = 0
        self.строка = 1
        self.столбец = 1
        self.файл = имя_файла
        self.токены: list[Лексема] = []
        self.отступы = [0]
        self.глубина = 0
        self.в_начале = True

    def ошибка(self, сообщение: str, строка: int = None, столбец: int = None):
        raise ОшибкаМиюр(сообщение, строка or self.строка, столбец or self.столбец, self.файл)

    def добавить(self, вид: int, текст: str = "", строка: int = None, столбец: int = None):
        self.токены.append(Лексема(вид, текст, строка if строка is not None else self.строка,
                                   столбец if столбец is not None else self.столбец))

    def текущий(self) -> str:
        return self.s[self.i] if self.i < self.n else "\0"

    def посмотреть(self, смещение: int = 1) -> str:
        j = self.i + смещение
        return self.s[j] if j < self.n else "\0"

    def шаг(self):
        if self.i < self.n:
            if self.s[self.i] == "\n":
                self.строка += 1
                self.столбец = 1
            else:
                self.столбец += 1
            self.i += 1

    def это_имя(self, c: str) -> bool:
        return c.isalpha() or c == "_" or ord(c) >= 128

    def это_продолжение(self, c: str) -> bool:
        return self.это_имя(c) or c.isdigit()

    def разобрать(self) -> list[Лексема]:
        while self.i < self.n:
            if self.в_начале and self.глубина == 0:
                if self.обработать_отступ():
                    continue
                if self.i >= self.n:
                    break
                self.в_начале = False
            c = self.текущий()
            if c == "\0":
                break
            if c == "\n":
                if self.глубина == 0:
                    self.добавить(Т_ПЕРЕВОД)
                    self.шаг()
                    self.в_начале = True
                else:
                    self.шаг()
                continue
            if c in " \t\r":
                if c == "\t":
                    self.ошибка("табуляция в коде запрещена; используйте пробелы")
                self.шаг()
                continue
            if c == "#":
                while self.i < self.n and self.текущий() != "\n":
                    self.шаг()
                continue
            if c == '"':
                self.разобрать_строку()
                continue
            if c.isdigit():
                self.разобрать_число()
                continue
            if self.это_имя(c):
                self.разобрать_имя()
                continue
            self.разобрать_оператор()
        self.завершить()
        return self.токены

    def обработать_отступ(self) -> bool:
        начало_строки = self.строка
        начало_столбца = self.столбец
        пока = 0
        while self.i < self.n and self.текущий() == " ":
            пока += 1
            self.шаг()
        if self.i >= self.n:
            return False
        c = self.текущий()
        if c == "\n" or c == "#":
            # пустая строка или комментарий — отступ не действует
            while self.i < self.n and self.текущий() != "\n":
                self.шаг()
            if self.i < self.n:
                self.шаг()
            self.в_начале = True
            return True
        верх = self.отступы[-1]
        if пока > верх:
            self.отступы.append(пока)
            self.добавить(Т_ОТСТУП, "", начало_строки, начало_столбца)
        elif пока < верх:
            while len(self.отступы) > 1 and пока < self.отступы[-1]:
                self.отступы.pop()
                self.добавить(Т_СНЯТИЕ, "", начало_строки, начало_столбца)
            if пока != self.отступы[-1]:
                self.ошибка("неверный отступ", начало_строки, начало_столбца)
        return False

    def разобрать_строку(self):
        стр = self.строка
        стл = self.столбец
        self.шаг()  # "
        части = []
        while self.i < self.n:
            c = self.текущий()
            if c == '"':
                self.шаг()
                self.добавить(Т_СТРОКА, "".join(части), стр, стл)
                return
            if c == "\n":
                self.ошибка("незакрытая строка", стр, стл)
            if c == "\\":
                self.шаг()
                e = self.текущий()
                if e == "n": части.append("\n"); self.шаг()
                elif e == "t": части.append("\t"); self.шаг()
                elif e == "r": части.append("\r"); self.шаг()
                elif e == "0": self.ошибка("нулевой байт в строках пока не поддерживается; используйте обычные Unicode-символы", стр, стл)
                elif e == "\\": части.append("\\"); self.шаг()
                elif e == '"': части.append('"'); self.шаг()
                elif e == "'": части.append("'"); self.шаг()
                else: self.ошибка("неизвестная escape-последовательность \\" + e)
            else:
                части.append(c)
                self.шаг()
        self.ошибка("незакрытая строка", стр, стл)

    def разобрать_число(self):
        стр = self.строка
        стл = self.столбец
        нач = self.i
        if self.текущий() == "0" and self.посмотреть() in "xX":
            self.шаг()
            self.шаг()
            if not (self.текущий().isdigit() or self.текущий().lower() in "abcdef"):
                self.ошибка("после 0x ожидались шестнадцатеричные цифры")
            while self.текущий().isdigit() or self.текущий().lower() in "abcdef":
                self.шаг()
            self.добавить(Т_ЦЕЛ, self.s[нач:self.i], стр, стл)
            return
        while self.текущий().isdigit():
            self.шаг()
        есть_точка = False
        if self.текущий() == "." and self.посмотреть().isdigit():
            есть_точка = True
            self.шаг()
            while self.текущий().isdigit():
                self.шаг()
        self.добавить(Т_ВЕЩ if есть_точка else Т_ЦЕЛ, self.s[нач:self.i], стр, стл)

    def разобрать_имя(self):
        стр = self.строка
        стл = self.столбец
        нач = self.i
        self.шаг()
        while self.i < self.n and self.это_продолжение(self.текущий()):
            self.шаг()
        имя = self.s[нач:self.i]
        вид = КЛЮЧЕВЫЕ.get(имя, Т_ИМЯ)
        self.добавить(вид, имя, стр, стл)

    def разобрать_оператор(self):
        стр = self.строка
        стл = self.столбец
        c = self.текущий()
        н = self.посмотреть()

        def два(вид):
            self.шаг(); self.шаг(); self.добавить(вид, "", стр, стл)

        def один(вид):
            self.шаг(); self.добавить(вид, "", стр, стл)

        if c == "-" and н == ">": два(Т_СТРЕЛКА)
        elif c == "=" and н == "=": два(Т_РАВНО_РАВНО)
        elif c == "!" and н == "=": два(Т_НЕ_РАВНО)
        elif c == "<" and н == "=": два(Т_МЕНЬШЕ_РАВНО)
        elif c == ">" and н == "=": два(Т_БОЛЬШЕ_РАВНО)
        elif c == "+" and н == "=": два(Т_ПЛЮС_РАВНО)
        elif c == "-" and н == "=": два(Т_МИНУС_РАВНО)
        elif c == "*" and н == "=": два(Т_УМНОЖИТЬ_РАВНО)
        elif c == "/" and н == "=": два(Т_ДЕЛИТЬ_РАВНО)
        elif c == "+": один(Т_ПЛЮС)
        elif c == "-": один(Т_МИНУС)
        elif c == "*": один(Т_УМНОЖИТЬ)
        elif c == "/": один(Т_ДЕЛИТЬ)
        elif c == "%": один(Т_ОСТАТОК)
        elif c == "=": один(Т_РАВНО)
        elif c == "<": один(Т_МЕНЬШЕ)
        elif c == ">": один(Т_БОЛЬШЕ)
        elif c == ":": один(Т_ДВОЕТОЧИЕ)
        elif c == ",": один(Т_ЗАПЯТАЯ)
        elif c == ".": один(Т_ТОЧКА)
        elif c == "(":
            self.глубина += 1; один(Т_ЛЕВАЯ_СКОБКА)
        elif c == ")":
            if self.глубина > 0: self.глубина -= 1
            один(Т_ПРАВАЯ_СКОБКА)
        elif c == "[":
            self.глубина += 1; один(Т_ЛЕВАЯ_КВАДРАТ)
        elif c == "]":
            if self.глубина > 0: self.глубина -= 1
            один(Т_ПРАВАЯ_КВАДРАТ)
        elif c == "&": один(Т_АМПЕРСАНД)
        else:
            self.ошибка("неизвестный символ «" + c + "»")

    def завершить(self):
        if self.токены and self.токены[-1].вид not in (Т_ПЕРЕВОД, Т_ОТСТУП):
            self.добавить(Т_ПЕРЕВОД, "", self.строка, self.столбец)
        while len(self.отступы) > 1:
            self.отступы.pop()
            self.добавить(Т_СНЯТИЕ, "", self.строка, self.столбец)
        self.добавить(Т_КОНЕЦ, "", self.строка, self.столбец)


def лексировать(исходник: str, имя_файла: str = "") -> list[Лексема]:
    return Лексер(исходник, имя_файла).разобрать()
