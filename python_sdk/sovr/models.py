"""
SOVR数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class CheckResult:
    """检查结果"""
    allowed: bool
    action: str = "allow"  # allow, block, warn, require_approval
    reason: Optional[str] = None
    rule_id: Optional[str] = None
    risk_level: str = "low"  # low, medium, high, critical
    request_id: Optional[str] = None
    latency_ms: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __bool__(self) -> bool:
        return self.allowed
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "action": self.action,
            "reason": self.reason,
            "rule_id": self.rule_id,
            "risk_level": self.risk_level,
            "request_id": self.request_id,
            "latency_ms": self.latency_ms,
            "metadata": self.metadata,
        }


@dataclass
class Decision:
    """决策记录"""
    request_id: str
    action: str
    result: CheckResult
    timestamp: datetime = field(default_factory=datetime.now)
    agent_id: Optional[str] = None
    user_id: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "action": self.action,
            "result": self.result.to_dict(),
            "timestamp": self.timestamp.isoformat(),
            "agent_id": self.agent_id,
            "user_id": self.user_id,
            "context": self.context,
        }


@dataclass
class AuditLog:
    """审计日志"""
    action: str
    outcome: str  # success, failure, error
    timestamp: datetime = field(default_factory=datetime.now)
    context: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    log_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "action": self.action,
            "outcome": self.outcome,
            "timestamp": self.timestamp.isoformat(),
            "context": self.context,
            "metadata": self.metadata,
            "log_id": self.log_id,
        }


@dataclass
class Rule:
    """规则定义"""
    id: str
    name: str
    pattern: str
    action: str = "block"  # block, warn, log, require_approval
    risk_level: str = "medium"
    description: Optional[str] = None
    enabled: bool = True
    compliance: list = field(default_factory=list)
    
    def matches(self, text: str) -> bool:
        import re
        try:
            return bool(re.search(self.pattern, text, re.IGNORECASE))
        except re.error:
            return False


@dataclass
class ApprovalRequest:
    """审批请求"""
    id: str
    action: str
    reason: str
    requester: str
    approvers: list
    status: str = "pending"  # pending, approved, denied, expired
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None


@dataclass
class Incident:
    """安全事件"""
    id: str
    severity: str  # low, medium, high, critical
    action: str
    rule_id: str
    description: str
    timestamp: datetime = field(default_factory=datetime.now)
    resolved: bool = False
    resolution: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "severity": self.severity,
            "action": self.action,
            "rule_id": self.rule_id,
            "description": self.description,
            "timestamp": self.timestamp.isoformat(),
            "resolved": self.resolved,
            "resolution": self.resolution,
        }
