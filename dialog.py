def feedback(correct, before, after, task, value):
    if correct:
        message = "Верно! Можно посмотреть решение или перейти к следующей задаче."
    else:
        message = "Пока неверно. Посмотрите подсказку и попробуйте ещё раз."
        if after.error_streak >= 2 or after.level < before.level:
            message = "Снова неверно. Можно разобрать решение по шагам или сделать ещё одну попытку."
        elif task.level > 1 and value == 0:
            message = "При подстановке получается 0/0. Разложите выражение на множители, сократите дробь и снова подставьте точку."
    if after.level != before.level:
        message += f" Уровень следующей задачи — {after.level}."
    return message
