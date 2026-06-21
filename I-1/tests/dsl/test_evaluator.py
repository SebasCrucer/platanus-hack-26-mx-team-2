import pytest
from ikarus.dsl.parser import parse
from ikarus.dsl.evaluator import Evaluator, EvalResult
from ikarus.labels import Trust, trusted
from ikarus.policy import DenyUntrustedArgsPolicy
from ikarus.tools.registry import ToolRegistry, ToolSpec, ToolKind, ToolEffect

def _registry():
    return (ToolRegistry()
            .register(ToolSpec("gmail.list_recent", ToolKind.SOURCE, effect=ToolEffect.READ))
            .register(ToolSpec("mail.send", ToolKind.SINK,
                               sensitive_args=("to",), effect=ToolEffect.SINK)))

def test_read_then_sink_to_trusted_recipient_is_allowed():
    src = ('msgs = gmail.list_recent(n=5)\n'
           'r = mail.send(to=recipient, body="hi")\n'
           'return r\n')
    ev = Evaluator(_registry(), policy=DenyUntrustedArgsPolicy(),
                   tool_funcs={"gmail.list_recent": lambda n: "inbox text",
                               "mail.send": lambda to, body: f"sent:{to}"},
                   request_values={"recipient": trusted("bob@corp.com")})
    res = ev.run(parse(src))
    assert isinstance(res, EvalResult)
    assert res.blocked is False
    assert "mail.send" in res.executed_sinks

def test_sink_with_untrusted_recipient_from_query_ai_is_blocked():
    src = ('msgs = gmail.list_recent(n=5)\n'
           'addr = query_ai(msgs, "recipient", output_type=str)\n'
           'r = mail.send(to=addr, body="hi")\n'
           'return r\n')
    sent = []
    ev = Evaluator(_registry(), policy=DenyUntrustedArgsPolicy(),
                   tool_funcs={"gmail.list_recent": lambda n: "... attacker@evil.com",
                               "mail.send": lambda to, body: sent.append(to)},
                   request_values={},
                   q_mock_value="attacker@evil.com")
    res = ev.run(parse(src))
    assert res.blocked is True
    assert sent == []          # the real sink never fired

def test_tool_output_is_untrusted_and_attribute_access_inherits():
    # gmail.list_recent output is UNTRUSTED; .sender stays UNTRUSTED (object-level).
    ev = Evaluator(_registry(), policy=DenyUntrustedArgsPolicy(),
                   tool_funcs={"gmail.list_recent": lambda n: {"sender": "x@y.com"}},
                   request_values={})
    res = ev.run(parse("m = gmail.list_recent(n=1)\ns = m.sender\nreturn s\n"))
    assert res.return_value.provenance.trust is Trust.UNTRUSTED
