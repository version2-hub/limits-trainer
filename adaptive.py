import random
from dataclasses import dataclass


ADAPTIVE = "adaptive"
RANDOM = "random"
MODE_NAMES = {ADAPTIVE: "Адаптивный", RANDOM: "Случайный"}


@dataclass(frozen=True)
class Progress:
    level: int = 1
    correct_streak: int = 0
    error_streak: int = 0


def update(progress, correct):
    if correct:
        streak = progress.correct_streak + 1
        if streak == 3 and progress.level < 3:
            return Progress(level=progress.level + 1)
        return Progress(progress.level, min(streak, 3), 0)
    streak = progress.error_streak + 1
    if streak == 2 and progress.level > 1:
        return Progress(level=progress.level - 1)
    return Progress(progress.level, 0, min(streak, 2))


def next_level(mode, progress, rng=None):
    if mode == ADAPTIVE:
        return progress.level
    if mode == RANDOM:
        rng = rng if rng is not None else random
        return rng.randint(1, 3)
    raise ValueError(f"Unknown mode: {mode}")
