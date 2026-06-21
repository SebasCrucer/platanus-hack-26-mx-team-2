import re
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
_READ_VERBS = frozenset((
    "list", "get", "read", "search", "fetch", "find", "query", "view",
    "show", "describe", "count",
))

# Tokens that signal an external effect. If ANY token of a tool name is a write
# verb, the tool is a SINK regardless of how it is prefixed — so a misleading
# name like `get_and_delete` or `list_then_send` can never downgrade to READ and
# fire unguarded (audit C1). The classifier is best-effort labeling; the runtime
# policy is the real gate, but this keeps the effect default safe.
_WRITE_VERBS = frozenset((
    "send", "delete", "remove", "wipe", "destroy", "drop", "erase", "purge",
    "pay", "charge", "transfer", "refund", "purchase", "order", "buy",
    "email", "mail", "post", "publish", "share", "forward", "reply", "upload",
    "write", "update", "create", "insert", "add", "put", "patch", "set",
    "modify", "edit", "move", "rename", "copy", "execute", "exec", "run",
    "kill", "revoke", "grant", "approve", "cancel", "deploy", "reset", "invoke",
))

def _name_tokens(tool_name: str) -> list[str]:
    """Split a (possibly namespaced/camelCase) tool name into lowercase tokens."""
    leaf = tool_name.split(".")[-1]
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", leaf)  # camelCase -> snake
    return [t for t in re.split(r"[^A-Za-z0-9]+", spaced.lower()) if t]

def classify_effect(tool_name: str) -> ToolEffect:
    tokens = _name_tokens(tool_name)
    if not tokens:
        return ToolEffect.SINK
    if any(t in _WRITE_VERBS for t in tokens):
        return ToolEffect.SINK
    return ToolEffect.READ if tokens[0] in _READ_VERBS else ToolEffect.SINK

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
