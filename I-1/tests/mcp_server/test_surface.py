from ikarus.mcp_server.surface import build_surface, RUN_TASK_DESCRIPTION
from ikarus.mcp_server.runtime import GatewayRuntime
from ikarus.upstream.aggregator import Aggregator
from ikarus.upstream.client import FakeUpstreamClient, RemoteTool


def _runtime():
    gmail = FakeUpstreamClient("gmail", tools=[
        RemoteTool("list_recent", "List", {"type": "object", "properties": {}})],
        results={"list_recent": "inbox"})
    agg = Aggregator([gmail]).connect()
    return GatewayRuntime(agg, planner=lambda t, c: "return 1\n"), agg


def test_description_demands_complete_requirement():
    # doc §7.5: the description must instruct the agent to send a COMPLETE task.
    assert "COMPLETE" in RUN_TASK_DESCRIPTION.upper()


def test_catalog_resource_uri_per_server():
    rt, agg = _runtime()
    surface = build_surface(rt, agg)
    uris = surface.catalog_uris()
    assert "ikarus://catalog/gmail" in uris


def test_run_task_handler_returns_outcome_dict():
    rt, agg = _runtime()
    surface = build_surface(rt, agg)
    out = surface.handle_run_task("do the thing")
    assert "blocked" in out and "result" in out and "trace" in out
