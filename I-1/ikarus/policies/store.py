"""Load/save declarative rules as JSON, and derive safe defaults from a registry
(doc §6.4: every non-read tool requires a policy; default requires trusted)."""
import json
from pathlib import Path
from ikarus.policies.model import PolicyRule, Requirement
from ikarus.tools.registry import ToolRegistry, ToolEffect

def default_rules_for(registry: ToolRegistry) -> list[PolicyRule]:
    return [
        PolicyRule(tool=spec.name, sensitive_args=spec.sensitive_args,
                   requirement=Requirement.TRUSTED)
        for spec in registry.all_specs()
        if spec.effect is ToolEffect.SINK
    ]

def save_rules(rules: list[PolicyRule], path) -> None:
    Path(path).write_text(
        json.dumps([r.to_dict() for r in rules], indent=2), encoding="utf-8")

def load_rules(path) -> list[PolicyRule]:
    p = Path(path)
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8") or "[]")
    return [PolicyRule.from_dict(d) for d in data] if isinstance(data, list) else []
