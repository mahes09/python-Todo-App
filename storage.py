from __future__ import annotations

import json
import os
from pathlib import Path

import pymysql

from models import TodoItem


JSON_FILE = Path(__file__).with_name("todos.json")

DB_HOST = os.getenv("MARIADB_HOST", "localhost")
DB_PORT = int(os.getenv("MARIADB_PORT", "3306"))
DB_USER = os.getenv("MARIADB_USER", "root")
DB_PASSWORD = os.getenv("MARIADB_PASSWORD", "")
DB_NAME = os.getenv("MARIADB_DATABASE", "python_todo_app")
DB_CHARSET = os.getenv("MARIADB_CHARSET", "utf8mb4")


def _ensure_database() -> None:
    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT,
        charset=DB_CHARSET,
        autocommit=True,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                CREATE DATABASE IF NOT EXISTS `{DB_NAME}`
                CHARACTER SET utf8mb4
                COLLATE utf8mb4_unicode_ci
                """
            )
    finally:
        connection.close()


def _get_connection() -> pymysql.connections.Connection:
    _ensure_database()
    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        port=DB_PORT,
        charset=DB_CHARSET,
        autocommit=False,
    )
    with connection.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                done TINYINT(1) NOT NULL DEFAULT 0,
                sort_order INT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_todos_sort_order (sort_order),
                INDEX idx_todos_done (done)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )
    return connection


def _import_json_if_needed(connection: pymysql.connections.Connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM todos")
        count = cursor.fetchone()[0]

    if count or not JSON_FILE.exists():
        return

    try:
        raw_items = json.loads(JSON_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return

    for index, item in enumerate(raw_items):
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        done = 1 if bool(item.get("done", False)) else 0
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO todos (title, done, sort_order) VALUES (%s, %s, %s)",
                (title, done, index),
            )
    connection.commit()


def load_todos() -> list[TodoItem]:
    with _get_connection() as connection:
        _import_json_if_needed(connection)
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT title, done FROM todos ORDER BY sort_order ASC, id ASC"
            )
            rows = cursor.fetchall()

    return [TodoItem(title=row[0], done=bool(row[1])) for row in rows]


def save_todos(todos: list[TodoItem]) -> None:
    with _get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM todos")
            cursor.executemany(
                "INSERT INTO todos (title, done, sort_order) VALUES (%s, %s, %s)",
                [
                    (todo.title, 1 if todo.done else 0, index)
                    for index, todo in enumerate(todos)
                ],
            )
        connection.commit()