from ikarus.upstream.aggregator import Aggregator
from ikarus.upstream.client import FakeUpstreamClient, RemoteTool
from ikarus.tools.registry import ToolEffect
from ikarus.labels import Trust

def _gmail():
    return FakeUpstreamClient("gmail", tools=[
        RemoteTool("list_recent", "List recent",
                   {"type": "object", "properties": {"n": {"type": "number"}}}),
        RemoteTool("send", "Send mail",
                   {"type": "object", "properties": {"to": {"type": "string"},
                                                     "body": {"type": "string"}}}),
    ], results={"list_recent": "inbox text", "send": "ok"})

def test_aggregator_registers_namespaced_tools_with_effect():
    agg = Aggregator([_gmail()])
    agg.connect()
    reg = agg.registry
    assert reg.effect_of("gmail.list_recent") is ToolEffect.READ
    assert reg.effect_of("gmail.send") is ToolEffect.SINK
    assert "to" in reg.get("gmail.send").sensitive_args  # string args of a sink

def test_aggregator_tool_funcs_execute_and_label_untrusted():
    agg = Aggregator([_gmail()])
    agg.connect()
    out = agg.tool_funcs["gmail.list_recent"](n=3)
    assert out == "inbox text"
    # The evaluator labels tool output UNTRUSTED; here we assert the call routes
    # to the right upstream and returns the raw value.
    assert agg.tool_funcs["gmail.send"](to="a@b.com", body="x") == "ok"

def test_catalog_exposes_typed_signatures():
    agg = Aggregator([_gmail()])
    agg.connect()
    cat = agg.catalog()
    entry = next(c for c in cat if c["name"] == "gmail.send")
    assert entry["effect"] == "SINK"
    assert entry["args"]["to"] == "string"
