"""Evaluate declarative rules per tool-call (doc §6.4). Implements the
SecurityPolicy protocol so it drops into the evaluator. No matching rule ->
safe default (deny-by-default on any UNTRUSTED arg)."""
from typing import Mapping
from ikarus.labels import Tainted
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
        # TRUSTED: never weaker than deny-by-default — block if ANY arg is UNTRUSTED
        # (protects body/content, not just the named sensitive args).
        return self._default.evaluate(tool, args, registry)
