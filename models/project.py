"""
models/project.py - Project 模型类，封装 CRUD 操作
"""
import json
import uuid
from datetime import datetime
from .database import get_db


class Project:
    """项目模型类"""

    # ── 基础 CRUD ────────────────────────────────────────────

    @staticmethod
    def create(name: str = '未命名项目') -> dict:
        """创建新项目，返回项目 dict"""
        now = datetime.now().isoformat()
        pid = f"project_{uuid.uuid4().hex[:12]}"
        with get_db() as conn:
            conn.execute(
                'INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)',
                (pid, name, now, now)
            )
        return {'id': pid, 'name': name, 'created_at': now, 'updated_at': now}

    @staticmethod
    def get(project_id: str) -> dict | None:
        """获取单个项目"""
        with get_db() as conn:
            row = conn.execute(
                'SELECT * FROM projects WHERE id = ?', (project_id,)
            ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def update(project_id: str, **fields) -> dict | None:
        """更新项目字段"""
        if not fields:
            return Project.get(project_id)
        fields['updated_at'] = datetime.now().isoformat()
        set_clause = ', '.join(f"{k} = ?" for k in fields)
        vals = list(fields.values()) + [project_id]
        with get_db() as conn:
            conn.execute(
                f'UPDATE projects SET {set_clause} WHERE id = ?', vals
            )
        return Project.get(project_id)

    @staticmethod
    def delete(project_id: str) -> bool:
        """删除项目（级联删除节点和连接）"""
        with get_db() as conn:
            cur = conn.execute('DELETE FROM projects WHERE id = ?', (project_id,))
        return cur.rowcount > 0

    @staticmethod
    def list_projects() -> list[dict]:
        """列出所有项目，按更新时间倒序"""
        with get_db() as conn:
            rows = conn.execute(
                'SELECT * FROM projects ORDER BY updated_at DESC'
            ).fetchall()
        return [dict(r) for r in rows]

    # ── 节点操作 ─────────────────────────────────────────────

    @staticmethod
    def save_node(project_id: str, node_id: str, **fields) -> dict:
        """插入或更新节点"""
        # 序列化复杂字段
        for key in ('config', 'position', 'data', 'output_images', 'output_videos'):
            if key in fields and not isinstance(fields[key], str):
                fields[key] = json.dumps(fields[key], ensure_ascii=False)

        # upsert
        with get_db() as conn:
            existing = conn.execute(
                'SELECT 1 FROM nodes WHERE id = ?', (node_id,)
            ).fetchone()

        defaults = {
            'type': '', 'config': '{}', 'position': '{"x":0,"y":0}',
            'status': 'idle', 'output': None,
            'output_images': '[]', 'output_videos': '[]',
            'error_log': '', 'data': '{}'
        }
        for k, v in defaults.items():
            if k not in fields:
                fields[k] = v

        if existing:
            set_clause = ', '.join(f"{k} = ?" for k in fields)
            vals = list(fields.values()) + [node_id]
            with get_db() as conn:
                conn.execute(f'UPDATE nodes SET {set_clause} WHERE id = ?', vals)
        else:
            fields['id'] = node_id
            fields['project_id'] = project_id
            cols = ', '.join(fields.keys())
            placeholders = ', '.join(['?'] * len(fields))
            with get_db() as conn:
                conn.execute(
                    f'INSERT INTO nodes (project_id, id, type, config, position, status, output, output_images, output_videos, error_log, data) '
                    f'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    (project_id, node_id,
                     fields.get('type', ''), fields.get('config', '{}'),
                     fields.get('position', '{"x":0,"y":0}'), fields.get('status', 'idle'),
                     fields.get('output'), fields.get('output_images', '[]'),
                     fields.get('output_videos', '[]'), fields.get('error_log', ''),
                     fields.get('data', '{}'))
                )

        return Project.get_node(project_id, node_id)

    @staticmethod
    def get_node(project_id: str, node_id: str) -> dict | None:
        """获取节点"""
        with get_db() as conn:
            row = conn.execute(
                'SELECT * FROM nodes WHERE id = ? AND project_id = ?',
                (node_id, project_id)
            ).fetchone()
        if not row:
            return None
        d = dict(row)
        for key in ('config', 'position', 'data', 'output_images', 'output_videos'):
            if key in d and isinstance(d[key], str):
                try:
                    d[key] = json.loads(d[key])
                except (json.JSONDecodeError, TypeError):
                    pass
        return d

    @staticmethod
    def delete_node(project_id: str, node_id: str) -> bool:
        """删除节点"""
        with get_db() as conn:
            cur = conn.execute(
                'DELETE FROM nodes WHERE id = ? AND project_id = ?',
                (node_id, project_id)
            )
        return cur.rowcount > 0

    @staticmethod
    def list_nodes(project_id: str) -> list[dict]:
        """列出项目所有节点"""
        with get_db() as conn:
            rows = conn.execute(
                'SELECT * FROM nodes WHERE project_id = ?', (project_id,)
            ).fetchall()
        result = []
        for row in rows:
            d = dict(row)
            for key in ('config', 'position', 'data', 'output_images', 'output_videos'):
                if key in d and isinstance(d[key], str):
                    try:
                        d[key] = json.loads(d[key])
                    except (json.JSONDecodeError, TypeError):
                        pass
            result.append(d)
        return result

    # ── 连接操作 ─────────────────────────────────────────────

    @staticmethod
    def save_connection(project_id: str, source: str, target: str,
                        source_port: str = '', target_port: str = '') -> dict:
        """新增连接"""
        with get_db() as conn:
            cur = conn.execute(
                '''INSERT INTO connections (project_id, source, source_port, target, target_port)
                   VALUES (?, ?, ?, ?, ?)''',
                (project_id, source, source_port, target, target_port)
            )
            cid = cur.lastrowid
        return {
            'id': cid, 'project_id': project_id,
            'source': source, 'source_port': source_port,
            'target': target, 'target_port': target_port
        }

    @staticmethod
    def delete_connection(project_id: str, connection_id: int) -> bool:
        """删除连接"""
        with get_db() as conn:
            cur = conn.execute(
                'DELETE FROM connections WHERE id = ? AND project_id = ?',
                (connection_id, project_id)
            )
        return cur.rowcount > 0

    @staticmethod
    def list_connections(project_id: str) -> list[dict]:
        """列出项目所有连接"""
        with get_db() as conn:
            rows = conn.execute(
                'SELECT * FROM connections WHERE project_id = ?', (project_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    # ── 全量加载 / 保存 ──────────────────────────────────────

    @staticmethod
    def load_project(project_id: str) -> dict | None:
        """加载项目完整状态（兼容旧格式）"""
        project = Project.get(project_id)
        if not project:
            return None
        nodes = Project.list_nodes(project_id)
        connections = Project.list_connections(project_id)

        # 转换为旧格式兼容的 dict
        nodes_dict = {}
        for n in nodes:
            nid = n.pop('id')
            nodes_dict[nid] = n

        edges = [
            {'id': c['id'],
             'source': c['source'], 'source_port': c.get('source_port', ''),
             'target': c['target'], 'target_port': c.get('target_port', '')}
            for c in connections
        ]

        return {
            'nodes': nodes_dict,
            'edges': edges,
            'settings': {}
        }

    @staticmethod
    def save_project(project_id: str, state: dict) -> None:
        """保存项目完整状态"""
        Project.update(project_id, updated_at=datetime.now().isoformat())

        # 节点
        existing_nodes = {n['id'] for n in Project.list_nodes(project_id)}
        incoming_nodes = set(state.get('nodes', {}).keys())

        # 删除被移除的节点
        for nid in existing_nodes - incoming_nodes:
            Project.delete_node(project_id, nid)

        # 保存当前节点
        for node_id, node_data in state.get('nodes', {}).items():
            node_data = {k: v for k, v in node_data.items()
                         if k not in ('id', 'project_id')}
            Project.save_node(project_id, node_id, **node_data)

        # 连接：先删后插
        with get_db() as conn:
            conn.execute('DELETE FROM connections WHERE project_id = ?', (project_id,))

        for edge in state.get('edges', []):
            Project.save_connection(
                project_id,
                source=edge.get('source', ''),
                target=edge.get('target', ''),
                source_port=edge.get('source_port', ''),
                target_port=edge.get('target_port', '')
            )

    # ── 数据迁移 ────────────────────────────────────────────

    @staticmethod
    def migrate_from_json(state_file: str) -> str:
        """
        从旧 JSON 格式迁移到数据库。
        读取 cache/project_state.json，导入到默认项目。
        返回新项目的 project_id。
        """
        import json
        with open(state_file, 'r', encoding='utf-8') as f:
            state = json.load(f)

        # 创建默认项目
        project = Project.create(name='迁移项目')
        pid = project['id']
        Project.save_project(pid, state)
        return pid
