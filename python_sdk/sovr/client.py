"""
SOVR Python Client
"""

import os
import json
import time
import hashlib
import urllib.request
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime

from .models import CheckResult, Decision, AuditLog
from .exceptions import SovrError, BlockedError, ConfigError


@dataclass
class SovrConfig:
    """SOVR配置"""
    api_key: str = ""
    api_url: str = "https://api.sovrapp.com"
    timeout: int = 5000  # ms
    retry_count: int = 3
    offline_mode: bool = False
    local_rules_path: Optional[str] = None
    
    # 默认行为
    default_action_on_error: str = "allow"  # allow, block, warn
    log_all_decisions: bool = True
    
    # 行业配置
    industry: Optional[str] = None
    compliance_mode: bool = False
    
    @classmethod
    def from_env(cls) -> "SovrConfig":
        """从环境变量加载配置"""
        return cls(
            api_key=os.environ.get("SOVR_API_KEY", ""),
            api_url=os.environ.get("SOVR_API_URL", "https://api.sovrapp.com"),
            timeout=int(os.environ.get("SOVR_TIMEOUT", "5000")),
            industry=os.environ.get("SOVR_INDUSTRY"),
            compliance_mode=os.environ.get("SOVR_COMPLIANCE", "").lower() == "true",
        )


class Sovr:
    """SOVR客户端"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        config: Optional[SovrConfig] = None,
        **kwargs
    ):
        if config:
            self.config = config
        else:
            self.config = SovrConfig.from_env()
        
        if api_key:
            self.config.api_key = api_key
        
        # 覆盖配置
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
        
        # 本地缓存
        self._rules_cache: Dict[str, Any] = {}
        self._decisions: List[Decision] = []
        
        # 加载本地规则
        if self.config.local_rules_path:
            self._load_local_rules()
    
    def _load_local_rules(self):
        """加载本地规则文件"""
        path = self.config.local_rules_path
        if path and os.path.exists(path):
            with open(path, "r") as f:
                self._rules_cache = json.load(f)
    
    def _api_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """发送API请求"""
        if not self.config.api_key and not self.config.offline_mode:
            raise ConfigError("API key required (set SOVR_API_KEY or pass api_key)")
        
        url = f"{self.config.api_url}{endpoint}"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
            "X-SOVR-SDK": f"python/{__import__('sovr').__version__}",
        }
        
        body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout / 1000) as resp:
                return json.loads(resp.read())
        except Exception as e:
            if self.config.default_action_on_error == "block":
                raise SovrError(f"API error, blocking by default: {e}")
            return {"allowed": self.config.default_action_on_error == "allow", "error": str(e)}
    
    def check(
        self,
        action: str,
        context: Optional[Dict[str, Any]] = None,
        agent_id: Optional[str] = None,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> CheckResult:
        """
        检查操作是否允许
        
        Args:
            action: 操作类型 (file_delete, code_exec, api_call, etc.)
            context: 操作上下文 (路径, 参数等)
            agent_id: AI代理标识
            user_id: 用户标识
            metadata: 额外元数据
        
        Returns:
            CheckResult: 检查结果
        """
        start_time = time.time()
        
        request_data = {
            "action": action,
            "context": context or {},
            "agent_id": agent_id,
            "user_id": user_id,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat(),
            "industry": self.config.industry,
        }
        
        # 生成请求哈希
        request_hash = hashlib.sha256(
            json.dumps(request_data, sort_keys=True).encode()
        ).hexdigest()[:16]
        
        # 离线模式或本地规则
        if self.config.offline_mode or self._rules_cache:
            result = self._check_local(request_data)
        else:
            response = self._api_request("/v1/check", request_data)
            result = CheckResult(
                allowed=response.get("allowed", True),
                action=response.get("action", "allow"),
                reason=response.get("reason"),
                rule_id=response.get("rule_id"),
                risk_level=response.get("risk_level", "low"),
                request_id=request_hash,
                latency_ms=int((time.time() - start_time) * 1000),
            )
        
        # 记录决策
        if self.config.log_all_decisions:
            decision = Decision(
                request_id=request_hash,
                action=action,
                result=result,
                timestamp=datetime.now(),
            )
            self._decisions.append(decision)
        
        # 合规模式下，blocked = 异常
        if self.config.compliance_mode and not result.allowed:
            raise BlockedError(f"Operation blocked: {result.reason}", result=result)
        
        return result
    
    def _check_local(self, request_data: Dict[str, Any]) -> CheckResult:
        """本地规则检查"""
        import re
        
        action = request_data.get("action", "")
        context = request_data.get("context", {})
        context_str = json.dumps(context)
        
        for rule in self._rules_cache.get("rules", []):
            if not rule.get("enabled", True):
                continue
            
            pattern = rule.get("pattern", "")
            if pattern and re.search(pattern, f"{action} {context_str}", re.IGNORECASE):
                return CheckResult(
                    allowed=rule.get("action") != "block",
                    action=rule.get("action", "allow"),
                    reason=rule.get("message"),
                    rule_id=rule.get("id"),
                    risk_level=rule.get("risk_level", "medium"),
                    request_id="local",
                    latency_ms=1,
                )
        
        return CheckResult(allowed=True, action="allow", latency_ms=1)
    
    def log(
        self,
        action: str,
        outcome: str,
        context: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        """
        记录审计日志 (不检查，只记录)
        
        Args:
            action: 操作类型
            outcome: 结果 (success, failure, error)
            context: 操作上下文
            metadata: 额外元数据
        """
        log_data = {
            "action": action,
            "outcome": outcome,
            "context": context or {},
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat(),
        }
        
        if not self.config.offline_mode:
            self._api_request("/v1/log", log_data)
        
        return AuditLog(
            action=action,
            outcome=outcome,
            timestamp=datetime.now(),
        )
    
    def get_decisions(self, limit: int = 100) -> List[Decision]:
        """获取最近的决策记录"""
        return self._decisions[-limit:]
    
    def require_approval(
        self,
        action: str,
        reason: str,
        approvers: Optional[List[str]] = None,
        timeout_seconds: int = 300,
    ) -> bool:
        """
        请求人工审批
        
        Args:
            action: 操作描述
            reason: 审批原因
            approvers: 审批人列表
            timeout_seconds: 超时时间
        
        Returns:
            bool: 是否批准
        """
        request_data = {
            "action": action,
            "reason": reason,
            "approvers": approvers,
            "timeout_seconds": timeout_seconds,
        }
        
        response = self._api_request("/v1/approval", request_data)
        return response.get("approved", False)


# 便捷函数
_default_client: Optional[Sovr] = None

def get_client() -> Sovr:
    """获取默认客户端"""
    global _default_client
    if _default_client is None:
        _default_client = Sovr()
    return _default_client

def check(action: str, **kwargs) -> CheckResult:
    """快捷检查函数"""
    return get_client().check(action, **kwargs)

def log(action: str, outcome: str, **kwargs) -> AuditLog:
    """快捷日志函数"""
    return get_client().log(action, outcome, **kwargs)
