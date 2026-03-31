"""
AI Film Studio - 后端主程序
运行方式: python app.py
"""
import os, sys
from flask import Flask, send_from_directory
from flask_cors import CORS

# ── 路径：确保 utils 可导入 ──────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

from logger import api_log_middleware

# ── 共享状态初始化 ──────────────────────────────────────────
import shared_state
from state import StateManager
shared_state.state_manager = StateManager()

# ── WebSocket 初始化 ────────────────────────────────────────
from services.websocket import init_socketio, broadcast_node_status

def _broadcast_fn(node_id, status, extra):
    """将节点状态变化广播给所有 WebSocket 客户端"""
    from shared_state import state_manager
    broadcast_node_status(state_manager.current_project_id, node_id, status, extra)

# 注入广播函数（必须在其他模块导入 shared_state 之后）
import shared_state
shared_state._broadcast_fn = _broadcast_fn

# ── 注入上传目录到 services ─────────────────────────────────
from services import image_gen, video_gen
image_gen.UPLOAD_DIR = video_gen.UPLOAD_DIR = os.path.join('cache', 'uploads')

# ── Flask 初始化 ────────────────────────────────────────────
app = Flask(__name__, static_folder='static')
CORS(app)
api_log_middleware(app)

# ── 目录初始化 ──────────────────────────────────────────────
for d in ['cache', os.path.join('cache', 'uploads')]:
    os.makedirs(d, exist_ok=True)

# ── 静态页面 ────────────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/static/<path:path>')
def static_files(path):
    return send_from_directory('static', path)

# ── 注册蓝图 ────────────────────────────────────────────────
from routes.state import bp as state_bp
from routes.node import bp as node_bp
from routes.file import bp as file_bp
from routes.generate import bp as generate_bp

# 注入 UPLOAD_DIR 到 file_bp
file_bp.UPLOAD_DIR = os.path.join('cache', 'uploads')

app.register_blueprint(state_bp)
app.register_blueprint(node_bp)
app.register_blueprint(file_bp)
app.register_blueprint(generate_bp)

if __name__ == '__main__':
    print("=" * 50)
    print("AI Film Studio 启动成功！")
    print(f"数据库: data/project.db")
    print(f"当前项目ID: {shared_state.state_manager.current_project_id}")
    print("请在浏览器打开: http://127.0.0.1:5000")
    print("=" * 50)
    # WebSocket 初始化（如果可用）
    try:
        socketio = init_socketio(app)
        print("WebSocket: 已启用 (ws://127.0.0.1:5000)")
        socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)
    except Exception as e:
        print(f"WebSocket 初始化失败: {e}")
        print("回退到普通 Flask 模式")
        app.run(debug=True, port=5000)
