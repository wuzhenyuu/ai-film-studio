"""
models/database.py - SQLite 数据库连接和表管理
"""
import sqlite3
import os
import json
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'data', 'project.db')
DATA_DIR = os.path.join(BASE_DIR, 'data')


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def get_connection():
    ensure_data_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db():
    """上下文管理器，自动关闭连接"""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """初始化数据库表结构"""
    ensure_data_dir()
    with get_db() as conn:
        c = conn.cursor()

        # 项目表
        c.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL DEFAULT '未命名项目',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        ''')

        # 节点表
        c.execute('''
            CREATE TABLE IF NOT EXISTS nodes (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                type TEXT NOT NULL DEFAULT '',
                config TEXT NOT NULL DEFAULT '{}',
                position TEXT NOT NULL DEFAULT '{"x":0,"y":0}',
                status TEXT NOT NULL DEFAULT 'idle',
                output TEXT,
                output_images TEXT NOT NULL DEFAULT '[]',
                output_videos TEXT NOT NULL DEFAULT '[]',
                error_log TEXT NOT NULL DEFAULT '',
                data TEXT NOT NULL DEFAULT '{}',
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            )
        ''')

        # 连接表
        c.execute('''
            CREATE TABLE IF NOT EXISTS connections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                source TEXT NOT NULL,
                source_port TEXT NOT NULL DEFAULT '',
                target TEXT NOT NULL,
                target_port TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            )
        ''')

        # 索引
        c.execute('CREATE INDEX IF NOT EXISTS idx_nodes_project ON nodes(project_id)')
        c.execute('CREATE INDEX IF NOT EXISTS idx_connections_project ON connections(project_id)')

        # 数据库迁移：添加缺失的列
        migrations = [
            ('progress', 'INTEGER DEFAULT 0'),
            ('x', 'REAL DEFAULT 0'),
            ('y', 'REAL DEFAULT 0'),
        ]
        for col_name, col_type in migrations:
            try:
                c.execute(f'ALTER TABLE nodes ADD COLUMN {col_name} {col_type}')
            except sqlite3.OperationalError:
                pass  # 列已存在，忽略


if __name__ == '__main__':
    init_db()
    print(f"Database initialized at: {DB_PATH}")
