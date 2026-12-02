import json
import random
from dataclasses import dataclass
from pathlib import Path

import sympy as sp


TOPIC = "Предел функции"
LEVELS = {1: "Базовый", 2: "Средний", 3: "Повышенный"}
X = sp.Symbol("x", real=True)
BANK = json.loads((Path(__file__).parent / "data" / "questions.json").read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Task:
    kind: str
    level: int
    name: str
    point: int
    numerator: sp.Expr
    denominator: sp.Expr
    answer: sp.Rational
    hint: str
    steps: tuple[str, ...]

    @property
    def formula(self):
        expression = sp.latex(self.numerator)
        if self.denominator != 1:
            expression = rf"\frac{{{expression}}}{{{sp.latex(self.denominator)}}}"
        return rf"\lim_{{x\to {self.point}}} {expression}"

    @property
    def text(self):
        expression = str(self.numerator)
        if self.denominator != 1:
            expression = f"({expression}) / ({self.denominator})"
        return f"x → {self.point}, {expression.replace('**', '^')}"


def polynomial(a, b, c, d):
    numerator = b * X**2 + c * X + d
    value = numerator.subs(X, a)
    return Task("polynomial", 1, "Подстановка в многочлен", a, numerator, sp.S.One, value,
                "Многочлен непрерывен. Подставьте число, к которому стремится x.",
                ("Многочлен непрерывен в точке, поэтому предел равен значению многочлена.",
                 f"Подстановка даёт ${b}\\cdot({a})^2 + ({c})\\cdot({a}) + ({d}) = {sp.latex(value)}$."))


def rational(a, b, c, d):
    numerator, denominator = b * X + c, X + d
    top, bottom = numerator.subs(X, a), denominator.subs(X, a)
    value = top / bottom
    return Task("rational", 1, "Подстановка в дробь", a, numerator, denominator, value,
                "Сначала проверьте, чему равен знаменатель в точке предела.",
                (f"При $x={a}$ знаменатель равен ${bottom}\\ne 0$, поэтому дробь непрерывна в точке.",
                 f"Подставляем $x={a}$ и получаем $\\frac{{{top}}}{{{bottom}}}={sp.latex(value)}$."))


def removable(kind, level, name, a, top, bottom, hint):
    factor = X - a
    numerator, denominator = sp.expand(factor * top), sp.expand(factor * bottom)
    value = top.subs(X, a) / bottom.subs(X, a)
    simplified = sp.latex(top) if bottom == 1 else rf"\frac{{{sp.latex(top)}}}{{{sp.latex(bottom)}}}"
    factored = rf"\frac{{\left({sp.latex(factor)}\right)\left({sp.latex(top)}\right)}}{{\left({sp.latex(factor)}\right)\left({sp.latex(bottom)}\right)}}"
    return Task(kind, level, name, a, numerator, denominator, value, hint, (
        f"При $x={a}$ числитель и знаменатель равны нулю. Получаем неопределённость $0/0$.",
        f"Выносим общий множитель ${sp.latex(factor)}$. Вблизи точки при $x\\ne {a}$ дробь равна ${factored}={simplified}$.",
        f"В упрощённое выражение можно подставить $x={a}$. Получаем ${sp.latex(value)}$.",
    ))


def square_difference(a):
    return removable("square_difference", 2, "Разность квадратов", a, X + a, sp.S.One,
                     "Разложите числитель по формуле разности квадратов и сократите общий множитель.")


def factoring(a, b, c):
    return removable("factoring", 2, "Разложение квадратного трёхчлена", a, b * X + c, sp.S.One,
                     "Числитель обращается в ноль в точке предела. Найдите второй множитель делением на линейный множитель из знаменателя.")


def cubic_difference(a, b):
    return removable("cubic_difference", 3, "Разность кубов", a, b * (X**2 + a * X + a**2), sp.S.One,
                     "Вынесите коэффициент перед кубом и воспользуйтесь формулой разности кубов.")


def fraction_factoring(a, b, c, d, e):
    return removable("fraction_factoring", 3, "Разложение числителя и знаменателя", a,
                     b * X + c, d * X + e,
                     "Разложите оба многочлена. У них есть общий линейный множитель, который обращается в ноль в точке предела.")


BUILDERS = {build.__name__: build for build in (
    polynomial, rational, square_difference, factoring, cubic_difference, fraction_factoring,
)}
KINDS = {1: ("polynomial", "rational"), 2: ("square_difference", "factoring"),
         3: ("cubic_difference", "fraction_factoring")}


def bank_tasks():
    for kind, examples in BANK.items():
        for parameters in examples:
            yield BUILDERS[kind](*parameters)


def generate(level, previous=None, rng=None):
    rng = rng if rng is not None else random
    kind = rng.choice(KINDS[level])
    if rng.randrange(4) == 0:
        example = BUILDERS[kind](*rng.choice(BANK[kind]))
        if example.formula != previous:
            return example
    nonzero = (-4, -3, -2, -1, 1, 2, 3, 4)
    while True:
        a, b, c, d, e = (rng.choice(nonzero) for _ in range(5))
        if kind == "polynomial":
            task = polynomial(a, b, c, d)
        elif kind == "rational":
            if a + d == 0 or b * d == c:
                continue
            task = rational(a, b, c, d)
        elif kind == "square_difference":
            task = square_difference(a)
        elif kind == "factoring":
            if b == 1 and c == a:
                continue
            task = factoring(a, b, c)
        elif kind == "cubic_difference":
            task = cubic_difference(a, b)
        else:
            if d * a + e == 0 or b * e == c * d:
                continue
            task = fraction_factoring(a, b, c, d, e)
        if task.formula != previous:
            return task
