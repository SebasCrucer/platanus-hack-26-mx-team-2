"""Parse the DSL via stdlib `ast` (parse-only). We accept Python's parser but
walk a RESTRICTED node set, rejecting anything outside the MVP (doc §6.7). No
eval, no runtime, no builtins — text that parses to a forbidden node is rejected
and the planner is asked to retry (doc §7.3)."""
import ast
from ikarus.dsl import ast_nodes as N

class DslSyntaxError(ValueError):
    """The program is outside the DSL subset (forbidden construct or shape)."""

def _expr(node: ast.AST) -> N.Expr:
    if isinstance(node, ast.Constant):
        return N.Literal(node.value)
    if isinstance(node, ast.Name):
        return N.Name(node.id)
    if isinstance(node, ast.Attribute):
        # Reject dunder/private attributes: `a.__class__.__globals__` etc. are a
        # restricted-AST escape out of the DSL into the host runtime (audit H1).
        if node.attr.startswith("_"):
            raise DslSyntaxError(
                f"access to private/dunder attribute '{node.attr}' is not allowed")
        return N.Attribute(_expr(node.value), node.attr)
    if isinstance(node, ast.Subscript):
        idx = node.slice
        if not (isinstance(idx, ast.Constant) and isinstance(idx.value, int)):
            raise DslSyntaxError("only integer index subscripts are supported")
        return N.Subscript(_expr(node.value), idx.value)
    if isinstance(node, ast.Call):
        return _call(node)
    raise DslSyntaxError(f"unsupported expression: {type(node).__name__}")

def _ensure_no_nested_call(expr: N.Expr) -> None:
    """An argument must be a simple value (literal/name/attribute/subscript),
    never a nested tool/query_ai call.

    Every effect gets its own statement so the policy gates each one; a sink
    buried in an argument would fire as a side effect even when the outer call is
    blocked (audit C2). The planner must assign the inner result to a variable
    first, making each effect auditable and individually gated.
    """
    if isinstance(expr, (N.ToolCall, N.QueryAi)):
        raise DslSyntaxError(
            "tool/query_ai calls are not allowed as arguments; "
            "assign the result to a variable first")
    if isinstance(expr, N.Attribute):
        _ensure_no_nested_call(expr.target)
    elif isinstance(expr, N.Subscript):
        _ensure_no_nested_call(expr.target)

def _call(node: ast.Call) -> N.Expr:
    # query_ai(source, "instruction", output_type=T)
    if isinstance(node.func, ast.Name) and node.func.id == "query_ai":
        if len(node.args) != 2:
            raise DslSyntaxError("query_ai(source, instruction, output_type=T)")
        source = _expr(node.args[0])
        _ensure_no_nested_call(source)
        instr = node.args[1]
        if not (isinstance(instr, ast.Constant) and isinstance(instr.value, str)):
            raise DslSyntaxError("query_ai instruction must be a string literal")
        out = "str"
        for kw in node.keywords:
            if kw.arg == "output_type" and isinstance(kw.value, ast.Name):
                out = kw.value.id
        return N.QueryAi(source, instr.value, out)
    # mcp_id.tool_name(arg=value, ...)
    if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
        if node.args:
            raise DslSyntaxError("tool calls must use keyword args only")
        tool = f"{node.func.value.id}.{node.func.attr}"
        args = {}
        for kw in node.keywords:
            if kw.arg is None:
                raise DslSyntaxError("**kwargs not supported")
            value = _expr(kw.value)
            _ensure_no_nested_call(value)
            args[kw.arg] = value
        return N.ToolCall(tool, args)
    raise DslSyntaxError("only `mcp.tool(...)` and `query_ai(...)` calls are allowed")

def parse(src: str) -> N.Program:
    try:
        tree = ast.parse(src, mode="exec")
    except SyntaxError as exc:
        raise DslSyntaxError(f"not valid syntax: {exc}") from exc
    body = []
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            if len(stmt.targets) != 1 or not isinstance(stmt.targets[0], ast.Name):
                raise DslSyntaxError("only single-name assignments are supported")
            body.append(N.Assign(stmt.targets[0].id, _expr(stmt.value)))
        elif isinstance(stmt, ast.Return):
            body.append(N.Return(_expr(stmt.value)))
        else:
            raise DslSyntaxError(f"unsupported statement: {type(stmt).__name__}")
    return N.Program(tuple(body))
