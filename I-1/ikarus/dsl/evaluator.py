"""Execute a parsed DSL Program with capability tracking (the generalized
interpreter). Deterministic: words never change its mind. Each tool output is
born UNTRUSTED (external data); query_ai output is UNTRUSTED; the policy is
consulted before every SINK call (doc §6.3/§6.4)."""
from dataclasses import dataclass
from typing import Callable, Optional
from ikarus.dsl import ast_nodes as N
from ikarus.labels import Tainted, Trust, untrusted
from ikarus.policy import Decision, SecurityPolicy, DenyUntrustedArgsPolicy
from ikarus.q_llm import query_ai
from ikarus.tools.registry import ToolRegistry, ToolEffect

@dataclass(frozen=True)
class EvalEvent:
    op: str                 # "tool" | "query_ai" | "sink"
    detail: str
    decision: Optional[Decision] = None
    tainted: Optional[Tainted] = None

@dataclass(frozen=True)
class EvalResult:
    events: tuple[EvalEvent, ...]
    blocked: bool
    executed_sinks: tuple[str, ...]
    return_value: Optional[Tainted]

class Evaluator:
    def __init__(self, registry: ToolRegistry, *,
                 policy: Optional[SecurityPolicy] = None,
                 tool_funcs: Optional[dict[str, Callable]] = None,
                 request_values: Optional[dict[str, Tainted]] = None,
                 q_mock_value: str = ""):
        self.registry = registry
        self.policy = policy or DenyUntrustedArgsPolicy()
        self._funcs = tool_funcs or {}
        self._request = request_values or {}
        self._q_mock = q_mock_value

    def run(self, program: N.Program) -> EvalResult:
        env: dict[str, Tainted] = {}
        events: list[EvalEvent] = []
        executed: list[str] = []
        blocked = False
        ret: Optional[Tainted] = None
        for stmt in program.body:
            if isinstance(stmt, N.Assign):
                val, did_block = self._eval(stmt.expr, env, events, executed)
                blocked = blocked or did_block
                env[stmt.target] = val
            elif isinstance(stmt, N.Return):
                ret, did_block = self._eval(stmt.value, env, events, executed)
                blocked = blocked or did_block
        return EvalResult(tuple(events), blocked, tuple(executed), ret)

    def _eval(self, expr, env, events, executed) -> tuple[Tainted, bool]:
        if isinstance(expr, N.Literal):
            from ikarus.labels import trusted
            return trusted(expr.value, source="user_request"), False
        if isinstance(expr, N.Name):
            if expr.id in env:
                return env[expr.id], False
            if expr.id in self._request:
                return self._request[expr.id], False
            raise ValueError(f"unknown variable '{expr.id}'")
        if isinstance(expr, N.Attribute):
            base, _ = self._eval(expr.target, env, events, executed)
            value = base.value.get(expr.attr) if isinstance(base.value, dict) \
                else getattr(base.value, expr.attr, None)
            return base.derive(value, [base]), False   # object-level inheritance
        if isinstance(expr, N.Subscript):
            base, _ = self._eval(expr.target, env, events, executed)
            seq = base.value
            value = seq[expr.index] if isinstance(seq, (list, tuple)) else None
            return base.derive(value, [base]), False
        if isinstance(expr, N.QueryAi):
            source, _ = self._eval(expr.source, env, events, executed)
            out = query_ai(source, expr.instruction, output_type=expr.output_type,
                           mock=True, mock_value=self._q_mock)
            events.append(EvalEvent("query_ai", expr.instruction, tainted=out))
            return out, False
        if isinstance(expr, N.ToolCall):
            return self._eval_tool(expr, env, events, executed)
        raise ValueError(f"cannot evaluate node {type(expr).__name__}")

    def _eval_tool(self, call, env, events, executed) -> tuple[Tainted, bool]:
        args = {k: self._eval(v, env, events, executed)[0] for k, v in call.args.items()}
        effect = self.registry.effect_of(call.tool)
        if effect is ToolEffect.SINK:
            decision = self.policy.evaluate(call.tool, args, self.registry)
            events.append(EvalEvent("sink", f"policy on {call.tool}", decision=decision))
            if not decision.allowed:
                return untrusted(None, source=call.tool), True
            raw = self._funcs[call.tool](**{k: v.value for k, v in args.items()})
            executed.append(call.tool)
            return untrusted(raw, source=call.tool), False
        # READ tool: execute and label output UNTRUSTED (external data).
        raw = self._funcs[call.tool](**{k: v.value for k, v in args.items()})
        out = untrusted(raw, source=call.tool)
        events.append(EvalEvent("tool", f"read {call.tool}", tainted=out))
        return out, False
