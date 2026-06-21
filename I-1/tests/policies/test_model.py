from ikarus.policies.model import PolicyRule, Requirement

def test_rule_roundtrips_to_dict():
    rule = PolicyRule(tool="gmail.send", sensitive_args=("to",),
                      requirement=Requirement.TRUSTED)
    d = rule.to_dict()
    assert d == {"tool": "gmail.send", "sensitive_args": ["to"],
                 "requirement": "trusted"}
    assert PolicyRule.from_dict(d) == rule

def test_requirement_any_means_no_restriction():
    rule = PolicyRule(tool="gmail.send", sensitive_args=(),
                      requirement=Requirement.ANY)
    assert rule.requirement is Requirement.ANY
