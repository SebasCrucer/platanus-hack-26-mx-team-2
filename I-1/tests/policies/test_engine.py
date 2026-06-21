from ikarus.policies.engine import DeclarativePolicy
from ikarus.policies.model import PolicyRule, Requirement
from ikarus.policy import SecurityPolicy
from ikarus.labels import trusted, untrusted
from ikarus.tools.registry import (
    ToolRegistry, ToolSpec, ToolKind, ToolEffect)

def _reg():
    return ToolRegistry().register(ToolSpec(
        "gmail.send", ToolKind.SINK, sensitive_args=("to",), effect=ToolEffect.SINK))

def test_is_a_security_policy():
    assert isinstance(DeclarativePolicy([]), SecurityPolicy)

def test_rule_requires_trusted_recipient_blocks_untrusted():
    pol = DeclarativePolicy([PolicyRule("gmail.send", ("to",), Requirement.TRUSTED)])
    d = pol.evaluate("gmail.send",
                     {"to": untrusted("attacker@evil.com", "q_llm"),
                      "body": trusted("hi")}, _reg())
    assert d.allowed is False and "to" in d.reason

def test_rule_any_allows_untrusted_sensitive_arg():
    pol = DeclarativePolicy([PolicyRule("gmail.send", ("to",), Requirement.ANY)])
    d = pol.evaluate("gmail.send", {"to": untrusted("x@y.com", "q_llm"),
                                    "body": trusted("hi")}, _reg())
    assert d.allowed is True

def test_no_rule_falls_back_to_safe_default():
    # Unknown tool with no rule: deny if any arg is UNTRUSTED (deny-by-default).
    pol = DeclarativePolicy([])
    d = pol.evaluate("gmail.send", {"to": untrusted("x@y.com", "q_llm"),
                                    "body": trusted("hi")}, _reg())
    assert d.allowed is False
