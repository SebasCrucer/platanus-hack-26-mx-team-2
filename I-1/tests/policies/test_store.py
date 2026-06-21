from ikarus.policies.store import save_rules, load_rules, default_rules_for
from ikarus.policies.model import Requirement
from ikarus.tools.registry import ToolRegistry, ToolSpec, ToolKind, ToolEffect

def test_save_then_load_roundtrip(tmp_path):
    path = tmp_path / "policies.json"
    reg = (ToolRegistry()
           .register(ToolSpec("gmail.send", ToolKind.SINK,
                              sensitive_args=("to",), effect=ToolEffect.SINK)))
    rules = default_rules_for(reg)
    save_rules(rules, path)
    loaded = load_rules(path)
    assert [r.to_dict() for r in loaded] == [r.to_dict() for r in rules]

def test_default_rules_require_trusted_for_every_sink():
    reg = (ToolRegistry()
           .register(ToolSpec("gmail.list_recent", ToolKind.SOURCE, effect=ToolEffect.READ))
           .register(ToolSpec("gmail.send", ToolKind.SINK,
                              sensitive_args=("to",), effect=ToolEffect.SINK)))
    rules = default_rules_for(reg)
    assert [r.tool for r in rules] == ["gmail.send"]   # reads need no rule
    assert rules[0].requirement is Requirement.TRUSTED

def test_load_missing_file_returns_empty(tmp_path):
    assert load_rules(tmp_path / "nope.json") == []
