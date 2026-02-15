"""
SOVR异常类
"""

from typing import Optional, Any


class SovrError(Exception):
    """SOVR基础异常"""
    
    def __init__(self, message: str, **kwargs):
        self.message = message
        self.details = kwargs
        super().__init__(message)


class BlockedError(SovrError):
    """操作被拦截"""
    
    def __init__(self, message: str, result: Optional[Any] = None, **kwargs):
        self.result = result
        super().__init__(message, **kwargs)
    
    @property
    def rule_id(self) -> Optional[str]:
        if self.result:
            return getattr(self.result, "rule_id", None)
        return None
    
    @property
    def risk_level(self) -> Optional[str]:
        if self.result:
            return getattr(self.result, "risk_level", None)
        return None


class ConfigError(SovrError):
    """配置错误"""
    pass


class APIError(SovrError):
    """API调用错误"""
    
    def __init__(self, message: str, status_code: Optional[int] = None, **kwargs):
        self.status_code = status_code
        super().__init__(message, **kwargs)


class TimeoutError(SovrError):
    """超时错误"""
    pass


class ValidationError(SovrError):
    """验证错误"""
    
    def __init__(self, message: str, field: Optional[str] = None, **kwargs):
        self.field = field
        super().__init__(message, **kwargs)


class ApprovalDeniedError(BlockedError):
    """审批被拒绝"""
    pass


class ApprovalTimeoutError(BlockedError):
    """审批超时"""
    pass
