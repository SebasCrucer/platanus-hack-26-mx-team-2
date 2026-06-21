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

import pytest

def test_mcp_client_construction_and_protocol_shape():
    from ikarus.upstream.client import McpUpstreamClient, UpstreamClient
    c = McpUpstreamClient("gmail", command="npx", args=["-y", "gmail-mcp"], env={})
    assert isinstance(c, UpstreamClient)
    assert c.server_id == "gmail"

def test_mcp_client_call_requires_connection():
    from ikarus.upstream.client import McpUpstreamClient
    c = McpUpstreamClient("gmail", command="npx", args=[], env={})
    with pytest.raises(RuntimeError):
        c.call("send", {"to": "a@b.com"})   # not connected yet

def test_mcp_client_close_when_never_connected_is_a_safe_noop():
    from ikarus.upstream.client import McpUpstreamClient
    c = McpUpstreamClient("gmail", command="npx", args=[], env={})
    c.close()              # must not raise when there was no session
    assert c._session is None
    c.close()              # idempotent

def test_mcp_client_has_configurable_timeout():
    from ikarus.upstream.client import McpUpstreamClient
    c = McpUpstreamClient("gmail", command="npx", args=[], env={}, timeout=5.0)
    assert c._timeout == 5.0

def test_mcp_client_end_to_end_over_real_stdio():
    # Audit H2: the real transport must actually work — connect, introspect, and
    # call a live MCP stdio server (not just construct). Skips if mcp is absent.
    pytest.importorskip("mcp")
    import os
    import sys
    import pathlib
    from ikarus.upstream.client import McpUpstreamClient
    server = str(pathlib.Path(__file__).with_name("_echo_server.py"))
    c = McpUpstreamClient("echo", command=sys.executable, args=[server],
                          env=dict(os.environ), timeout=30.0)
    try:
        c.connect()
        names = {t.name for t in c.list_tools()}
        assert {"list_things", "shout"} <= names
        assert c.call("shout", {"text": "hi"}) == "HI"
        assert c.call("list_things", {"n": 3}) == "things:3"
    finally:
        c.close()
    assert c._session is None   # cleanup actually tore the session down

def test_mcp_client_connect_failure_surfaces_as_runtime_error():
    # A bad command must raise RuntimeError from connect(), not hang or leak.
    pytest.importorskip("mcp")
    from ikarus.upstream.client import McpUpstreamClient
    c = McpUpstreamClient("nope", command="ikarus_no_such_command_xyz",
                          args=[], env={}, timeout=10.0)
    with pytest.raises(RuntimeError):
        c.connect()
