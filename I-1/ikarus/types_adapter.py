"""JSON Schema -> internal TypeDescriptor (the doc's zod adapter, in Python).

Subset of the MVP (doc §7.4): primitives, object with named properties, array,
enum, optional/nullable. Anything else degrades to OPAQUE and is treated as an
opaque, untrusted blob — we never chase JSON Schema completeness (doc §7.9).
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

class Kind(Enum):
    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    OBJECT = "object"
    ARRAY = "array"
    ENUM = "enum"
    OPAQUE = "opaque"

@dataclass(frozen=True)
class TypeDescriptor:
    kind: Kind
    fields: dict[str, "TypeDescriptor"] = field(default_factory=dict)
    item: Optional["TypeDescriptor"] = None
    choices: tuple[str, ...] = ()
    optional: bool = False

_PRIMITIVES = {"string": Kind.STRING, "number": Kind.NUMBER,
               "integer": Kind.NUMBER, "boolean": Kind.BOOLEAN}

def _has_unsupported(schema: dict) -> bool:
    return any(k in schema for k in ("oneOf", "anyOf", "allOf", "$ref"))

def describe(schema: dict) -> TypeDescriptor:
    if not isinstance(schema, dict) or _has_unsupported(schema):
        return TypeDescriptor(Kind.OPAQUE)
    if "enum" in schema and isinstance(schema["enum"], list):
        return TypeDescriptor(Kind.ENUM,
                              choices=tuple(str(c) for c in schema["enum"]))
    t = schema.get("type")
    if t in _PRIMITIVES:
        return TypeDescriptor(_PRIMITIVES[t])
    if t == "object":
        props = schema.get("properties")
        if not isinstance(props, dict):
            return TypeDescriptor(Kind.OPAQUE)  # additionalProperties dynamics
        return TypeDescriptor(Kind.OBJECT,
                              fields={k: describe(v) for k, v in props.items()})
    if t == "array":
        items = schema.get("items")
        if not isinstance(items, dict):
            return TypeDescriptor(Kind.OPAQUE)
        return TypeDescriptor(Kind.ARRAY, item=describe(items))
    return TypeDescriptor(Kind.OPAQUE)
