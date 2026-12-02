import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from adaptive import ADAPTIVE, Progress, update
from generator import TOPIC


DEFAULT_PATH = Path(__file__).parent / "data" / "attempts.sqlite3"


class Database:
    def __init__(self, path=DEFAULT_PATH):
        self.path = path
        with closing(self.connect()) as connection, connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS attempts (
                    id INTEGER PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    difficulty INTEGER NOT NULL,
                    question TEXT NOT NULL,
                    user_answer TEXT NOT NULL,
                    is_correct INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    next_difficulty INTEGER NOT NULL,
                    correct_streak INTEGER NOT NULL,
                    error_streak INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS attempts_topic_mode ON attempts(topic, mode, id);
                CREATE UNIQUE INDEX IF NOT EXISTS one_success ON attempts(task_id) WHERE is_correct = 1;
            """)

    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def progress(self, mode):
        with closing(self.connect()) as connection:
            return self._progress(connection, mode)

    def _progress(self, connection, mode):
        row = connection.execute("""
            SELECT next_difficulty, correct_streak, error_streak FROM attempts
            WHERE topic = ? AND mode = ? ORDER BY id DESC LIMIT 1
        """, (TOPIC, mode)).fetchone()
        return Progress(*row) if row else Progress()

    def record(self, task_id, mode, task, raw, correct):
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            before = self._progress(connection, mode)
            after = update(before, correct) if mode == ADAPTIVE else before
            connection.execute("""
                INSERT INTO attempts (task_id, topic, mode, kind, difficulty, question, user_answer,
                    is_correct, timestamp, next_difficulty, correct_streak, error_streak)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (task_id, TOPIC, mode, task.kind, task.level, task.text, raw, int(correct),
                  datetime.now().astimezone().isoformat(timespec="seconds"), after.level,
                  after.correct_streak, after.error_streak))
            return before, after

    def statistics(self, mode):
        with closing(self.connect()) as connection:
            attempts, correct = connection.execute("""
                SELECT COUNT(*), COALESCE(SUM(is_correct), 0) FROM attempts
                WHERE topic = ? AND mode = ?
            """, (TOPIC, mode)).fetchone()
            return attempts, correct

    def history(self, mode):
        with closing(self.connect()) as connection:
            return connection.execute("""
                SELECT timestamp, difficulty, question, user_answer, is_correct FROM attempts
                WHERE topic = ? AND mode = ? ORDER BY id DESC LIMIT 50
            """, (TOPIC, mode)).fetchall()
