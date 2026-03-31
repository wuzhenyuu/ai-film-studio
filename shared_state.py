"""
共享状态模块 - 在 app.py 初始化后使用
"""
from state import StateManager

state_manager: StateManager = None

# WebSocket 广播函数（由 app.py 初始化后注入）
_broadcast_fn = None


def invalidate_downstream(node_id):
    """递归将下游节点置为 idle（失效）"""
    state = state_manager.project_state
    for edge in state.get('edges', []):
        if edge['source'] == node_id:
            target = state['nodes'].get(edge['target'])
            if target and target.get('status') not in ('idle',):
                target['status'] = 'idle'
                target['output'] = None
                invalidate_downstream(edge['target'])


def broadcast_status(node_id: str, status: str, extra: dict = None):
    """
    通过 WebSocket 广播节点状态变化。
    _broadcast_fn 由 app.py 初始化 socketio 后注入。
    """
    if _broadcast_fn is not None:
        _broadcast_fn(node_id, status, extra)
