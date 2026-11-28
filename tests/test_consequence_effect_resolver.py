
from datetime import datetime, timezone

import pytest

from vita_nps11.consequence_effect_resolver import (
    ConsequenceEffectResolver,
    ConsequenceEffectRule,
    UnmappedConsequenceTypeError,
)
from vita_nps11.domain.consequence_effects import (
    EffectOperation,
)
from vita_nps11.domain.consequences import ConsequenceRecord


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def make_consequence(**overrides) -> ConsequenceRecord:
    values = {
        "consequence_id": "CONSEQ-001",
        "character_id": "victim",
        "source_event_id": "EVT-001",
        "source_trace_id": "TRACE-001",
        "consequence_type": "relationship_change",
        "description": "Trust toward the traitor has been damaged.",
        "created_at": NOW,
        "strength": 0.8,
        "target_character_id": "traitor",
    }
    values.update(overrides)
    return ConsequenceRecord(**values)


def make_rule(**overrides) -> ConsequenceEffectRule:
    values = {
        "consequence_type": "relationship_change",
        "state_key": "trust",
        "operation": EffectOperation.ADD,
        "value": -0.5,
    }
    values.update(overrides)
    return ConsequenceEffectRule(**values)


def test_add_rule_scales_delta_by_consequence_strength():
    resolver = ConsequenceEffectResolver(
        {"relationship_change": make_rule()}
    )

    effect = resolver.resolve(make_consequence())

    assert effect.value == pytest.approx(-0.4)
    assert effect.operation is EffectOperation.ADD


def test_set_rule_uses_absolute_value_without_scaling():
    rule = make_rule(
        operation=EffectOperation.SET,
        value=0.25,
    )
    resolver = ConsequenceEffectResolver(
        {"relationship_change": rule}
    )

    effect = resolver.resolve(
        make_consequence(strength=0.2)
    )

    assert effect.value == pytest.approx(0.25)
    assert effect.operation is EffectOperation.SET


def test_resolved_effect_preserves_consequence_provenance():
    resolver = ConsequenceEffectResolver(
        {"relationship_change": make_rule()}
    )
    consequence = make_consequence()

    effect = resolver.resolve(consequence)

    assert effect.consequence_id == consequence.consequence_id
    assert effect.character_id == consequence.character_id
    assert effect.target_character_id == (
        consequence.target_character_id
    )
    assert effect.created_at == consequence.created_at
    assert effect.state_key == "trust"


def test_resolved_effect_id_is_deterministic():
    resolver = ConsequenceEffectResolver(
        {"relationship_change": make_rule()}
    )
    consequence = make_consequence()

    first = resolver.resolve(consequence)
    second = resolver.resolve(consequence)

    assert first.effect_id == second.effect_id
    assert first.to_record() == second.to_record()


def test_unknown_consequence_type_is_rejected():
    resolver = ConsequenceEffectResolver(
        {"relationship_change": make_rule()}
    )

    with pytest.raises(UnmappedConsequenceTypeError):
        resolver.resolve(
            make_consequence(
                consequence_type="unknown_type"
            )
        )


def test_non_consequence_input_is_rejected():
    resolver = ConsequenceEffectResolver(
        {"relationship_change": make_rule()}
    )

    with pytest.raises(TypeError):
        resolver.resolve("not-a-consequence")


def test_supported_types_are_sorted_and_immutable():
    rules = {
        "relationship_change": make_rule(),
        "confidence_change": make_rule(
            consequence_type="confidence_change",
            state_key="confidence",
        ),
    }
    resolver = ConsequenceEffectResolver(rules)

    assert resolver.supported_consequence_types == (
        "confidence_change",
        "relationship_change",
    )

    rules.clear()

    assert resolver.supported_consequence_types == (
        "confidence_change",
        "relationship_change",
    )


def test_non_mapping_rules_are_rejected():
    with pytest.raises(TypeError):
        ConsequenceEffectResolver([])


@pytest.mark.parametrize(
    "field,value",
    [
        ("consequence_type", ""),
        ("state_key", " "),
    ],
)
def test_rule_rejects_empty_identifiers(field, value):
    with pytest.raises(ValueError):
        make_rule(**{field: value})


def test_rule_rejects_invalid_operation():
    with pytest.raises(TypeError):
        make_rule(operation="multiply")


@pytest.mark.parametrize("value", [True, False, "0.5", None])
def test_rule_rejects_non_numeric_values(value):
    with pytest.raises(TypeError):
        make_rule(value=value)


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf")],
)
def test_rule_rejects_non_finite_values(value):
    with pytest.raises(ValueError):
        make_rule(value=value)


@pytest.mark.parametrize(
    "value",
    [-1.01, 1.01],
)
def test_add_rule_rejects_out_of_range_values(value):
    with pytest.raises(ValueError):
        make_rule(value=value)


@pytest.mark.parametrize(
    "value",
    [-0.01, 1.01],
)
def test_set_rule_rejects_out_of_range_values(value):
    with pytest.raises(ValueError):
        make_rule(
            operation=EffectOperation.SET,
            value=value,
        )


def test_rule_mapping_key_must_match_consequence_type():
    with pytest.raises(ValueError):
        ConsequenceEffectResolver(
            {
                "another_type": make_rule(),
            }
        )


def test_non_rule_mapping_value_is_rejected():
    with pytest.raises(TypeError):
        ConsequenceEffectResolver(
            {"relationship_change": "not-a-rule"}
        )


def test_general_consequence_produces_general_effect():
    resolver = ConsequenceEffectResolver(
        {"relationship_change": make_rule()}
    )

    effect = resolver.resolve(
        make_consequence(target_character_id=None)
    )

    assert effect.target_character_id is None
    assert effect.is_relationship_effect is False
