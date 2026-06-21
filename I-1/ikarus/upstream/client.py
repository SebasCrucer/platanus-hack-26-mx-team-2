"""Upstream MCP client seam. `UpstreamClient` is the abstraction the aggregator
depends on; `FakeUpstreamClient` makes tests hermetic; `McpUpstreamClient` is the
real SDK transport. Outputs are raw — the aggregator labels them UNTRUSTED."""
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

@dataclass(frozen=True)
class RemoteTool:
    name: str
    description: str
    input_schema: dict

@runtime_checkable
class UpstreamClient(Protocol):
    server_id: str
    def list_tools(self) -> list[RemoteTool]: ...
    def call(self, tool: str, args: dict) -> Any: ...

class FakeUpstreamClient:
    def __init__(self, server_id: str, *, tools: list[RemoteTool],
                 results: dict[str, Any]):
        self.server_id = server_id
        self._tools = list(tools)
        self._results = dict(results)

    def list_tools(self) -> list[RemoteTool]:
        return list(self._tools)

    def call(self, tool: str, args: dict) -> Any:
        if tool not in self._results:
            raise KeyError(f"fake upstream '{self.server_id}' has no result for '{tool}'")
        return self._results[tool]
