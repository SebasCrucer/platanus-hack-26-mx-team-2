from ikarus.types_adapter import describe, TypeDescriptor, Kind

def test_primitives():
    assert describe({"type": "string"}) == TypeDescriptor(Kind.STRING)
    assert describe({"type": "number"}) == TypeDescriptor(Kind.NUMBER)
    assert describe({"type": "boolean"}) == TypeDescriptor(Kind.BOOLEAN)

def test_object_with_named_properties():
    d = describe({"type": "object", "properties": {
        "to": {"type": "string"}, "n": {"type": "number"}}})
    assert d.kind is Kind.OBJECT
    assert d.fields["to"] == TypeDescriptor(Kind.STRING)
    assert d.fields["n"] == TypeDescriptor(Kind.NUMBER)

def test_array_and_enum():
    arr = describe({"type": "array", "items": {"type": "string"}})
    assert arr.kind is Kind.ARRAY and arr.item == TypeDescriptor(Kind.STRING)
    en = describe({"enum": ["a", "b"]})
    assert en.kind is Kind.ENUM and en.choices == ("a", "b")

def test_unsupported_degrades_to_opaque():
    # oneOf / $ref / additionalProperties dynamics → opaque (doc §7.4).
    assert describe({"oneOf": [{"type": "string"}, {"type": "number"}]}).kind is Kind.OPAQUE
    assert describe({"$ref": "#/defs/Thing"}).kind is Kind.OPAQUE
    assert describe({}).kind is Kind.OPAQUE
