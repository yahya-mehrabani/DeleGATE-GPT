import pytest

from delegate.strict_json import (
    DEFAULT_LIMITS,
    ParserLimits,
    StrictJSONError,
    loads_strict_json,
)


def rejects(payload: bytes, code: str, *, limits: ParserLimits = DEFAULT_LIMITS) -> None:
    with pytest.raises(StrictJSONError) as caught:
        loads_strict_json(payload, limits=limits)
    assert caught.value.code == code
    assert payload.decode("utf-8", errors="replace") not in str(caught.value)


def test_valid_utf8_json_decodes():
    assert loads_strict_json(b'{"message":"\xe2\x98\x83","items":[1,true,null]}') == {
        "message": "☃",
        "items": [1, True, None],
    }


def test_duplicate_key_at_root_is_rejected():
    rejects(b'{"role":"reader","role":"admin"}', "DUPLICATE_OBJECT_KEY")


def test_duplicate_key_in_nested_object_is_rejected():
    rejects(b'{"outer":{"x":1,"x":2}}', "DUPLICATE_OBJECT_KEY")


def test_duplicate_key_after_escape_decoding_is_rejected():
    rejects(b'{"a":1,"\\u0061":2}', "DUPLICATE_OBJECT_KEY")


@pytest.mark.parametrize(
    "payload",
    [
        b'{"x":"\xc3"}',
        b'{"x":"\xc3("}',
        b'{"x":"\xc0\xaf"}',
        b'{"x":"\xed\xa0\x80"}',
        b'{"x":"\xe2\x82"}',
    ],
)
def test_malformed_utf8_is_rejected(payload):
    rejects(payload, "INVALID_UTF8")


@pytest.mark.parametrize("token", [b"NaN", b"Infinity", b"-Infinity"])
def test_non_standard_numeric_constants_are_rejected(token):
    rejects(b'{"n":' + token + b"}", "NON_FINITE_NUMBER")


def test_numeric_overflow_to_infinity_is_rejected():
    rejects(b'{"n":1e999}', "NON_FINITE_NUMBER")


def test_unpaired_surrogate_escape_is_rejected():
    rejects(b'{"value":"\\ud800"}', "INVALID_UNICODE_SCALAR")


def test_valid_surrogate_pair_escape_is_accepted():
    assert loads_strict_json(b'{"value":"\\ud83d\\ude00"}') == {"value": "😀"}


def test_payload_at_byte_limit_is_accepted():
    payload = b'{"a":1}'
    assert loads_strict_json(payload, limits=ParserLimits(max_payload_bytes=len(payload))) == {"a": 1}


def test_payload_one_byte_over_limit_is_rejected():
    rejects(
        b'{"a":1}',
        "MAX_PAYLOAD_BYTES_EXCEEDED",
        limits=ParserLimits(max_payload_bytes=6),
    )


def test_container_depth_at_limit_is_accepted():
    assert loads_strict_json(b"[[0]]", limits=ParserLimits(max_depth=2)) == [[0]]


def test_container_depth_over_limit_is_rejected_before_parse():
    rejects(b"[[[0]]]", "MAX_DEPTH_EXCEEDED", limits=ParserLimits(max_depth=2))


def test_delimiters_inside_strings_do_not_count_as_depth():
    assert loads_strict_json(b'{"text":"[[[[{{{{"}', limits=ParserLimits(max_depth=1)) == {
        "text": "[[[[{{{{"
    }


def test_escaped_quotes_and_backslashes_do_not_break_string_scan():
    payload = br'{"text":"quote: \" and slash: \\"}'
    assert loads_strict_json(payload, limits=ParserLimits(max_depth=1)) == {
        "text": 'quote: " and slash: \\'
    }


def test_object_member_limit_is_enforced():
    rejects(b'{"a":1,"b":2}', "MAX_OBJECT_MEMBERS_EXCEEDED", limits=ParserLimits(max_object_members=1))


def test_array_item_limit_is_enforced():
    rejects(b"[1,2]", "MAX_ARRAY_ITEMS_EXCEEDED", limits=ParserLimits(max_array_items=1))


def test_string_limit_applies_to_values_and_keys():
    rejects(b'{"k":"abcd"}', "MAX_STRING_CHARS_EXCEEDED", limits=ParserLimits(max_string_chars=3))
    rejects(b'{"long":1}', "MAX_STRING_CHARS_EXCEEDED", limits=ParserLimits(max_string_chars=3))


def test_numeric_token_limit_is_enforced():
    rejects(b'{"n":1234}', "MAX_NUMBER_CHARS_EXCEEDED", limits=ParserLimits(max_number_chars=3))


def test_malformed_json_is_rejected_with_bounded_error():
    rejects(b'{"secret":"never-reflect-this",}', "INVALID_JSON")


def test_payload_must_be_bytes():
    with pytest.raises(TypeError, match="payload must be bytes"):
        loads_strict_json('{"a":1}')  # type: ignore[arg-type]


def test_parser_limits_reject_negative_values():
    with pytest.raises(ValueError):
        ParserLimits(max_depth=-1)
