
"""Deterministic conversion of persistent consequences into state effects.

The resolver uses explicit rules keyed by consequence_type.
It never infers state changes from free-form description text.

ADD rules scale their configured delta by consequence strength.
SET rules use their configured absolute value unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType
from typing import Mapping

from vita_nps11.domain.consequence_effects import (
    CharacterStateEffect,
    EffectOperation,
)
from vita_nps11.domain.consequences import ConsequenceRecord


class UnmappedConsequenceTypeError(KeyError):
    """Raised when no explicit effect rule exists for a consequence type."""


@dataclass(frozen=True, slots=True)
class ConsequenceEffectRule:
    """Explicit policy for converting one consequence type into an effect.

    For ADD, value is a signed delta in [-1.0, 1.0].
    The resulting delta is multiplied by consequence strength.

    For SET, value is an absolute normalized state value in [0.0, 1.0].
    SET values are not scaled by consequence strength.
    """

    consequence_type: str
    state_key: str
    operation: EffectOperation
    value: float

    def __post_init__(self) -> None:
        for field_name in ("consequence_type", "state_key"):
            field_value = getattr(self, field_name)
            if (
                not isinstance(field_value, str)
                or not field_value.strip()
            ):
                raise ValueError(
                    f"{field_name} must be a non-empty string"
                )

        if not isinstance(self.operation, EffectOperation):
            raise TypeError(
                "operation must be an EffectOperation"
            )

        if isinstance(self.value, bool) or not isinstance(
            self.value,
            (int, float),
        ):
            raise TypeError("value must be numeric")

        if not isfinite(self.value):
            raise ValueError("value must be finite")

        if self.operation is EffectOperation.ADD:
            if not -1.0 <= self.value <= 1.0:
                raise ValueError(
                    "ADD rule value must be within [-1, 1]"
                )
        elif self.operation is EffectOperation.SET:
            if not 0.0 <= self.value <= 1.0:
                raise ValueError(
                    "SET rule value must be within [0, 1]"
                )


class ConsequenceEffectResolver:
    """Convert stored consequences into deterministic state effects.

    Each consequence type maps to exactly one explicit rule.
    The generated effect identifier is deterministic, so resolving
    the same consequence with the same rule produces the same ID.
    """

    def __init__(
        self,
        rules: Mapping[str, ConsequenceEffectRule],
    ) -> None:
        if not isinstance(rules, Mapping):
            raise TypeError("rules must be a mapping")

        validated_rules: dict[str, ConsequenceEffectRule] = {}

        for consequence_type, rule in rules.items():
            if (
                not isinstance(consequence_type, str)
                or not consequence_type.strip()
            ):
                raise ValueError(
                    "rule mapping keys must be non-empty strings"
                )

            if not isinstance(rule, ConsequenceEffectRule):
                raise TypeError(
                    "every rule must be a ConsequenceEffectRule"
                )

            if rule.consequence_type != consequence_type:
                raise ValueError(
                    "mapping key must match rule consequence_type"
                )

            validated_rules[consequence_type] = rule

        self._rules = MappingProxyType(validated_rules)

    @property
    def supported_consequence_types(self) -> tuple[str, ...]:
        """Return the configured consequence types in stable order."""

        return tuple(sorted(self._rules))

    def resolve(
        self,
        consequence: ConsequenceRecord,
    ) -> CharacterStateEffect:
        """Resolve one consequence using its explicitly configured rule."""

        if not isinstance(consequence, ConsequenceRecord):
            raise TypeError(
                "consequence must be a ConsequenceRecord"
            )

        rule = self._rules.get(consequence.consequence_type)

        if rule is None:
            raise UnmappedConsequenceTypeError(
                consequence.consequence_type
            )

        effect_value = rule.value

        if rule.operation is EffectOperation.ADD:
            effect_value *= consequence.strength

        return CharacterStateEffect(
            effect_id=(
                f"{consequence.consequence_id}:{rule.state_key}"
            ),
            consequence_id=consequence.consequence_id,
            character_id=consequence.character_id,
            state_key=rule.state_key,
            operation=rule.operation,
            value=effect_value,
            created_at=consequence.created_at,
            target_character_id=consequence.target_character_id,
        )
