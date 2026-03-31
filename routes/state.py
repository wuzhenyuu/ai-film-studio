"""
项目状态 API
"""
from flask import Blueprint, jsonify, request

from logger import log_node_status

bp = Blueprint('state', __name__)


def _get_state_manager():
    """延迟导入 state_manager，避免循环导入"""
    from shared_state import state_manager
    return state_manager


@bp.route('/api/state', methods=['GET'])
def get_state():
    sm = _get_state_manager()
    return jsonify(sm.project_state)


@bp.route('/api/state', methods=['POST'])
def set_state():
    sm = _get_state_manager()
    sm.project_state = request.json
    sm.persist()
    return jsonify({'ok': True})


@bp.route('/api/settings', methods=['GET', 'POST'])
def settings():
    sm = _get_state_manager()
    if request.method == 'GET':
        return jsonify(sm.project_state.get('settings', {}))
    sm.project_state['settings'] = request.json
    sm.persist()
    return jsonify({'ok': True})
