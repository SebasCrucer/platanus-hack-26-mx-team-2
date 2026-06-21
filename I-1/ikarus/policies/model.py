"""Declarative policy rule (doc §7.10). A rule is per-tool: which args are
sensitive and what provenance they must have. MVP vocabulary only — no
expression language yet."""
from dataclasses import dataclass
from enum import Enum

class Requirement(Enum):
    TRUSTED = "trusted"   # sensitive args must NOT derive from untrusted data
    ANY = "any"           # no provenance restriction

@dataclass(frozen=True)
class PolicyRule:
    tool: str
    sensitive_args: tuple[str, ...]
    requirement: Requirement

    def to_dict(self) -> dict:
        return {"tool": self.tool, "sensitive_args": list(self.sensitive_args),
                "requirement": self.requirement.value}

    @classmethod
    def from_dict(cls, d: dict) -> "PolicyRule":
        return cls(tool=d["tool"],
                   sensitive_args=tuple(d.get("sensitive_args", [])),
                   requirement=Requirement(d.get("requirement", "trusted")))
