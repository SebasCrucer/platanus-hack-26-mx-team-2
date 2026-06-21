"""Evaluate declarative rules per tool-call (doc §6.4). Implements the
SecurityPolicy protocol so it drops into the evaluator. No matching rule ->
safe default (deny-by-default on any UNTRUSTED arg)."""
from typing import Mapping
from ikarus.labels import Tainted, Trust
from ikarus.policy import Decision, DenyUntrustedArgsPolicy
from ikarus.policies.model import PolicyRule, Requirement
from ikarus.tools.registry import ToolRegistry

class DeclarativePolicy:
    def __init__(self, rules: list[PolicyRule]):
        self._rules = {r.tool: r for r in rules}
        self._default = DenyUntrustedArgsPolicy()

    def evaluate(self, tool: str, args: Mapping[str, Tainted],
                 registry: ToolRegistry) -> Decision:
        registry.get(tool)  # raises KeyError for unknown tools (caller guards)
        rule = self._rules.get(tool)
        if rule is None:
            return self._default.evaluate(tool, args, registry)
        if rule.requirement is Requirement.ANY:
            return Decision(True, f"allowed: rule for {tool} permits any provenance")
        for name in rule.sensitive_args:
            tainted = args.get(name)
            if tainted is None:
                return Decision(False, f"missing arg '{name}' for {tool}")
            if tainted.provenance.trust is Trust.UNTRUSTED:
                return Decision(
                    False,
                    f"BLOCKED: arg '{name}' of {tool} is UNTRUSTED "
                    f"(rule requires trusted; provenance: {tainted.provenance.source})")
        return Decision(True, f"allowed: sensitive args of {tool} are TRUSTED")
