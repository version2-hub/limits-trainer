import requests

from model_context import INSTRUCTIONS, ModelUnavailable, question_context


MODEL_TAG = "qwen3:1.7b"
MODEL_NAME = "Qwen3 1.7B · локально"
CHAT_URL = "http://127.0.0.1:11434/api/chat"


def explain(task, question, last_check=None, can_show_solution=False):
    payload = {
        "model": MODEL_TAG,
        "stream": False,
        "think": False,
        "keep_alive": "1m",
        "options": {"temperature": 0.2, "num_ctx": 2048, "num_predict": 240},
        "messages": [
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": question_context(task, question, last_check, can_show_solution)},
        ],
    }
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.post(CHAT_URL, json=payload, timeout=(3, 60), allow_redirects=False)
        if response.status_code == 404:
            raise ModelUnavailable(f"Модель не найдена. Выполните в PowerShell: ollama pull {MODEL_TAG}")
        if response.status_code != 200:
            raise ModelUnavailable("Ollama не смог подготовить объяснение. Проверьте, запущена ли модель.")
        text = response.json()["message"]["content"]
        if isinstance(text, str) and text.strip():
            return text.strip()
    except requests.Timeout:
        raise ModelUnavailable("Локальная модель не успела ответить. Попробуйте ещё раз.") from None
    except requests.ConnectionError:
        raise ModelUnavailable("Локальный сервер недоступен. Установите и запустите Ollama по инструкции в README.") from None
    except (requests.RequestException, ValueError, KeyError, TypeError):
        pass
    raise ModelUnavailable("Локальная модель не вернула объяснение. Попробуйте переформулировать вопрос.")
