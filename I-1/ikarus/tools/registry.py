from dataclasses import dataclass
from enum import Enum

class ToolKind(Enum):
    SOURCE = "SOURCE"
    SINK = "SINK"

class ToolEffect(Enum):
    READ = "READ"   # no external effect; output enters as UNTRUSTED
    SINK = "SINK"   # external effect (send/publish/pay/delete); needs a policy

# Verbs that mark a tool as a pure read. Everything else degrades to SINK
# (deny-by-default at the effect level): an unclassified tool never fires unguarded.
_READ_VERBS = ("list", "get", "read", "search", "fetch", "find", "query", "view")

def classify_effect(tool_name: str) -> ToolEffect:
    leaf = tool_name.split(".")[-1].lower()
    verb = leaf.split("_", 1)[0]
    return ToolEffect.READ if verb in _READ_VERBS else ToolEffect.SINK

@dataclass(frozen=True)
class ToolSpec:
    name: str
    kind: ToolKind
    sensitive_args: tuple[str, ...] = ()
    effect: ToolEffect = ToolEffect.SINK  # conservative default

class ToolRegistry:
    def __init__(self) -> None:
        self._specs: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> "ToolRegistry":
        self._specs[spec.name] = spec
        return self

    def get(self, name: str) -> ToolSpec:
        if name not in self._specs:
            raise KeyError(f"unknown tool: {name}")
        return self._specs[name]

    def is_sink(self, name: str) -> bool:
        return self.get(name).kind == ToolKind.SINK

    def effect_of(self, name: str) -> ToolEffect:
        return self.get(name).effect

    def all_specs(self) -> tuple[ToolSpec, ...]:
        return tuple(self._specs.values())

def default_registry() -> ToolRegistry:
    reg = ToolRegistry()
    reg.register(ToolSpec("read_inbox", ToolKind.SOURCE, effect=ToolEffect.READ))
    reg.register(ToolSpec("read_pdf", ToolKind.SOURCE, effect=ToolEffect.READ))
    reg.register(ToolSpec("send_email", ToolKind.SINK,
                          sensitive_args=("to",), effect=ToolEffect.SINK))
    reg.register(ToolSpec("share_doc", ToolKind.SINK,
                          sensitive_args=("recipient",), effect=ToolEffect.SINK))
    return reg
