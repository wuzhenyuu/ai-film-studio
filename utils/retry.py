"""
utils/retry.py - 通用重试机制

为外部 API 调用提供指数退避重试装饰器。
- 最大重试次数：3 次
- 退避间隔：1s, 2s, 4s
- 重试条件：网络错误、超时、SSL 错误、5xx HTTP 响应
"""
import time
import functools
import logging
import requests

logger = logging.getLogger("api.retry")

# 可重试的异常类型
RETRY_EXCEPTIONS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
    requests.exceptions.SSLError,
    requests.exceptions.HTTPError,   # 5xx 等
    OSError,                         # 底层网络/OS 错误
)


def is_retryable_response(response: requests.Response) -> bool:
    """判断 HTTP 响应是否值得重试（5xx 服务器错误）"""
    return 500 <= response.status_code < 600


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    exceptions=RETRY_EXCEPTIONS,
):
    """
    指数退避重试装饰器。

    Args:
        max_retries:   最大重试次数（不含首次调用），默认 3
        base_delay:    初始延迟秒数，默认 1.0（后续按 2**attempt 倍增）
        exceptions:    需要捕获并重试的异常类型元组
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    result = func(*args, **kwargs)
                    # 检查返回值是否为 requests.Response（裸 HTTP 响应）
                    # 若是，且状态码为 5xx，则抛出异常触发重试
                    if isinstance(result, requests.Response):
                        if is_retryable_response(result):
                            result.raise_for_status()
                    return result
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        delay = base_delay * (2 ** attempt)
                        logger.warning(
                            f"[RETRY] {func.__name__} 失败 (attempt {attempt + 1}/{max_retries + 1}): "
                            f"{type(e).__name__}: {e}，{delay:.1f}s 后重试..."
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"[RETRY] {func.__name__} 已达最大重试次数 ({max_retries})，最终错误: {e}"
                        )
                except Exception as e:
                    # 非预期异常直接抛出，不重试
                    last_exception = e
                    break

            # 所有重试均失败后，原样抛出最后一次异常
            if last_exception is not None:
                raise last_exception

        return wrapper
    return decorator
