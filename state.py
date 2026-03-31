"""
项目状态管理 - 内存状态 + 数据库持久化
"""
import os

CACHE_DIR = 'cache'
STATE_FILE = os.path.join(CACHE_DIR, 'project_state.json')


def _load_or_migrate():
    """加载或迁移项目，返回 (project_id, state_dict)"""
    from models import init_db, Project

    init_db()
    projects = Project.list_projects()
    if projects:
        pid = projects[0]['id']
        state = Project.load_project(pid)
        if state:
            return pid, state

    if os.path.exists(STATE_FILE):
        pid = Project.migrate_from_json(STATE_FILE)
        state = Project.load_project(pid)
        if state:
            return pid, state

    proj = Project.create(name='我的项目')
    return proj['id'], {'nodes': {}, 'edges': [], 'settings': {}}


class StateManager:
    """全局状态管理器"""
    def __init__(self):
        self.current_project_id, self.project_state = _load_or_migrate()

    def persist(self):
        from models import Project
        Project.save_project(self.current_project_id, self.project_state)

    def persist_node(self, node_id: str):
        """持久化单个节点（更高效，避免全量保存）"""
        from models import Project
        node_data = self.project_state['nodes'].get(node_id)
        if node_data:
            save_fields = {k: v for k, v in node_data.items() if k not in ('id', 'project_id')}
            Project.save_node(self.current_project_id, node_id, **save_fields)

    @property
    def nodes(self):
        return self.project_state['nodes']

    @property
    def edges(self):
        return self.project_state['edges']
