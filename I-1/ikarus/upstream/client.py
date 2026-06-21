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
    """Real upstream over the MCP SDK (stdio).

    The MCP SDK is async and its stdio transport + ClientSession are anyio
    context managers whose cancel scopes are bound to ONE task. To expose a
    synchronous facade to the (synchronous) evaluator we run a dedicated event
    loop in a background thread: the transport and session are opened inside a
    single long-lived coroutine (so their cancel scopes never cross tasks) and
    kept alive until close(). Each list_tools()/call() is scheduled onto that loop
    and waits with a timeout, so a hung upstream cannot block the gateway forever.
    Credentials are passed via env and never logged.
    """

    def __init__(self, server_id: str, *, command: str, args: list[str],
                 env: dict[str, str], timeout: float = 30.0):
        self.server_id = server_id
        self._command = command
        self._args = list(args)
        self._env = dict(env)
        self._timeout = timeout
        self._loop = None
        self._thread = None
        self._session = None
        self._ready = None          # threading.Event: set on connect success/failure
        self._shutdown = None       # asyncio.Event (loop thread): signals teardown
        self._connect_error = None

    def _ensure(self):
        if self._session is None:
            raise RuntimeError(
                f"upstream '{self.server_id}' is not connected; call connect() first")

    def connect(self) -> "McpUpstreamClient":
        import threading
        if self._session is not None:
            return self  # idempotent
        self._connect_error = None
        self._ready = threading.Event()
        self._thread = threading.Thread(
            target=self._run, name=f"mcp-{self.server_id}", daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout=self._timeout):
            raise RuntimeError(
                f"upstream '{self.server_id}' connect timed out after {self._timeout}s")
        if self._connect_error is not None:
            err = self._connect_error
            raise RuntimeError(
                f"upstream '{self.server_id}' failed to connect: {err}") from err
        return self

    def _run(self) -> None:
        import asyncio
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._serve())
        finally:
            self._loop.close()
            self._loop = None

    async def _serve(self) -> None:
        """Own the transport + session for the lifetime of the connection.

        Everything stays in this single coroutine/task so anyio cancel scopes are
        entered and exited in the same task (the bug the old per-call design hit).
        """
        import asyncio
        from contextlib import AsyncExitStack
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        self._shutdown = asyncio.Event()
        try:
            async with AsyncExitStack() as stack:
                params = StdioServerParameters(command=self._command,
                                               args=self._args, env=self._env)
                read, write = await stack.enter_async_context(stdio_client(params))
                session = await stack.enter_async_context(ClientSession(read, write))
                await session.initialize()
                self._session = session
                self._ready.set()             # connect() may now proceed
                await self._shutdown.wait()    # keep transport + session alive
        except Exception as exc:               # surface to connect()
            self._connect_error = exc
        finally:
            self._session = None               # AsyncExitStack already tore it down
            self._ready.set()

    def _submit(self, coro):
        import asyncio
        import concurrent.futures
        fut = asyncio.run_coroutine_threadsafe(coro, self._loop)
        try:
            return fut.result(timeout=self._timeout)
        except concurrent.futures.TimeoutError as exc:
            fut.cancel()
            raise TimeoutError(
                f"upstream '{self.server_id}' call timed out after {self._timeout}s"
            ) from exc

    def list_tools(self) -> list[RemoteTool]:
        self._ensure()
        resp = self._submit(self._session.list_tools())
        return [RemoteTool(t.name, t.description or "", t.inputSchema or {})
                for t in resp.tools]

    def call(self, tool: str, args: dict):
        self._ensure()
        resp = self._submit(self._session.call_tool(tool, args))
        # Concatenate text content blocks into one string (raw, untrusted).
        return "".join(getattr(b, "text", "") for b in resp.content)

    def close(self) -> None:
        """Tear down the session, transport, loop, and thread.

        A no-op if never connected, idempotent, and defensive: signalling the
        loop to unwind its AsyncExitStack closes the stdio subprocess and pipes
        (the old design leaked them). Teardown errors never propagate.
        """
        loop, shutdown = self._loop, self._shutdown
        if loop is not None and shutdown is not None:
            try:
                loop.call_soon_threadsafe(shutdown.set)
            except RuntimeError:
                pass  # loop already stopped/closed
        if self._thread is not None:
            self._thread.join(timeout=self._timeout)
            self._thread = None
        self._session = None
        self._shutdown = None
