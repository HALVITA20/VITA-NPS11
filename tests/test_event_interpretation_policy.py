
import pytest

from vita_nps11.domain.events import ParticipantRole
from vita_nps11.domain.perception import PerceptionSource
from vita_nps11.event_interpretation_policy import (
    EventInterpretationPolicy,
    EventInterpretationRule,
    UnknownEventInterpretationError,
    create_betrayal_policy,
)


def test_betrayal_policy_has_role_specific_rules():
    policy = create_betrayal_policy()

    victim = policy.resolve(
        "betrayal",
        ParticipantRole.VICTIM,
    )
    perpetrator = policy.resolve(
        "betrayal",
        ParticipantRole.PERPETRATOR,
    )
    witness = policy.resolve(
        "betrayal",
        ParticipantRole.WITNESS,
    )

    assert victim.perception_source is PerceptionSource.DIRECT
    assert perpetrator.perception_source is PerceptionSource.DIRECT
    assert witness.perception_source is PerceptionSource.WITNESSED

    assert victim.consequence_type != perpetrator.consequence_type
    assert victim.consequence_type != witness.consequence_type
    assert perpetrator.consequence_type != witness.consequence_type

    assert victim.target_role is ParticipantRole.PERPETRATOR
    assert witness.target_role is ParticipantRole.PERPETRATOR
    assert perpetrator.target_role is None


def test_policy_rejects_unknown_event_role_pair():
    policy = create_betrayal_policy()

    with pytest.raises(UnknownEventInterpretationError):
        policy.resolve(
            "unknown_event",
            ParticipantRole.VICTIM,
        )


def test_policy_rejects_duplicate_rules():
    rule = EventInterpretationRule(
        event_type="test_event",
        role=ParticipantRole.VICTIM,
        perception_source=PerceptionSource.DIRECT,
        perception_summary="A limited observation.",
        consequence_type="test_consequence",
        consequence_description="A test consequence.",
    )

    with pytest.raises(ValueError, match="duplicate"):
        EventInterpretationPolicy((rule, rule))


def test_rule_normalizes_context_tags():
    rule = EventInterpretationRule(
        event_type="test_event",
        role=ParticipantRole.VICTIM,
        perception_source=PerceptionSource.DIRECT,
        perception_summary="A limited observation.",
        consequence_type="test_consequence",
        consequence_description="A test consequence.",
        context_tags=(" Trust ", "betrayal", "trust"),
    )

    assert rule.context_tags == ("betrayal", "trust")


def test_rule_rejects_self_target_role():
    with pytest.raises(ValueError, match="cannot be"):
        EventInterpretationRule(
            event_type="test_event",
            role=ParticipantRole.VICTIM,
            perception_source=PerceptionSource.DIRECT,
            perception_summary="A limited observation.",
            consequence_type="test_consequence",
            consequence_description="A test consequence.",
            target_role=ParticipantRole.VICTIM,
        )
