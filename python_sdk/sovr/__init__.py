"""
SOVR Python SDK
AI责任层 - 让信任变得廉价

Usage:
    from sovr import Sovr, gate_check
    
    # 初始化
    client = Sovr(api_key="your-key")
    
    # 检查操作
    result = client.check(
        action="file_delete",
        context={"path": "/important/file.txt"},
        agent_id="my-agent"
    )
    
    if result.allowed:
        # 执行操作
        pass
    else:
        print(f"Blocked: {result.reason}")

    # 装饰器方式
    @gate_check(action="code_execution")
    def run_code(code):
        exec(code)
"""

__version__ = "0.1.0"
__author__ = "SOVR Team"

from .client import Sovr, SovrConfig
from .decorators import gate_check, require_approval
from .models import CheckResult, Decision, AuditLog
from .exceptions import SovrError, BlockedError, ConfigError

__all__ = [
    "Sovr",
    "SovrConfig", 
    "gate_check",
    "require_approval",
    "CheckResult",
    "Decision",
    "AuditLog",
    "SovrError",
    "BlockedError",
    "ConfigError",
]
