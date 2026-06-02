import json
import sqlite3
import time
from dataclasses import dataclass
from typing import List, Optional

from llm import LLMRequest
from task_executor import DataFailure, DataSuccess, generate_data


@dataclass
class TaskAttempt:
    output: str
    attempted_at: int
    duration: int
    status: str
    reason: Optional[str]


@dataclass
class TaskWithAttempts:
    id: int
    task_name: str
    prompt: str
    schema: dict
    created_at: int
    retries: int
    status: str
    attempts: List[TaskAttempt]


@dataclass(frozen=True)
class Task:
    name: str
    schema: dict
    prompt: str
    maxAttempts: int = 10


class TaskQueue:
    def __init__(self, db_path: str = "work_queue.db"):
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self.create_table_if_not_exists()

    def create_table_if_not_exists(self):
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_queue(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_name TEXT NOT NULL UNIQUE,
            prompt TEXT NOT NULL,
            schema TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            max_attempts INTEGER NOT NULL,
            retries INTEGER NOT NULL DEFAULT 0,
            archived INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'PENDING'
        )
        """)
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_attempts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            output TEXT,
            reason TEXT,
            attempted_at INTEGER NOT NULL,
            duration INTEGER NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY(task_id) REFERENCES task_queue(id)
        )
        """)
        self.conn.commit()

    def queue_tasks(self, tasks: List[Task]):
        for task in tasks:
            self.cursor.execute(
                "INSERT INTO task_queue (task_name, prompt, schema, max_attempts, created_at, retries) VALUES (?, ?, ?, ?, ?, ?)",
                (task.name, task.prompt, json.dumps(task.schema), task.maxAttempts, int(time.time() * 1000), 0)
            )
        self.conn.commit()

    def archieve_task(self, task_name):
        print("Archiving task ", task_name)
        self.cursor.execute(
            "UPDATE task_queue SET archived = 1 WHERE task_name = ?",
            (task_name,)
        )

    def query_all_tasks(self) -> List[TaskWithAttempts]:
        return self._query_tasks_internal(task_names=None)

    def query_tasks_by_name(self, task_names: List[str]) -> List[TaskWithAttempts]:
        return self._query_tasks_internal(task_names)

    def _query_tasks_internal(self, task_names: Optional[List[str]]) -> List[TaskWithAttempts]:
        result: List[TaskWithAttempts] = []

        if task_names:
            placeholders = ','.join('?' for _ in task_names)
            sql = f"SELECT id, task_name, prompt, schema, created_at, retries, status FROM task_queue WHERE task_name IN ({placeholders}) AND archived = 0"
            self.cursor.execute(sql, task_names)
        else:
            # No filter -> return all tasks
            self.cursor.execute(
                "SELECT id, task_name, prompt, schema, created_at, retries, status FROM task_queue WHERE archived = 0"
            )

        tasks_rows = self.cursor.fetchall()

        for row in tasks_rows:
            task_id, task_name, prompt, schema_str, created_at, retries, status = row
            schema = json.loads(schema_str)

            # Fetch attempts
            self.cursor.execute(
                "SELECT output, attempted_at, duration, status, reason FROM task_attempts WHERE task_id = ? ORDER BY attempted_at",
                (task_id,)
            )
            attempts_rows = self.cursor.fetchall()
            attempts = [
                TaskAttempt(output=a[0], attempted_at=a[1], duration=a[2], status=a[3], reason=a[4])
                for a in attempts_rows
            ]

            result.append(TaskWithAttempts(
                id=task_id,
                task_name=task_name,
                prompt=prompt,
                schema=schema,
                created_at=created_at,
                retries=retries,
                status=status,
                attempts=attempts
            ))

        return result

    def process_next_task(self) -> bool:
        self.cursor.execute(
            "SELECT id, task_name, prompt, schema, max_attempts, retries FROM task_queue WHERE status = 'PENDING' ORDER BY created_at LIMIT 1"
        )
        row = self.cursor.fetchone()
        if not row:
            print("No pending tasks")
            return False

        task_id, task_name, prompt, schema_str, max_attempts, retries = row
        schema = json.loads(schema_str)

        print(f"Processing task {task_name}...")

        start_ms = time.time() * 1000
        attempt_time = start_ms
        result = generate_data(schema=schema, request=LLMRequest(prompt=prompt, request_id=task_id))
        end_ms = time.time() * 1000
        duration_ms = end_ms - start_ms

        if isinstance(result, DataFailure):
            retries += 1
            status = "FAILED" if retries >= max_attempts else "PENDING"
            self.cursor.execute(
                "INSERT INTO task_attempts (task_id, output, reason, attempted_at, duration, status) VALUES (?, ?, ?, ?, ?, ?)",
                (task_id, result.response or "", result.error or result.exception, attempt_time, duration_ms, "FAILED")
            )
            self.cursor.execute(
                "UPDATE task_queue SET retries = ?, status = ? WHERE id = ?",
                (retries, status, task_id)
            )
        elif isinstance(result, DataSuccess):
            status = "SUCCESS"
            self.cursor.execute(
                "INSERT INTO task_attempts (task_id, output, attempted_at, duration, status) VALUES (?, ?, ?, ?, ?)",
                (task_id, result.response, attempt_time, duration_ms, status)
            )
            self.cursor.execute(
                "UPDATE task_queue SET status = ? WHERE id = ?",
                (status, task_id)
            )

        self.conn.commit()
        print(f"Task {task_name} processed with status {status}")
        return True
