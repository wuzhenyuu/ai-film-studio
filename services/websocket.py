"""
services/websocket.py - WebSocket 状态推送服务
使用 Flask-SocketIO 实现节点状态的实时推送
"""
from flask_socketio import SocketIO, emit, join_room, leave_room

# 全局 SocketIO 实例（由 app.py 初始化）
socketio: SocketIO = None


def init_socketio(app):
    """初始化 SocketIO 并绑定事件"""
    global socketio
    socketio = SocketIO(
        app,
        cors_allowed_origins="*",
        async_mode="threading",
        logger=False,
        engineio_logger=False,
        ping_timeout=60,
        ping_interval=25
    )
    _register_events()
    return socketio


def _register_events():
    """注册所有 WebSocket 事件"""
    @socketio.on("connect")
    def on_connect():
        print("[WS] Client connected")
        emit("connected", {"status": "ok"})

    @socketio.on("disconnect")
    def on_disconnect():
        print("[WS] Client disconnected")

    @socketio.on("join")
    def on_join(data):
        """客户端加入项目房间"""
        project_id = data.get("project_id", "default")
        join_room(project_id)
        emit("joined", {"project_id": project_id})

    @socketio.on("leave")
    def on_leave(data):
        """客户端离开项目房间"""
        project_id = data.get("project_id", "default")
        leave_room(project_id)

    @socketio.on("ping")
    def on_ping():
        """心跳响应"""
        emit("pong", {"ts": __import__("time").time()})


def broadcast_node_status(project_id: str, node_id: str, status: str, node_data: dict = None):
    """
    向所有订阅该项目房间的客户端广播节点状态变化

    Args:
        project_id: 项目ID
        node_id: 节点ID
        status: 新状态 (running/done/error/idle/approved)
        node_data: 节点完整数据（可选）
    """
    if socketio is None:
        return
    payload = {
        "event": "node_status_update",
        "node_id": node_id,
        "status": status,
        "data": node_data or {}
    }
    socketio.emit("node_status_update", payload, room=project_id)


def emit_to_client(project_id: str, event: str, data: dict):
    """向指定项目房间的客户端发送消息"""
    if socketio is None:
        return
    socketio.emit(event, data, room=project_id)
