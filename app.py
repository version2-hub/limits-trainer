from datetime import datetime
from html import escape
from pathlib import Path
from uuid import uuid4

import streamlit as st

from adaptive import ADAPTIVE, MODE_NAMES, next_level
from checker import AnswerFormatError, parse_answer
from database import Database
from dialog import feedback
from generator import LEVELS, generate
from model_context import ModelUnavailable, checked_explanation
from ollama_model import MODEL_NAME, explain as explain_local


st.set_page_config(page_title="Пределы функций", page_icon="∑")


@st.cache_resource
def open_database():
    return Database()


def start_task(mode, progress, previous=None):
    st.session_state.task = generate(next_level(mode, progress), previous)
    st.session_state.task_id = uuid4().hex
    st.session_state.active_mode = mode
    st.session_state.messages = []
    st.session_state.done = False
    st.session_state.hinted = False
    st.session_state.revealed = False
    st.session_state.last_check = None


def process_reply(db, mode, task, raw):
    try:
        value = parse_answer(raw)
    except AnswerFormatError as error:
        st.warning(str(error))
        return
    correct = value == task.answer
    before, after = db.record(st.session_state.task_id, mode, task, raw, correct)
    st.session_state.last_check = (raw, correct)
    reply = feedback(correct, before, after, task, value)
    st.session_state.messages.extend((("user", raw), ("assistant", reply)))
    st.session_state.done = correct
    st.rerun()


def show_model_form(task):
    with st.expander("Вопрос по задаче"):
        st.caption(f"{MODEL_NAME}. Для запуска нужна Ollama.")
        with st.form(f"model-{st.session_state.task_id}", clear_on_submit=True, border=False):
            question = st.text_area("Ваш вопрос", placeholder="Например, что делать, если получается 0/0?", max_chars=600)
            submitted = st.form_submit_button("Спросить")
        if not submitted:
            return
        if not question.strip():
            st.warning("Введите вопрос по текущей задаче.")
            return
        try:
            with st.spinner("Модель готовит объяснение…"):
                context = (task, question, st.session_state.get("last_check"), st.session_state.done)
                text = explain_local(*context)
            reply = ("model", (MODEL_NAME, checked_explanation(text)))
        except ModelUnavailable as error:
            fallback = "\n\n".join(task.steps) if st.session_state.done else task.hint
            reply = ("assistant", f"{error}\n\n**Встроенное объяснение**\n\n{fallback}")
        st.session_state.messages.extend((("user", question), reply))
        st.rerun()


def show_dialog(db, mode):
    task = st.session_state.task
    with st.chat_message("assistant", avatar=":material/functions:"):
        st.markdown("Найдите предел.")
        st.latex(task.formula)
    for role, message in st.session_state.messages:
        author = "user" if role == "user" else "assistant"
        with st.chat_message(author, avatar=":material/functions:" if author == "assistant" else None):
            if role == "model":
                name, text = message
                st.caption(name)
                st.markdown(text)
            elif role == "user":
                st.html(f'<div style="white-space: pre-wrap; overflow-wrap: anywhere">{escape(message)}</div>')
            else:
                st.markdown(message)

    if st.session_state.revealed:
        with st.chat_message("assistant", avatar=":material/functions:"):
            st.markdown("**Решение**")
            for number, step in enumerate(task.steps, 1):
                st.markdown(f"{number}. {step}")

    hint, solution, following = st.columns(3)
    if hint.button("Подсказка", disabled=st.session_state.hinted or st.session_state.done, width="stretch"):
        st.session_state.hinted = True
        st.session_state.messages.append(("assistant", task.hint))
        st.rerun()
    if solution.button("Решение", disabled=st.session_state.revealed, width="stretch"):
        st.session_state.revealed = True
        st.session_state.done = True
        st.rerun()
    next_button_type = "primary" if st.session_state.done else "secondary"
    if following.button("Следующая задача", type=next_button_type, width="stretch"):
        start_task(mode, db.progress(mode), task.formula)
        st.rerun()

    if not st.session_state.done:
        with st.form(key=st.session_state.task_id, clear_on_submit=True, border=False):
            raw = st.text_input("Ваш ответ", placeholder="Например, 3/4 или 0,75", max_chars=100)
            submitted = st.form_submit_button("Проверить", type="primary")
        if submitted:
            process_reply(db, mode, task, raw)

    show_model_form(task)


def show_history(db, mode):
    st.subheader("Последние попытки")
    rows = db.history(mode)
    if not rows:
        st.info("Здесь появятся результаты проверенных ответов.")
        return
    st.dataframe([
        {
            "Время": datetime.fromisoformat(row["timestamp"]).strftime("%d.%m.%Y %H:%M"),
            "Уровень": row["difficulty"],
            "Задание": row["question"],
            "Ответ": row["user_answer"],
            "Результат": "Верно" if row["is_correct"] else "Неверно",
        }
        for row in rows
    ], hide_index=True, width="stretch")
    st.html(Path(__file__).with_name("history_menu.html"), unsafe_allow_javascript=True)


def main():
    db = open_database()
    with st.sidebar:
        mode = st.radio("Режим тренировки", list(MODE_NAMES), format_func=MODE_NAMES.__getitem__)
        progress = db.progress(mode)
        if mode == ADAPTIVE:
            st.caption("Три верных ответа подряд повышают уровень, две ошибки подряд понижают.")
            st.metric("Уровень следующих задач", progress.level)
        else:
            st.caption("Уровень каждой задачи выбирается случайно от 1 до 3.")
        attempts, correct = db.statistics(mode)
        st.divider()
        st.markdown("**Результаты в этом режиме**")
        st.metric("Попытки", attempts)
        st.metric("Решено задач", correct)
        st.metric("Доля верных ответов", f"{correct / attempts:.0%}" if attempts else "—")

    if st.session_state.get("active_mode") != mode:
        start_task(mode, progress)
    st.title("Пределы функций")
    practice, history = st.tabs(["Тренировка", "История"])
    with practice:
        task = st.session_state.task
        st.caption(f"Уровень {task.level} · {LEVELS[task.level]}")
        show_dialog(db, mode)
    with history:
        show_history(db, mode)


main()
