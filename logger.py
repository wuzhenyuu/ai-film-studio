"""
AI Film Studio - 日志模块
提供 API 请求日志、错误日志、操作日志
"""
import os
import logging
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler

# 日志目录
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

# 日志格式
LOG_FORMAT = '%(asctime)s | %(levelname)-8s | %(message)s'
DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

def _create_logger(name: str, filename: str, level=logging.INFO) -> logging.Logger:
    """创建日志记录器"""
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 避免重复添加 handler
    if logger.handlers:
        return logger
    
    # 文件处理器 - 按天分割，保留 30 天
    file_handler = TimedRotatingFileHandler(
        filename=os.path.join(LOG_DIR, filename),
        when='midnight',
        interval=1,
        backupCount=30,
        encoding='utf-8'
    )
    file_handler.suffix = '%Y-%m-%d.log'
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
    logger.addHandler(file_handler)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
    logger.addHandler(console_handler)
    
    return logger

# ── 三种日志实例 ─────────────────────────────────────────────

# API 请求日志
api_logger = _create_logger('api', 'api.log')

# 错误日志
error_logger = _create_logger('error', 'error.log', level=logging.ERROR)

# 操作日志（节点状态、文件上传等）
operation_logger = _create_logger('operation', 'operation.log')

# ── 便捷函数 ────────────────────────────────────────────────

def log_api(method: str, path: str, status_code: int, duration_ms: float, params: dict = None):
    """记录 API 请求"""
    msg = f"{method} {path} | {status_code} | {duration_ms:.0f}ms"
    if params:
        # 截断过长的参数
        params_str = str(params)[:200]
        msg += f" | params={params_str}"
    api_logger.info(msg)

def log_error(module: str, error: Exception, detail: str = None):
    """记录错误"""
    msg = f"[{module}] {type(error).__name__}: {error}"
    if detail:
        msg += f"\n{detail}"
    error_logger.error(msg, exc_info=True)

def log_operation(action: str, target: str, detail: str = None):
    """记录操作"""
    msg = f"{action} | {target}"
    if detail:
        msg += f" | {detail}"
    operation_logger.info(msg)

def log_node_status(node_id: str, node_type: str, old_status: str, new_status: str):
    """记录节点状态变化"""
    operation_logger.info(f"节点状态变更 | {node_type}({node_id[:8]}...) | {old_status} -> {new_status}")

def log_file_upload(filename: str, size_bytes: int):
    """记录文件上传"""
    size_kb = size_bytes / 1024
    operation_logger.info(f"文件上传 | {filename} | {size_kb:.1f}KB")

def log_task_complete(task_type: str, node_id: str, duration_ms: float = None):
    """记录任务完成"""
    msg = f"任务完成 | {task_type} | 节点={node_id[:8] if node_id else 'N/A'}..."
    if duration_ms:
        msg += f" | 耗时={duration_ms/1000:.1f}s"
    operation_logger.info(msg)

def log_task_error(task_type: str, node_id: str, error_msg: str):
    """记录任务失败"""
    operation_logger.error(f"任务失败 | {task_type} | 节点={node_id[:8] if node_id else 'N/A'}... | {error_msg}")

# ── Flask 中间件 ─────────────────────────────────────────────

import time
from functools import wraps
from flask import request

def api_log_middleware(app):
    """Flask API 日志中间件"""
    @app.before_request
    def before_request():
        request._start_time = time.time()
    
    @app.after_request
    def after_request(response):
        duration = (time.time() - getattr(request, '_start_time', time.time())) * 1000
        # 排除静态文件
        if not request.path.startswith('/static') and not request.path.startswith('/api/file'):
            log_api(request.method, request.path, response.status_code, duration)
        return response

def log_exceptions(f):
    """装饰器：捕获并记录异常"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            log_error(f.__name__, e)
            raise
    return decorated_function