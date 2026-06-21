"""DSL AST nodes (doc §6.7). Tiny on purpose: every node must propagate
capabilities provably (Task 0.4), so the language stays auditable."""
from dataclasses import dataclass, field
from typing import Any, Union

@dataclass(frozen=True)
class Literal:
    value: Any

@dataclass(frozen=True)
class Name:
    id: str

@dataclass(frozen=True)
class Attribute:
    target: "Expr"
    attr: str

@dataclass(frozen=True)
class Subscript:
    target: "Expr"
    index: int

@dataclass(frozen=True)
class ToolCall:
    tool: str                       # "mcp_id.tool_name"
    args: dict[str, "Expr"] = field(default_factory=dict)

@dataclass(frozen=True)
class QueryAi:
    source: "Expr"
    instruction: str
    output_type: str                # "str" | "bool" | ... (string tag, MVP)

Expr = Union[Literal, Name, Attribute, Subscript, ToolCall, QueryAi]

@dataclass(frozen=True)
class Assign:
    target: str
    expr: Expr

@dataclass(frozen=True)
class Return:
    value: Expr

@dataclass(frozen=True)
class Program:
    body: tuple[Union[Assign, Return], ...]
