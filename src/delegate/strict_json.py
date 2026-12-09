"""Strict, bounded JSON decoding for untrusted PEBC ingress payloads.

This module is a parsing primitive, not a complete PEBC validator. Callers must
still run schema validation, semantic validation and deterministic policy checks.
The default limits are conservative prototype defaults and are not yet normative
PEBC limits; deployments must explicitly review and configure them.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Any


class StrictJSONError(ValueError):
    """A bounded parser failure that never embeds the submitted payload."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class ParserLimits:
    """Resource ceilings applied by the strict JSON decoder.

    max_depth counts nested JSON arrays/objects (a root container has depth 1).
    max_string_chars counts decoded Unicode code points in values and object keys.
    max_number_chars counts characters in the source numeric token, including sign.
    """

    max_payload_bytes: int = 1_048_576
    max_depth: int = 64
    max_string_chars: int = 262_144
    max_object_members: int = 4_096
    max_array_items: int = 4_096
    max_number_chars: int = 128

    def __post_init__(self) -> None:
        for name in (
            "max_payload_bytes",
            "max_string_chars",
            "max_object_members",
            "max_array_items",
            "max_number_chars",
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if (
            isinstance(self.max_depth, bool)
            or not isinstance(self.max_depth, int)
            or self.max_depth < 0
        ):
            raise ValueError("max_depth must be a non-negative integer")


DEFAULT_LIMITS = ParserLimits()


def _check_nesting_depth(text: str, maximum: int) -> None:
    """Count container nesting outside strings before invoking json.loads."""
    depth = 0
    in_string = False
    escaped = False

    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > maximum:
                raise StrictJSONError("MAX_DEPTH_EXCEEDED", "JSON nesting depth exceeds the configured limit")
        elif char in "]}":
            # Mismatched delimiters are left for the JSON grammar parser.
            if depth:
                depth -= 1


def _check_string(value: str, limits: ParserLimits) -> None:
    if len(value) > limits.max_string_chars:
        raise StrictJSONError("MAX_STRING_CHARS_EXCEEDED", "JSON string exceeds the configured character limit")
    if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
        raise StrictJSONError("INVALID_UNICODE_SCALAR", "JSON string contains an unpaired surrogate")


def loads_strict_json(
    payload: bytes,
    *,
    limits: ParserLimits = DEFAULT_LIMITS,
) -> Any:
    """Decode one UTF-8 JSON document with duplicate-key and resource checks.

    The input must be raw bytes so malformed UTF-8 can be rejected rather than
    silently repaired by a caller. The function does not perform PEBC schema,
    semantic, authorization or policy validation.
    """
    if not isinstance(payload, bytes):
        raise TypeError("payload must be bytes")
    if not isinstance(limits, ParserLimits):
        raise TypeError("limits must be a ParserLimits instance")

    if len(payload) > limits.max_payload_bytes:
        raise StrictJSONError("MAX_PAYLOAD_BYTES_EXCEEDED", "JSON payload exceeds the configured byte limit")

    try:
        text = payload.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise StrictJSONError("INVALID_UTF8", "JSON payload is not valid UTF-8") from None

    _check_nesting_depth(text, limits.max_depth)

    def reject_constant(token: str) -> None:
        raise StrictJSONError("NON_FINITE_NUMBER", "Non-standard numeric constants are not permitted")

    def parse_integer(token: str) -> int:
        if len(token) > limits.max_number_chars:
            raise StrictJSONError("MAX_NUMBER_CHARS_EXCEEDED", "JSON numeric token exceeds the configured limit")
        try:
            return int(token)
        except ValueError:
            raise StrictJSONError("INVALID_NUMBER", "JSON integer is outside the supported parser range") from None

    def parse_float(token: str) -> float:
        if len(token) > limits.max_number_chars:
            raise StrictJSONError("MAX_NUMBER_CHARS_EXCEEDED", "JSON numeric token exceeds the configured limit")
        try:
            value = float(token)
        except ValueError:
            raise StrictJSONError("INVALID_NUMBER", "JSON number is invalid") from None
        if not math.isfinite(value):
            raise StrictJSONError("NON_FINITE_NUMBER", "JSON number is outside the finite numeric range")
        return value

    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        if len(pairs) > limits.max_object_members:
            raise StrictJSONError("MAX_OBJECT_MEMBERS_EXCEEDED", "JSON object exceeds the configured member limit")
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise StrictJSONError("DUPLICATE_OBJECT_KEY", "JSON object contains a duplicate member name")
            result[key] = value
        return result

    try:
        value = json.loads(
            text,
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
            parse_int=parse_integer,
            parse_float=parse_float,
        )
    except StrictJSONError:
        raise
    except (json.JSONDecodeError, RecursionError, ValueError):
        raise StrictJSONError("INVALID_JSON", "JSON payload is malformed or exceeds parser capabilities") from None

    # These checks run after parsing; the byte and nesting ceilings above bound
    # the amount of data and recursion the standard-library parser can consume.
    pending = [value]
    while pending:
        current = pending.pop()
        if isinstance(current, str):
            _check_string(current, limits)
        elif isinstance(current, dict):
            for key, item in current.items():
                _check_string(key, limits)
                pending.append(item)
        elif isinstance(current, list):
            if len(current) > limits.max_array_items:
                raise StrictJSONError("MAX_ARRAY_ITEMS_EXCEEDED", "JSON array exceeds the configured item limit")
            pending.extend(current)

    return value
