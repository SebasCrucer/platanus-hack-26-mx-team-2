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

class McpUpstreamClient:
    """Real upstream over the MCP SDK (stdio). Connects lazily; credentials are
    passed via env at call time and never logged. A thin sync facade over the
    SDK's async session (run on a private loop) keeps the evaluator synchronous."""

    def __init__(self, server_id: str, *, command: str, args: list[str],
                 env: dict[str, str]):
        self.server_id = server_id
        self._command = command
        self._args = list(args)
        self._env = dict(env)
        self._session = None

    def _ensure(self):
        if self._session is None:
            raise RuntimeError(
                f"upstream '{self.server_id}' is not connected; call connect() first")

    def connect(self) -> "McpUpstreamClient":
        import asyncio
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def _open():
            params = StdioServerParameters(command=self._command,
                                           args=self._args, env=self._env)
            read, write = await stdio_client(params).__aenter__()
            session = ClientSession(read, write)
            await session.__aenter__()
            await session.initialize()
            return session

        self._loop = asyncio.new_event_loop()
        self._session = self._loop.run_until_complete(_open())
        return self

    def list_tools(self) -> list[RemoteTool]:
        self._ensure()
        resp = self._loop.run_until_complete(self._session.list_tools())
        return [RemoteTool(t.name, t.description or "", t.inputSchema or {})
                for t in resp.tools]

    def call(self, tool: str, args: dict):
        self._ensure()
        resp = self._loop.run_until_complete(self._session.call_tool(tool, args))
        # Concatenate text content blocks into one string (raw, untrusted).
        return "".join(getattr(b, "text", "") for b in resp.content)

    def close(self) -> None:
        """Tear down the stdio session + event loop. A no-op if never connected,
        and defensive: a teardown error is swallowed so closing never crashes the
        caller (the process is going away regardless)."""
        if self._session is None:
            return  # never connected → nothing to clean up
        try:  # pragma: no cover - live-only path (needs a real stdio session)
            async def _shut():
                await self._session.__aexit__(None, None, None)
            self._loop.run_until_complete(_shut())
        except Exception:
            pass  # best-effort: a teardown failure must not propagate
        finally:
            try:  # pragma: no cover - live-only path
                self._loop.close()
            except Exception:
                pass
            self._session = None
