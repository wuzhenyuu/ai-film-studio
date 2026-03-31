"""
图片/视频生成 API
"""
from flask import Blueprint, request

from services.llm import call_llm
from services.image_gen import (
    image_gen, image_gen_volcano, image_gen_google, comfyui_txt2img
)
from services.video_gen import (
    video_gen, comfyui_img2vid, video_gen_volcano, video_gen_google
)

bp = Blueprint('generate', __name__)


def _get_state_manager():
    """延迟导入 state_manager"""
    from shared_state import state_manager
    return state_manager


def _get_broadcast_fn():
    """延迟导入广播函数"""
    from shared_state import _broadcast_fn
    return _broadcast_fn


def _persist(node_id=None):
    sm = _get_state_manager()
    if node_id:
        sm.persist_node(node_id)
    else:
        sm.persist()


def _broadcast_node_status(node_id):
    """广播节点状态"""
    sm = _get_state_manager()
    broadcast_fn = _get_broadcast_fn()
    if broadcast_fn and node_id:
        nd = sm.project_state['nodes'].get(node_id, {})
        broadcast_fn(node_id, nd.get('status', 'done'), nd)


@bp.route('/api/llm', methods=['POST'])
def llm():
    resp = call_llm(_get_state_manager().project_state, _persist)
    node_id = request.json.get('node_id') if request.is_json and request.json else None
    _broadcast_node_status(node_id)
    return resp


@bp.route('/api/image_gen', methods=['POST'])
def img_gen():
    resp = image_gen(_get_state_manager().project_state, _persist)
    node_id = request.json.get('node_id') if request.is_json and request.json else None
    _broadcast_node_status(node_id)
    return resp


@bp.route('/api/image_gen_volcano', methods=['POST'])
def img_gen_volcano():
    resp = image_gen_volcano(_get_state_manager().project_state, _persist)
    node_id = request.json.get('node_id') if request.is_json and request.json else None
    _broadcast_node_status(node_id)
    return resp


@bp.route('/api/image_gen_google', methods=['POST'])
def img_gen_google():
    resp = image_gen_google(_get_state_manager().project_state, _persist)
    node_id = request.json.get('node_id') if request.is_json and request.json else None
    _broadcast_node_status(node_id)
    return resp


@bp.route('/api/comfyui/txt2img', methods=['POST'])
def comfy_txt2img():
    resp = comfyui_txt2img(_get_state_manager().project_state, _persist)
    node_id = request.json.get('node_id') if request.is_json and request.json else None
    _broadcast_node_status(node_id)
    return resp


@bp.route('/api/comfyui/img2vid', methods=['POST'])
def comfy_img2vid():
    resp = comfyui_img2vid(_get_state_manager().project_state, _persist)
    node_id = request.json.get('node_id') if request.is_json and request.json else None
    _broadcast_node_status(node_id)
    return resp


@bp.route('/api/video_gen', methods=['POST'])
def vid_gen():
    resp = video_gen(_get_state_manager().project_state, _persist)
    node_id = request.json.get('node_id') if request.is_json and request.json else None
    _broadcast_node_status(node_id)
    return resp


@bp.route('/api/video_gen_volcano', methods=['POST'])
def vid_gen_volcano():
    resp = video_gen_volcano(_get_state_manager().project_state, _persist)
    node_id = request.json.get('node_id') if request.is_json and request.json else None
    _broadcast_node_status(node_id)
    return resp


@bp.route('/api/video_gen_google', methods=['POST'])
def vid_gen_google():
    resp = video_gen_google(_get_state_manager().project_state, _persist)
    node_id = request.json.get('node_id') if request.is_json and request.json else None
    _broadcast_node_status(node_id)
    return resp
