import ast
import operator
import re

import sympy as sp


class AnswerFormatError(ValueError):
    pass


FORMAT_HELP = "Введите число или выражение, например 3/4, 0,75 или (2+1)/4."
OPERATIONS = {ast.Add: operator.add, ast.Sub: operator.sub,
              ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}


def parse_answer(raw):
    if len(raw) > 100:
        raise AnswerFormatError("Сократите запись до 100 символов.")
    source = raw.strip().translate(str.maketrans({"−": "-", "×": "*", "÷": "/", ",": "."}))
    if not source:
        raise AnswerFormatError("Введите ответ перед проверкой.")
    if not re.fullmatch(r"[0-9.()+*/^\- \t]+", source):
        raise AnswerFormatError(FORMAT_HELP)
    source = source.replace("^", "**")
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as error:
        raise AnswerFormatError(FORMAT_HELP) from error
    if sum(1 for _ in ast.walk(tree)) > 45:
        raise AnswerFormatError("Упростите выражение и введите его ещё раз.")
    return evaluate(tree.body, source)


def evaluate(node, source):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        literal = ast.get_source_segment(source, node)
        if len(literal) > 18:
            raise AnswerFormatError("Используйте числа длиной до 18 символов.")
        return sp.Rational(literal)
    if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
        value = evaluate(node.operand, source)
        return -value if isinstance(node.op, ast.USub) else value
    if not isinstance(node, ast.BinOp) or type(node.op) not in OPERATIONS:
        raise AnswerFormatError(FORMAT_HELP)
    left = evaluate(node.left, source)
    right = evaluate(node.right, source)
    if isinstance(node.op, ast.Pow) and (not right.is_Integer or abs(right) > 10):
        raise AnswerFormatError("Степень должна быть целым числом от −10 до 10.")
    if isinstance(node.op, ast.Pow) and left == 0 and right == 0:
        raise AnswerFormatError("Выражение 0^0 не поддерживается.")
    value = OPERATIONS[type(node.op)](left, right)
    if not isinstance(value, sp.Rational):
        raise AnswerFormatError("В выражении есть деление на ноль.")
    if max(abs(int(value.p)).bit_length(), int(value.q).bit_length()) > 256:
        raise AnswerFormatError("Упростите выражение и введите его ещё раз.")
    return value


def is_correct(raw, expected):
    return parse_answer(raw) == expected
