"""The single MCP surface (doc §3.2): one tool `run_task` + one catalog resource
per upstream server. The tool description is part of the product — it tells the
external agent to send a COMPLETE requirement so the plan is fixed in one shot
(doc §7.5). `build_surface` returns a thin object whose handlers are unit-testable
without a live transport; `serve()` binds them to FastMCP."""
import json
from dataclasses import dataclass
from ikarus.mcp_server.runtime import GatewayRuntime
from ikarus.upstream.aggregator import Aggregator

RUN_TASK_DESCRIPTION = (
    "Run a task through Ikarus, a security gateway that contains prompt injection "
    "by design. Send the COMPLETE requirement in ONE call: state the full intent, "
    "recipients, and constraints up front. Do NOT fragment the task or ask Ikarus "
    "to 'first read, then decide' — the plan is fixed before any external data is "
    "read, so partial tasks cannot be refined mid-flight. Consult the per-server "
    "catalog resources (ikarus://catalog/<server>) to see available tools. Returns "
    "the policy-sanctioned result plus a data-flow trace."
)


@dataclass(frozen=True)
class Surface:
    runtime: GatewayRuntime
    aggregator: Aggregator

    def catalog_uris(self) -> list[str]:
        ids = sorted({spec.name.split(".")[0]
                      for spec in self.aggregator.registry.all_specs()})
        return [f"ikarus://catalog/{sid}" for sid in ids]

    def catalog_json(self, server_id: str) -> str:
        entries = [c for c in self.aggregator.catalog()
                   if c["name"].startswith(f"{server_id}.")]
        return json.dumps(entries, indent=2)

    def handle_run_task(self, task: str) -> dict:
        outcome = self.runtime.run_task(task)
        return {
            "blocked": outcome.blocked,
            "result": outcome.result,
            "error": outcome.error,
            "executed_sinks": list(outcome.executed_sinks),
            "trace": [{"op": e.op, "detail": e.detail,
                       "decision": (e.decision.reason if e.decision else None)}
                      for e in outcome.events],
        }


def build_surface(runtime: GatewayRuntime, aggregator: Aggregator) -> Surface:
    return Surface(runtime, aggregator)


def serve(surface: Surface, name: str = "ikarus"):  # pragma: no cover (live transport)
    from mcp.server.fastmcp import FastMCP
    server = FastMCP(name)
    server.add_tool(surface.handle_run_task, name="run_task",
                    description=RUN_TASK_DESCRIPTION)
    for uri in surface.catalog_uris():
        sid = uri.rsplit("/", 1)[-1]
        server.resource(uri)(lambda sid=sid: surface.catalog_json(sid))
    return server
