import pytest
from ikarus.dsl.parser import parse, DslSyntaxError
from ikarus.dsl import ast_nodes as N

def test_parses_tool_call_query_ai_and_return():
    src = (
        "emails = gmail.list_recent(n=10)\n"
        'summary = query_ai(emails, "summarize in 5 bullets", output_type=str)\n'
        "return summary\n"
    )
    prog = parse(src)
    assert [type(s).__name__ for s in prog.body] == ["Assign", "Assign", "Return"]
    call = prog.body[0].expr
    assert isinstance(call, N.ToolCall)
    assert call.tool == "gmail.list_recent"
    assert call.args["n"] == N.Literal(10)
    q = prog.body[1].expr
    assert isinstance(q, N.QueryAi)
    assert q.source == N.Name("emails")
    assert q.instruction == "summarize in 5 bullets"
    assert q.output_type == "str"
    assert prog.body[2].value == N.Name("summary")

def test_parses_attribute_and_subscript():
    prog = parse("x = email.sender\ny = items[0]\nreturn x\n")
    assert prog.body[0].expr == N.Attribute(N.Name("email"), "sender")
    assert prog.body[1].expr == N.Subscript(N.Name("items"), 0)

def test_rejects_control_flow():
    with pytest.raises(DslSyntaxError):
        parse("if x:\n    y = 1\nreturn y\n")
    with pytest.raises(DslSyntaxError):
        parse("for i in items:\n    pass\n")

def test_rejects_arbitrary_function_calls():
    # only mcp.tool(...) and query_ai(...) are callable forms
    with pytest.raises(DslSyntaxError):
        parse("x = open('secret')\nreturn x\n")
