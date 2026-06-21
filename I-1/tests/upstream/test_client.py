from ikarus.upstream.client import FakeUpstreamClient, RemoteTool

def test_fake_lists_tools_with_schema():
    client = FakeUpstreamClient("gmail", tools=[
        RemoteTool("list_recent", "List recent emails",
                   {"type": "object", "properties": {"n": {"type": "number"}}}),
        RemoteTool("send", "Send an email",
                   {"type": "object", "properties": {"to": {"type": "string"}}}),
    ], results={"list_recent": "inbox text", "send": "ok"})
    tools = client.list_tools()
    assert {t.name for t in tools} == {"list_recent", "send"}

def test_fake_call_returns_configured_result():
    client = FakeUpstreamClient("gmail", tools=[], results={"send": "sent:1"})
    assert client.call("send", {"to": "a@b.com"}) == "sent:1"
