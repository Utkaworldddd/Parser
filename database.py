import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parser.db")


def connect():
    return sqlite3.connect(DB_PATH)
# ai

def init():
    con = connect()
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            url TEXT,
            selector TEXT,
            created_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER,
            value TEXT,
            link TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    con.commit()
    con.close()


def save_task(name, url, selector, items):
    con = connect()
    cur = con.cursor()
    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    cur.execute(
        "INSERT INTO tasks (name, url, selector, created_at) VALUES (?, ?, ?, ?)",
        (name, url, selector, now),
    )
    task_id = cur.lastrowid
    for item in items:
        cur.execute(
            "INSERT INTO items (task_id, value, link) VALUES (?, ?, ?)",
            (task_id, item["value"], item["link"]),
        )
    con.commit()
    con.close()
    return task_id


def get_tasks():
    con = connect()
    cur = con.cursor()
    cur.execute("SELECT id, name, url, selector, created_at FROM tasks ORDER BY id DESC")
    rows = cur.fetchall()
    con.close()
    return rows


def get_items(task_id):
    con = connect()
    cur = con.cursor()
    cur.execute("SELECT value, link FROM items WHERE task_id = ? ORDER BY id", (task_id,))
    rows = cur.fetchall()
    con.close()
    items = []
    for row in rows:
        items.append({"value": row[0], "link": row[1]})
    return items


def delete_task(task_id):
    con = connect()
    cur = con.cursor()
    cur.execute("DELETE FROM items WHERE task_id = ?", (task_id,))
    cur.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    con.commit()
    con.close()


def get_setting(key):
    con = connect()
    cur = con.cursor()
    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()
    con.close()
    if row is None:
        return ""
    return row[0]


def set_setting(key, value):
    con = connect()
    cur = con.cursor()
    cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    con.commit()
    con.close()
