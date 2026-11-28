
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from math import inf, nan

from vita_nps11.consequence_engine import (
    ConsequenceEngine,
    ConsequencePolicy,
    ConsequenceProposal,
    ConsequenceRejectedError,
    UnknownSourceTraceError,
)
from vita_nps11.domain.events import (
    EventParticipant,
    ParticipantRole,
    WorldEvent,
)
from vita_nps11.domain.perception import (
    PerceptionRecord,
    PerceptionSource,
)
from vita_nps11.storage.sqlite_store import SQLiteStore


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


class TestConsequenceEngine(unittest.TestCase):
    def setUp(self):
        self.store = SQLiteStore()
        self.engine = ConsequenceEngine(self.store)

        event = WorldEvent(
            event_id="EVT-BETRAYAL",
            event_type="betrayal",
            occurred_at=NOW,
            description="A trusted companion betrayed the character.",
            participants=(
                EventParticipant(
                    "victim",
                    ParticipantRole.VICTIM,
                ),
                EventParticipant(
                    "traitor",
                    ParticipantRole.PERPETRATOR,
                ),
            ),
        )
        self.store.append_event(event)

        self.trace = PerceptionRecord(
            trace_id="TRACE-BETRAYAL",
            character_id="victim",
            event_id="EVT-BETRAYAL",
            source=PerceptionSource.DIRECT,
            summary="The character personally experienced betrayal.",
            observed_at=NOW,
            salience=0.9,
            confidence=0.95,
            context_tags=("betrayal", "trust"),
            subject_character_id="traitor",
        )
        self.store.add_memory_trace(
            self.trace,
            role_weight=1.0,
            source_weight=1.0,
        )

        self.proposal = ConsequenceProposal(
            consequence_id="CONSEQ-001",
            character_id="victim",
            source_trace_id="TRACE-BETRAYAL",
            consequence_type="relationship_change",
            description="Trust toward the traitor has been damaged.",
            created_at=NOW + timedelta(minutes=1),
            strength=0.8,
            target_character_id="traitor",
        )

    def tearDown(self):
        self.store.close()

    def test_valid_proposal_creates_consequence(self):
        result = self.engine.submit(self.proposal)

        self.assertTrue(result)

        consequences = self.store.consequences_for_character(
            "victim"
        )

        self.assertEqual(len(consequences), 1)
        self.assertEqual(
            consequences[0].consequence_id,
            "CONSEQ-001",
        )

    def test_source_event_is_taken_from_memory_trace(self):
        self.engine.submit(self.proposal)

        consequences = self.store.consequences_for_character(
            "victim"
        )

        self.assertEqual(
            consequences[0].source_event_id,
            "EVT-BETRAYAL",
        )

    def test_unknown_source_trace_is_rejected(self):
        invalid = replace(
            self.proposal,
            consequence_id="CONSEQ-UNKNOWN",
            source_trace_id="TRACE-UNKNOWN",
        )

        with self.assertRaises(UnknownSourceTraceError):
            self.engine.submit(invalid)

    def test_source_trace_from_another_character_is_rejected(self):
        invalid = replace(
            self.proposal,
            consequence_id="CONSEQ-WRONG-CHARACTER",
            character_id="traitor",
        )

        with self.assertRaises(UnknownSourceTraceError):
            self.engine.submit(invalid)

    def test_low_salience_is_rejected(self):
        strict_engine = ConsequenceEngine(
            self.store,
            ConsequencePolicy(min_salience=0.95),
        )

        with self.assertRaises(ConsequenceRejectedError):
            strict_engine.submit(self.proposal)

    def test_low_confidence_is_rejected(self):
        strict_engine = ConsequenceEngine(
            self.store,
            ConsequencePolicy(min_confidence=0.99),
        )

        with self.assertRaises(ConsequenceRejectedError):
            strict_engine.submit(self.proposal)

    def test_consequence_cannot_predate_source_experience(self):
        invalid = replace(
            self.proposal,
            consequence_id="CONSEQ-PAST",
            created_at=NOW - timedelta(seconds=1),
        )

        with self.assertRaises(ConsequenceRejectedError):
            self.engine.submit(invalid)

    def test_identical_proposal_is_idempotent(self):
        first = self.engine.submit(self.proposal)
        second = self.engine.submit(self.proposal)

        self.assertTrue(first)
        self.assertFalse(second)

        consequences = self.store.consequences_for_character(
            "victim"
        )

        self.assertEqual(len(consequences), 1)

    def test_rejected_proposal_does_not_create_consequence(self):
        strict_engine = ConsequenceEngine(
            self.store,
            ConsequencePolicy(min_salience=0.95),
        )

        with self.assertRaises(ConsequenceRejectedError):
            strict_engine.submit(self.proposal)

        consequences = self.store.consequences_for_character(
            "victim"
        )

        self.assertEqual(consequences, ())

    # ---------------------------------------------------------
    # CONSEQUENCE PROPOSAL NUMERIC VALIDATION
    # ---------------------------------------------------------

    def test_strength_accepts_zero_and_one(self):
        zero = replace(self.proposal, strength=0.0)
        one = replace(self.proposal, strength=1.0)

        self.assertEqual(zero.strength, 0.0)
        self.assertEqual(one.strength, 1.0)

    def test_strength_rejects_boolean_values(self):
        for value in (True, False):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    replace(self.proposal, strength=value)

    def test_strength_rejects_non_numeric_values(self):
        for value in ("0.5", None, object()):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    replace(self.proposal, strength=value)

    def test_strength_rejects_non_finite_values(self):
        for value in (nan, inf, -inf):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    replace(self.proposal, strength=value)

    def test_strength_rejects_values_outside_unit_interval(self):
        for value in (-0.001, 1.001, -1, 2):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    replace(self.proposal, strength=value)

    # ---------------------------------------------------------
    # CONSEQUENCE PROPOSAL DATETIME VALIDATION
    # ---------------------------------------------------------

    def test_created_at_must_be_datetime(self):
        for value in ("2026-11-28T12:00:00Z", None, 123):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    replace(self.proposal, created_at=value)

    def test_created_at_must_be_timezone_aware(self):
        naive_datetime = datetime(2026, 11, 28, 12, 0)

        with self.assertRaisesRegex(
            ValueError,
            "created_at must be timezone-aware",
        ):
            replace(
                self.proposal,
                created_at=naive_datetime,
            )

    def test_created_at_accepts_other_aware_timezone(self):
        other_timezone = timezone(timedelta(hours=3))
        aware_datetime = datetime(
            2026,
            11,
            28,
            15,
            1,
            tzinfo=other_timezone,
        )

        proposal = replace(
            self.proposal,
            created_at=aware_datetime,
        )

        self.assertEqual(
            proposal.created_at,
            aware_datetime,
        )

    # ---------------------------------------------------------
    # CONSEQUENCE POLICY VALIDATION
    # ---------------------------------------------------------

    def test_policy_accepts_boundary_thresholds(self):
        policy = ConsequencePolicy(
            min_salience=0.0,
            min_confidence=1.0,
        )

        self.assertEqual(policy.min_salience, 0.0)
        self.assertEqual(policy.min_confidence, 1.0)

    def test_policy_rejects_boolean_thresholds(self):
        for field in ("min_salience", "min_confidence"):
            for value in (True, False):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(TypeError):
                        ConsequencePolicy(
                            **{field: value}
                        )

    def test_policy_rejects_non_numeric_thresholds(self):
        for field in ("min_salience", "min_confidence"):
            for value in ("0.5", None, object()):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(TypeError):
                        ConsequencePolicy(
                            **{field: value}
                        )

    def test_policy_rejects_non_finite_thresholds(self):
        for field in ("min_salience", "min_confidence"):
            for value in (nan, inf, -inf):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        ConsequencePolicy(
                            **{field: value}
                        )

    def test_policy_rejects_thresholds_outside_unit_interval(self):
        for field in ("min_salience", "min_confidence"):
            for value in (-0.001, 1.001, -1, 2):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        ConsequencePolicy(
                            **{field: value}
                        )

    def test_engine_rejects_invalid_policy_type(self):
        with self.assertRaises(TypeError):
            ConsequenceEngine(self.store, object())

    # ---------------------------------------------------------
    # ENGINE INPUT VALIDATION
    # ---------------------------------------------------------

    def test_submit_rejects_invalid_proposal_type(self):
        for value in (None, object(), "proposal"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    self.engine.submit(value)

    # ---------------------------------------------------------
    # REQUIRED FIELD VALIDATION
    # ---------------------------------------------------------

    def test_required_string_fields_reject_empty_values(self):
        required_fields = (
            "consequence_id",
            "character_id",
            "source_trace_id",
            "consequence_type",
            "description",
        )

        for field in required_fields:
            for value in ("", "   ", None, 123):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        replace(
                            self.proposal,
                            **{field: value},
                        )

    def test_target_character_id_must_be_none_or_non_empty_string(self):
        valid = replace(
            self.proposal,
            target_character_id=None,
        )
        self.assertIsNone(valid.target_character_id)

        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    replace(
                        self.proposal,
                        target_character_id=value,
                    )


if __name__ == "__main__":
    unittest.main()
