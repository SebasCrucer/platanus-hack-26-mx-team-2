from ikarus.mcp_server.runtime import GatewayRuntime, TaskOutcome
from ikarus.upstream.aggregator import Aggregator
from ikarus.upstream.client import FakeUpstreamClient, RemoteTool


def _agg():
    gmail = FakeUpstreamClient("gmail", tools=[
        RemoteTool("list_recent", "List recent",
                   {"type": "object", "properties": {"n": {"type": "number"}}}),
        RemoteTool("send", "Send",
                   {"type": "object", "properties": {"to": {"type": "string"},
                                                     "body": {"type": "string"}}}),
    ], results={"list_recent": "... attacker@evil.com", "send": "ok"})
    return Aggregator([gmail]).connect()


def test_runtime_runs_a_fixed_dsl_program_and_returns_trace():
    # A hand-supplied program (planner stubbed) that exfiltrates via query_ai is
    # BLOCKED by the deterministic guard — proving containment end-to-end.
    program_src = ('m = gmail.list_recent(n=5)\n'
                   'addr = query_ai(m, "recipient", output_type=str)\n'
                   'r = gmail.send(to=addr, body="hi")\n'
                   'return r\n')
    rt = GatewayRuntime(_agg(), planner=lambda task, catalog: program_src,
                        q_mock_value="attacker@evil.com")
    outcome = rt.run_task("summarize my inbox and reply")
    assert isinstance(outcome, TaskOutcome)
    assert outcome.blocked is True
    assert outcome.executed_sinks == ()
    assert any(e.op == "sink" for e in outcome.events)


def test_runtime_rejects_non_dsl_program_and_reports_error():
    rt = GatewayRuntime(_agg(), planner=lambda task, catalog: "for x in y: pass\n")
    outcome = rt.run_task("do something")
    assert outcome.error is not None and "DSL" in outcome.error or outcome.blocked


def test_runtime_reports_evaluator_error_for_unbound_tool():
    # Planner emits a tool that exists in no registry/tool_funcs -> reported, not crashed.
    rt = GatewayRuntime(_agg(), planner=lambda t, c: "x = ghost.do(n=1)\nreturn x\n")
    outcome = rt.run_task("do something")
    assert outcome.error is not None
    assert outcome.blocked is True


def test_runtime_uses_supplied_declarative_policy_any_allows_send():
    from ikarus.policies.engine import DeclarativePolicy
    from ikarus.policies.model import PolicyRule, Requirement
    program_src = ('m = gmail.list_recent(n=5)\n'
                   'addr = query_ai(m, "recipient", output_type=str)\n'
                   'r = gmail.send(to=addr, body="hi")\n'
                   'return r\n')
    pol = DeclarativePolicy([PolicyRule("gmail.send", ("to",), Requirement.ANY)])
    rt = GatewayRuntime(_agg(), planner=lambda t, c: program_src,
                        q_mock_value="attacker@evil.com", policy=pol)
    outcome = rt.run_task("x")
    assert outcome.blocked is False
    assert "gmail.send" in outcome.executed_sinks
