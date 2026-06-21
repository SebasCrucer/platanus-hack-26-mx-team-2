"""Gateway runtime: NL task -> DSL (Planner) -> evaluator -> result + trace.

The Planner is a callable (task, catalog) -> dsl_src so it can be the real
P-LLM or a stub in tests. The Planner sees ONLY the task and the catalog — never
upstream data — which is the structural guarantee (doc §3.3/§5.1)."""
from dataclasses import dataclass
from typing import Callable, Optional
from ikarus.dsl.parser import parse, DslSyntaxError
from ikarus.dsl.evaluator import Evaluator, EvalEvent
from ikarus.upstream.aggregator import Aggregator

Planner = Callable[[str, list[dict]], str]


@dataclass(frozen=True)
class TaskOutcome:
    events: tuple[EvalEvent, ...]
    blocked: bool
    executed_sinks: tuple[str, ...]
    result: object
    error: Optional[str] = None


class GatewayRuntime:
    def __init__(self, aggregator: Aggregator, *, planner: Planner,
                 request_values: Optional[dict] = None, q_mock_value: str = "",
                 policy=None):
        self._agg = aggregator
        self._planner = planner
        self._request = request_values or {}
        self._q_mock = q_mock_value
        self._policy = policy

    def run_task(self, task: str) -> TaskOutcome:
        src = self._planner(task, self._agg.catalog())
        try:
            program = parse(src)
        except DslSyntaxError as exc:
            # Program errors are TRUSTED (our code), so reporting them opens no
            # injection channel (doc §7.3). A real loop would re-prompt the Planner.
            return TaskOutcome((), True, (), None, error=f"invalid DSL: {exc}")
        ev = Evaluator(self._agg.registry, policy=self._policy,
                       tool_funcs=self._agg.tool_funcs,
                       request_values=self._request, q_mock_value=self._q_mock)
        try:
            res = ev.run(program)
        except (KeyError, ValueError) as exc:
            # The planner may emit a tool/variable absent from the registry or
            # tool_funcs. Such a program raises at EXECUTION time; we contain it
            # (no sink fired) and report rather than crash the surface.
            return TaskOutcome((), True, (), None,
                               error=f"execution error: {exc}")
        return TaskOutcome(res.events, res.blocked, res.executed_sinks,
                           res.return_value.value if res.return_value else None)
