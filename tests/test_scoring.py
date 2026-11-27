
import unittest
from datetime import datetime, timedelta, timezone

from vita_nps11.memory.scoring import MemoryPolicy, score_memory


class MemoryScoringTests(unittest.TestCase):
    NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)

    def calculate_score(
        self,
        *,
        age_days=0,
        salience=1.0,
        confidence=1.0,
        role_weight=1.0,
        source_weight=1.0,
        memory_tags=("betrayal",),
        query_tags=("betrayal",),
        policy=None,
    ):
        return score_memory(
            observed_at=self.NOW - timedelta(days=age_days),
            now=self.NOW,
            salience=salience,
            confidence=confidence,
            role_weight=role_weight,
            source_weight=source_weight,
            memory_tags=memory_tags,
            query_tags=query_tags,
            policy=policy or MemoryPolicy(),
        )

    # ---------------------------------------------------------
    # TEMPORAL DECAY
    # ---------------------------------------------------------

    def test_decay_never_increases_with_age(self):
        recent = self.calculate_score(age_days=1)
        old = self.calculate_score(age_days=60)

        self.assertGreater(
            recent.final_score,
            old.final_score,
        )

    def test_decay_is_half_after_one_half_life(self):
        result = self.calculate_score(age_days=30)

        self.assertAlmostEqual(
            result.temporal_decay,
            0.5,
        )

    def test_decay_is_quarter_after_two_half_lives(self):
        result = self.calculate_score(age_days=60)

        self.assertAlmostEqual(
            result.temporal_decay,
            0.25,
        )

    def test_future_event_has_zero_age(self):
        result = score_memory(
            observed_at=self.NOW + timedelta(days=5),
            now=self.NOW,
            salience=1.0,
            confidence=1.0,
            role_weight=1.0,
            source_weight=1.0,
            memory_tags=("betrayal",),
            query_tags=("betrayal",),
            policy=MemoryPolicy(),
        )

        self.assertEqual(result.age_days, 0.0)
        self.assertAlmostEqual(result.temporal_decay, 1.0)

    # ---------------------------------------------------------
    # PARTICIPANT ROLE WEIGHTS
    # ---------------------------------------------------------

    def test_default_role_weights(self):
        policy = MemoryPolicy()

        expected = {
            "victim": 1.00,
            "perpetrator": 0.95,
            "witness": 0.75,
            "other_present": 0.45,
            "not_participant": 1.00,
        }

        for role, expected_weight in expected.items():
            with self.subTest(role=role):
                self.assertEqual(
                    policy.role_weight(role),
                    expected_weight,
                )

    def test_unknown_role_has_zero_weight(self):
        policy = MemoryPolicy()

        self.assertEqual(
            policy.role_weight("unknown_role"),
            0.0,
        )

    def test_role_weight_changes_final_score(self):
        victim = self.calculate_score(role_weight=1.0)
        witness = self.calculate_score(role_weight=0.75)

        self.assertGreater(
            victim.final_score,
            witness.final_score,
        )

    # ---------------------------------------------------------
    # INFORMATION SOURCE WEIGHTS
    # ---------------------------------------------------------

    def test_default_source_weights(self):
        policy = MemoryPolicy()

        expected = {
            "direct": 1.00,
            "witnessed": 0.90,
            "testimony": 0.55,
            "document": 0.70,
            "inference": 0.40,
        }

        for source, expected_weight in expected.items():
            with self.subTest(source=source):
                self.assertEqual(
                    policy.source_weight(source),
                    expected_weight,
                )

    def test_unknown_source_has_zero_weight(self):
        policy = MemoryPolicy()

        self.assertEqual(
            policy.source_weight("unknown_source"),
            0.0,
        )

    def test_source_weight_changes_final_score(self):
        direct = self.calculate_score(source_weight=1.0)
        testimony = self.calculate_score(source_weight=0.55)

        self.assertGreater(
            direct.final_score,
            testimony.final_score,
        )

    # ---------------------------------------------------------
    # CONTEXT MATCHING
    # ---------------------------------------------------------

    def test_matching_context_uses_match_factor(self):
        result = self.calculate_score(
            memory_tags=("betrayal", "trust"),
            query_tags=("betrayal",),
        )

        self.assertEqual(
            result.context_factor,
            1.0,
        )

    def test_mismatching_context_uses_mismatch_factor(self):
        result = self.calculate_score(
            memory_tags=("battle",),
            query_tags=("betrayal",),
        )

        self.assertEqual(
            result.context_factor,
            0.55,
        )

    def test_unspecified_context_uses_unspecified_factor(self):
        result = self.calculate_score(
            memory_tags=(),
            query_tags=("betrayal",),
        )

        self.assertEqual(
            result.context_factor,
            0.80,
        )

    # ---------------------------------------------------------
    # COMBINED SCORING MODEL
    # ---------------------------------------------------------

    def test_final_score_matches_multiplicative_formula(self):
        result = self.calculate_score(
            age_days=30,
            salience=0.9,
            confidence=0.95,
            role_weight=0.75,
            source_weight=0.90,
        )

        expected = (
            0.9
            * 0.95
            * 0.75
            * 0.90
            * 0.50
            * 1.00
        )

        self.assertAlmostEqual(
            result.final_score,
            expected,
        )

    def test_zero_weight_produces_zero_score(self):
        result = self.calculate_score(
            role_weight=0.0,
        )

        self.assertEqual(
            result.final_score,
            0.0,
        )

    # ---------------------------------------------------------
    # CONFIGURATION VALIDATION
    # ---------------------------------------------------------

    def test_invalid_half_life_rejected(self):
        for half_life in (0, -1):
            with self.subTest(half_life=half_life):
                with self.assertRaises(ValueError):
                    MemoryPolicy(
                        half_life_days=half_life,
                    )

    def test_invalid_role_weight_rejected(self):
        with self.assertRaises(ValueError):
            MemoryPolicy(
                role_weights=(("victim", 1.1),),
            )

    def test_invalid_source_weight_rejected(self):
        with self.assertRaises(ValueError):
            MemoryPolicy(
                source_weights=(("direct", -0.1),),
            )

    def test_invalid_context_factor_rejected(self):
        with self.assertRaises(ValueError):
            MemoryPolicy(
                context_match_factor=1.5,
            )

    # ---------------------------------------------------------
    # DATETIME VALIDATION
    # ---------------------------------------------------------

    def test_naive_observation_datetime_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "observed_at must be timezone-aware",
        ):
            score_memory(
                observed_at=datetime(2026, 1, 1),
                now=self.NOW,
                salience=1.0,
                confidence=1.0,
                role_weight=1.0,
                source_weight=1.0,
                memory_tags=(),
                query_tags=(),
                policy=MemoryPolicy(),
            )

    def test_naive_current_datetime_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "now must be timezone-aware",
        ):
            score_memory(
                observed_at=self.NOW,
                now=datetime(2026, 11, 28),
                salience=1.0,
                confidence=1.0,
                role_weight=1.0,
                source_weight=1.0,
                memory_tags=(),
                query_tags=(),
                policy=MemoryPolicy(),
            )


if __name__ == "__main__":
    unittest.main()
