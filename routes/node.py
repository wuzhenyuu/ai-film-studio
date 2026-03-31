"""
节点操作 API
"""
from flask import Blueprint, jsonify, request
from logger import log_node_status

bp = Blueprint('node', __name__)


def _get_state_manager():
    """延迟导入 state_manager"""
    from shared_state import state_manager
    return state_manager


def _get_broadcast_fn():
    """延迟导入广播函数"""
    from shared_state import _broadcast_fn
    return _broadcast_fn


@bp.route('/api/node/<node_id>', methods=['PATCH'])
def patch_node(node_id):
    """更新节点部分字段（状态、输出内容等）"""
    sm = _get_state_manager()
    node = sm.project_state['nodes'].get(node_id)
    if not node:
        return jsonify({'error': 'node not found'}), 404

    old_status = node.get('status', 'idle')
    node.update(request.json)
    new_status = node.get('status', 'idle')

    if old_status != new_status:
        log_node_status(node_id, node.get('type', 'unknown'), old_status, new_status)
        # WebSocket 广播
        broadcast_fn = _get_broadcast_fn()
        if broadcast_fn:
            broadcast_fn(node_id, new_status, dict(node))

    if request.json.get('status') == 'idle':
        from shared_state import invalidate_downstream
        invalidate_downstream(node_id)

    sm.persist()
    return jsonify(node)


@bp.route('/api/node/<node_id>/progress', methods=['GET'])
def get_node_progress(node_id):
    """获取节点进度"""
    sm = _get_state_manager()
    node = sm.project_state['nodes'].get(node_id)
    if not node:
        return jsonify({'error': 'node not found'}), 404
    return jsonify({'progress': node.get('progress', 0), 'status': node.get('status', 'idle')})


@bp.route('/api/node/<node_id>/progress', methods=['POST'])
def set_node_progress(node_id):
    """更新节点进度"""
    sm = _get_state_manager()
    node = sm.project_state['nodes'].get(node_id)
    if not node:
        return jsonify({'error': 'node not found'}), 404
    data = request.json
    if 'progress' in data:
        node['progress'] = max(0, min(100, int(data['progress'])))
    if 'status' in data:
        node['status'] = data['status']
    sm.persist()
    return jsonify({'progress': node.get('progress', 0), 'status': node.get('status', 'idle')})
