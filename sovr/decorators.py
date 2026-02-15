"""
SOVR装饰器
"""

import functools
from typing import Callable, Optional, Any, List

from .client import get_client
from .exceptions import BlockedError


def gate_check(
    action: str,
    context_extractor: Optional[Callable[..., dict]] = None,
    on_blocked: str = "raise",  # raise, return_none, return_false
    agent_id: Optional[str] = None,
):
    """
    Gate检查装饰器
    
    Args:
        action: 操作类型
        context_extractor: 从函数参数提取上下文的函数
        on_blocked: 被拦截时的行为
        agent_id: AI代理标识
    
    Usage:
        @gate_check(action="file_delete")
        def delete_file(path):
            os.remove(path)
        
        @gate_check(
            action="api_call",
            context_extractor=lambda url, **kw: {"url": url}
        )
        def call_api(url, method="GET"):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # 提取上下文
            if context_extractor:
                context = context_extractor(*args, **kwargs)
            else:
                # 默认：使用函数参数名
                import inspect
                sig = inspect.signature(func)
                params = list(sig.parameters.keys())
                context = {}
                for i, arg in enumerate(args):
                    if i < len(params):
                        context[params[i]] = str(arg)[:100]  # 截断
                context.update({k: str(v)[:100] for k, v in kwargs.items()})
            
            # 执行检查
            client = get_client()
            result = client.check(
                action=action,
                context=context,
                agent_id=agent_id,
                metadata={"function": func.__name__},
            )
            
            if not result.allowed:
                if on_blocked == "raise":
                    raise BlockedError(
                        f"Operation blocked by SOVR: {result.reason}",
                        result=result
                    )
                elif on_blocked == "return_none":
                    return None
                elif on_blocked == "return_false":
                    return False
                else:
                    raise BlockedError(
                        f"Operation blocked by SOVR: {result.reason}",
                        result=result
                    )
            
            # 执行原函数
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_approval(
    reason: str,
    approvers: Optional[List[str]] = None,
    timeout_seconds: int = 300,
):
    """
    人工审批装饰器
    
    Usage:
        @require_approval(reason="High-value transaction")
        def transfer_funds(amount):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            client = get_client()
            
            action_desc = f"{func.__name__}({args}, {kwargs})"
            approved = client.require_approval(
                action=action_desc,
                reason=reason,
                approvers=approvers,
                timeout_seconds=timeout_seconds,
            )
            
            if not approved:
                raise BlockedError(
                    f"Approval denied for: {reason}",
                    result=None
                )
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def audit_log(
    action: Optional[str] = None,
    include_result: bool = False,
):
    """
    审计日志装饰器 (只记录，不检查)
    
    Usage:
        @audit_log(action="database_query")
        def query_db(sql):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            client = get_client()
            log_action = action or func.__name__
            
            try:
                result = func(*args, **kwargs)
                outcome = "success"
                error = None
            except Exception as e:
                result = None
                outcome = "error"
                error = str(e)
                raise
            finally:
                context = {
                    "function": func.__name__,
                    "args_count": len(args),
                    "kwargs_keys": list(kwargs.keys()),
                }
                if include_result and outcome == "success":
                    context["result_type"] = type(result).__name__
                if error:
                    context["error"] = error[:200]
                
                client.log(
                    action=log_action,
                    outcome=outcome,
                    context=context,
                )
            
            return result
        
        return wrapper
    return decorator


class SovrContext:
    """
    上下文管理器
    
    Usage:
        with SovrContext(action="batch_operation", agent_id="my-agent"):
            # 所有操作使用相同上下文
            do_something()
            do_something_else()
    """
    
    def __init__(
        self,
        action: str,
        agent_id: Optional[str] = None,
        metadata: Optional[dict] = None,
    ):
        self.action = action
        self.agent_id = agent_id
        self.metadata = metadata or {}
        self._client = None
        self._start_time = None
    
    def __enter__(self):
        import time
        self._client = get_client()
        self._start_time = time.time()
        
        # 开始检查
        result = self._client.check(
            action=f"{self.action}_start",
            agent_id=self.agent_id,
            metadata=self.metadata,
        )
        
        if not result.allowed:
            raise BlockedError(f"Context blocked: {result.reason}", result=result)
        
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        import time
        duration_ms = int((time.time() - self._start_time) * 1000)
        
        outcome = "success" if exc_type is None else "error"
        
        self._client.log(
            action=f"{self.action}_end",
            outcome=outcome,
            context={
                "duration_ms": duration_ms,
                "error": str(exc_val) if exc_val else None,
            },
            metadata=self.metadata,
        )
        
        return False  # 不吞掉异常
