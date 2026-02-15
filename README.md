# SOVR Python SDK

> AI Responsibility Layer - Make trust cheap.

SOVR adds accountability to AI agents. Every decision logged, auditable, stoppable.

## Installation

```bash
pip install sovr
```

## Quick Start

```python
from sovr import Sovr, gate_check

# Initialize client
client = Sovr(api_key="your-api-key")

# Check an operation
result = client.check(
    action="file_delete",
    context={"path": "/important/file.txt"},
    agent_id="my-agent"
)

if result.allowed:
    # Proceed with operation
    os.remove("/important/file.txt")
else:
    print(f"Blocked: {result.reason}")
```

## Decorator Pattern

```python
from sovr import gate_check

@gate_check(action="file_delete")
def delete_file(path: str):
    """This function is automatically protected by SOVR"""
    os.remove(path)

# Will raise BlockedError if operation is not allowed
delete_file("/sensitive/data.txt")
```

## Context Extraction

```python
@gate_check(
    action="api_call",
    context_extractor=lambda url, **kw: {"url": url, "method": kw.get("method", "GET")}
)
def call_api(url: str, method: str = "GET"):
    requests.request(method, url)
```

## Offline Mode

```python
# Use local rules when API is unavailable
client = Sovr(
    offline_mode=True,
    local_rules_path="./sovr_rules.json"
)
```

## Environment Variables

```bash
export SOVR_API_KEY="your-api-key"
export SOVR_API_URL="https://api.sovrapp.com"
export SOVR_INDUSTRY="fintech"  # Optional: fintech, healthtech, legaltech
export SOVR_COMPLIANCE="true"   # Optional: enable compliance mode
```

## Industry Compliance

```python
# Financial services
client = Sovr(
    api_key="...",
    industry="fintech",
    compliance_mode=True  # Raises exception on blocked operations
)

# Healthcare
client = Sovr(industry="healthtech", compliance_mode=True)
```

## Audit Logging

```python
from sovr import audit_log

@audit_log(action="database_query")
def query_database(sql: str):
    """All calls are logged to SOVR audit trail"""
    return db.execute(sql)
```

## Require Approval

```python
from sovr import require_approval

@require_approval(
    reason="High-value transaction",
    approvers=["manager@company.com"],
    timeout_seconds=300
)
def transfer_funds(amount: float, to_account: str):
    """Requires human approval before execution"""
    bank.transfer(amount, to_account)
```

## Context Manager

```python
from sovr.decorators import SovrContext

with SovrContext(action="batch_operation", agent_id="my-agent"):
    # All operations within this context are tracked
    process_file_1()
    process_file_2()
    process_file_3()
```

## Error Handling

```python
from sovr import BlockedError

try:
    delete_critical_file()
except BlockedError as e:
    print(f"Operation blocked: {e.message}")
    print(f"Rule: {e.rule_id}")
    print(f"Risk level: {e.risk_level}")
```

## Integration with LangChain

```python
from langchain.agents import AgentExecutor
from sovr.integrations.langchain import SovrCallback

agent = AgentExecutor(
    agent=...,
    tools=...,
    callbacks=[SovrCallback(api_key="...")]
)
```

## Links

- [Documentation](https://docs.sovrapp.com)
- [GitHub](https://github.com/xie38388/sovr)
- [API Reference](https://docs.sovrapp.com/api)

## License

MIT
