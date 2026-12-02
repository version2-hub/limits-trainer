from random import Random

import pytest
import sympy as sp

from adaptive import ADAPTIVE, RANDOM, Progress, next_level, update
from checker import AnswerFormatError, is_correct
from database import Database
from generator import X, bank_tasks, generate


def assert_limit(task):
    expression = task.numerator / task.denominator
    assert task.answer.is_Rational
    assert sp.limit(expression, X, task.point, dir="+-") == task.answer


def test_bank_has_24_distinct_checked_tasks():
    tasks = list(bank_tasks())
    assert len(tasks) == len({task.formula for task in tasks}) == 24
    assert {level: sum(task.level == level for task in tasks) for level in (1, 2, 3)} == {1: 8, 2: 8, 3: 8}
    for task in tasks:
        assert_limit(task)


def test_generated_variants():
    rng = Random(42)
    for level in (1, 2, 3):
        previous = None
        for _ in range(15):
            task = generate(level, previous, rng)
            assert task.level == level
            assert task.formula != previous
            assert_limit(task)
            previous = task.formula


@pytest.mark.parametrize("raw", ["3/4", "0,75", "(2+1)/4", "1-2^(-2)", "−3÷−4"])
def test_equivalent_answers(raw):
    assert is_correct(raw, sp.Rational(3, 4))


@pytest.mark.parametrize("raw", ["", "x+1", "1+", "1//2", "1/0", "0^0", "2^1000", "1" * 101])
def test_invalid_input(raw):
    with pytest.raises(AnswerFormatError):
        is_correct(raw, sp.S.Zero)


def test_wrong_answer():
    assert not is_correct("0,749", sp.Rational(3, 4))


def test_adaptation_streaks_and_boundaries():
    state = Progress()
    for correct in (True, True, False, True, True):
        state = update(state, correct)
    assert state == Progress(1, 2, 0)
    assert update(state, True) == Progress(2)
    assert update(Progress(2, 0, 1), False) == Progress(1)
    assert update(Progress(1, 0, 2), False) == Progress(1, 0, 2)
    assert update(Progress(3, 3, 0), True) == Progress(3, 3, 0)


def test_modes():
    rng = Random(42)
    assert next_level(ADAPTIVE, Progress(2)) == 2
    assert {next_level(RANDOM, Progress(), rng) for _ in range(30)} == {1, 2, 3}


def test_database_saves_results_and_progress(tmp_path):
    path = tmp_path / "attempts.sqlite3"
    db = Database(path)
    task = next(bank_tasks())
    for index in range(3):
        db.record(str(index), ADAPTIVE, task, str(task.answer), True)
    db.record("random", RANDOM, task, "-1", False)
    db = Database(path)
    assert db.statistics(ADAPTIVE) == (3, 3)
    assert db.statistics(RANDOM) == (1, 0)
    assert db.progress(ADAPTIVE) == Progress(2)
    assert db.progress(RANDOM) == Progress()
    assert db.history(RANDOM)[0]["user_answer"] == "-1"
