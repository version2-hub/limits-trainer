from collections import Counter
from random import Random

from adaptive import ADAPTIVE, RANDOM, MODE_NAMES, Progress, next_level, update
from generator import generate


PROFILES = {
    "Начальный": (0.70, 0.35, 0.15),
    "Уверенный": (0.90, 0.65, 0.35),
    "Продвинутый": (0.97, 0.85, 0.70),
}


def simulate(mode, probabilities, size=60, seed=42):
    level_rng = Random(seed)
    task_rng = Random(seed + 1)
    answers_rng = Random(seed + 2)
    progress = Progress()
    metrics = Counter()
    last_by_kind = {}
    streak = 0
    previous = None
    for _ in range(size):
        level = next_level(mode, progress, level_rng)
        task = generate(level, previous, task_rng)
        previous = task.formula
        correct = answers_rng.random() < probabilities[level - 1]
        metrics["correct"] += correct
        metrics["level_sum"] += level
        metrics["repeated_errors"] += not correct and last_by_kind.get(task.kind) is False
        last_by_kind[task.kind] = correct
        if mode == ADAPTIVE:
            streak = max(0, streak) + 1 if correct else min(0, streak) - 1
            expected = level
            if streak == 3 and level < 3:
                expected += 1
            if streak == -2 and level > 1:
                expected -= 1
            progress = update(progress, correct)
            if level != expected or progress.level != level:
                metrics["reactions"] += 1
                metrics["correct_reactions"] += progress.level == expected
                streak = 0
    return metrics


def main():
    size = 60
    print("Симуляция, по 60 попыток на профиль и режим")
    print("| Профиль | Режим | Верные ответы | Средний уровень | Повторные ошибки | Верные реакции |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    for index, (name, probabilities) in enumerate(PROFILES.items()):
        for mode in (RANDOM, ADAPTIVE):
            m = simulate(mode, probabilities, size=size, seed=42 + index)
            reaction = "—"
            if m["reactions"]:
                reaction = f'{m["correct_reactions"]}/{m["reactions"]}'
            print(f'| {name} | {MODE_NAMES[mode]} | {m["correct"] / size:.1%} | '
                  f'{m["level_sum"] / size:.2f} | {m["repeated_errors"]} | {reaction} |')


if __name__ == "__main__":
    main()
