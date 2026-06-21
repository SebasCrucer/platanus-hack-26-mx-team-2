from ikarus.tools.registry import ToolKind, default_registry
from ikarus.tools.sources import InboxSource, PdfSource
from ikarus.tools.sinks import send_email, share_doc
from ikarus.labels import Trust

def test_registry_classifies_sinks_and_sources():
    reg = default_registry()
    assert reg.is_sink("send_email") is True
    assert reg.is_sink("read_inbox") is False
    assert reg.get("send_email").sensitive_args == ("to",)
    assert reg.get("read_inbox").kind == ToolKind.SOURCE

def test_sources_are_untrusted():
    t = InboxSource().read("hello")
    assert t.value == "hello"
    assert t.provenance.trust == Trust.UNTRUSTED
    assert PdfSource().read("x").provenance.source == "pdf"

def test_sinks_are_mocked_and_return_log():
    out = send_email("bob@corp.com", "body")
    assert "bob@corp.com" in out
    assert "share" in share_doc("team@corp.com", "doc").lower()

from ikarus.tools.registry import (
    ToolRegistry, ToolSpec, ToolKind, ToolEffect, classify_effect)

def test_classify_effect_defaults_unknown_verb_to_sink():
    # Conservative default (doc §12 open question): anything not evidently a read
    # is treated as a SINK, so an unclassified tool can never fire unguarded.
    assert classify_effect("delete_record") is ToolEffect.SINK
    assert classify_effect("send_email") is ToolEffect.SINK
    assert classify_effect("charge_card") is ToolEffect.SINK

def test_classify_effect_recognizes_read_verbs():
    assert classify_effect("list_recent") is ToolEffect.READ
    assert classify_effect("get_message") is ToolEffect.READ
    assert classify_effect("read_inbox") is ToolEffect.READ
    assert classify_effect("search_docs") is ToolEffect.READ

def test_register_dynamic_tool_and_query_by_effect():
    reg = ToolRegistry()
    reg.register(ToolSpec("gmail.list_recent", ToolKind.SOURCE, effect=ToolEffect.READ))
    reg.register(ToolSpec("gmail.send", ToolKind.SINK, effect=ToolEffect.SINK,
                          sensitive_args=("to",)))
    assert reg.effect_of("gmail.send") is ToolEffect.SINK
    assert reg.effect_of("gmail.list_recent") is ToolEffect.READ
    assert {s.name for s in reg.all_specs()} == {"gmail.list_recent", "gmail.send"}

def test_classify_effect_compound_destructive_names_are_sink():
    # Audit C1: a read-prefixed name must NOT downgrade to READ when any token is
    # a destructive verb — otherwise it would run UNGUARDED with untrusted args.
    for name in ("get_and_delete", "list_then_send", "read_and_wipe",
                 "search_and_destroy", "fetch_or_pay", "query_delete",
                 "find_and_email", "getAndDelete", "gmail.get_and_delete"):
        assert classify_effect(name) is ToolEffect.SINK, name

def test_classify_effect_pure_reads_still_read():
    for name in ("list_recent", "get_message", "read_inbox", "search_docs",
                 "fetch_profile", "view_thread", "gmail.list_recent"):
        assert classify_effect(name) is ToolEffect.READ, name
