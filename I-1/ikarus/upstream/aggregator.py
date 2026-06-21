"""Aggregate N upstream MCP servers into one dynamic ToolRegistry + tool_funcs
the evaluator can run. Each tool is namespaced `<server_id>.<tool>`; effect is
classified (doc §12 conservative default); string args of a sink are marked
sensitive. Outputs stay raw here — the evaluator labels them UNTRUSTED."""
from typing import Callable
from ikarus.types_adapter import describe, Kind
from ikarus.tools.registry import (
    ToolRegistry, ToolSpec, ToolKind, ToolEffect, classify_effect)
from ikarus.upstream.client import UpstreamClient

class Aggregator:
    def __init__(self, clients: list[UpstreamClient]):
        self._clients = list(clients)
        self.registry = ToolRegistry()
        self.tool_funcs: dict[str, Callable] = {}
        self._descriptors: dict[str, dict] = {}

    def connect(self) -> "Aggregator":
        for client in self._clients:
            for tool in client.list_tools():
                fq = f"{client.server_id}.{tool.name}"
                effect = classify_effect(fq)
                kind = ToolKind.SOURCE if effect is ToolEffect.READ else ToolKind.SINK
                desc = describe(tool.input_schema)
                sensitive = tuple(
                    name for name, td in desc.fields.items()
                    if td.kind is Kind.STRING) if effect is ToolEffect.SINK else ()
                self.registry.register(ToolSpec(fq, kind, sensitive_args=sensitive,
                                                effect=effect))
                self._descriptors[fq] = {n: td.kind.value for n, td in desc.fields.items()}
                self.tool_funcs[fq] = self._make_caller(client, tool.name)
        return self

    def _make_caller(self, client: UpstreamClient, tool: str) -> Callable:
        def _call(**kwargs):
            return client.call(tool, kwargs)
        return _call

    def catalog(self) -> list[dict]:
        return [
            {"name": spec.name, "effect": spec.effect.value,
             "sensitive_args": list(spec.sensitive_args),
             "args": self._descriptors.get(spec.name, {})}
            for spec in self.registry.all_specs()
        ]
