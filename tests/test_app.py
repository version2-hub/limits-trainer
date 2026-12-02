from pathlib import Path
from unittest.mock import Mock

import streamlit as st
from streamlit.testing.v1 import AppTest

from adaptive import ADAPTIVE, RANDOM
from database import Database
from ollama_model import CHAT_URL, MODEL_NAME, MODEL_TAG


APP = Path(__file__).resolve().parents[1] / "app.py"


def click(app, label):
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


def reply(app, value):
    app.text_input[0].set_value(value)
    click(app, "Проверить")


def test_training_dialog(monkeypatch, tmp_path):
    path = tmp_path / "attempts.sqlite3"
    db = Database(path)
    monkeypatch.setattr("database.Database", lambda: db)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not app.exception
    assert app.session_state.task.level == 1

    reply(app, "x")
    assert app.warning
    assert db.statistics(ADAPTIVE) == (0, 0)
    click(app, "Подсказка")
    assert any(text.value == app.session_state.task.hint for text in app.markdown)

    for _ in range(3):
        reply(app, str(app.session_state.task.answer))
        assert len(app.text_input) == 0
        click(app, "Следующая задача")
    assert app.session_state.task.level == 2
    for _ in range(2):
        reply(app, str(app.session_state.task.answer + 1))
    assert db.progress(ADAPTIVE).level == 1
    click(app, "Решение")
    assert not app.text_input
    assert any(text.value == "**Решение**" for text in app.markdown)
    assert db.statistics(ADAPTIVE) == (5, 3)
    assert len(app.dataframe[0].value) == 5
    app.radio[0].set_value(RANDOM).run()
    assert not app.exception
    assert app.session_state.active_mode == RANDOM
    assert db.statistics(RANDOM) == (0, 0)


def test_model_question_and_fallback(monkeypatch, tmp_path):
    st.cache_resource.clear()
    db = Database(tmp_path / "attempts.sqlite3")
    monkeypatch.setattr("database.Database", lambda: db)
    body = {"message": {"content": "Множитель \\(x+3\\)."}}
    failure = Mock(status_code=200, json=Mock(return_value={
        "message": {"content": r"Ответ: $\boxed{\text{предел не существует}}$"}
    }))
    post = Mock(side_effect=[Mock(status_code=200, json=Mock(return_value=body)), failure])
    monkeypatch.setattr("ollama_model.requests.Session.post", post)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    reply(app, str(app.session_state.task.answer + 1))
    assert post.call_count == 0
    for _ in range(2):
        app.text_area[0].set_value("Как продолжить?")
        click(app, "Спросить")
    assert any(item.value == "Множитель $x+3$." for item in app.markdown)
    assert any(item.value == MODEL_NAME for item in app.caption)
    assert post.call_count == 2
    assert post.call_args.args == (CHAT_URL,)
    assert post.call_args.kwargs["json"]["model"] == MODEL_TAG
    assert post.call_args.kwargs["allow_redirects"] is False
    assert any("Ответ модели противоречит условию" in item.value for item in app.markdown)
    assert all(r"\boxed" not in item.value for item in app.markdown)
    assert any(app.session_state.task.hint in item.value for item in app.markdown)
    assert db.statistics(ADAPTIVE) == (1, 0)
    reply(app, str(app.session_state.task.answer))
    assert db.statistics(ADAPTIVE) == (2, 1)


def test_full_question_display_and_separate_solution(monkeypatch, tmp_path):
    st.cache_resource.clear()
    db = Database(tmp_path / "attempts.sqlite3")
    monkeypatch.setattr("database.Database", lambda: db)
    local = Mock(return_value="Начните с проверки знаменателя.")
    monkeypatch.setattr("ollama_model.explain", local)
    app = AppTest.from_file(str(APP), default_timeout=15).run()

    question = "Какой ответ?\nЧто получится, если x < 0?"
    app.text_area[0].set_value(question)
    click(app, "Спросить")
    assert app.session_state.messages[0] == ("user", question)
    assert "Какой ответ?\nЧто получится, если x &lt; 0?" in app.get("html")[0].proto.body
    assert local.call_args.args[1] == question
    assert app.text_input
    assert all(item.value != "**Решение**" for item in app.markdown)
    click(app, "Решение")
    assert any(item.value == "**Решение**" for item in app.markdown)
    assert db.statistics(ADAPTIVE) == (0, 0)
    local.assert_called_once()
