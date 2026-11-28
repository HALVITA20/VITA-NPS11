
import unittest
from datetime import datetime, timedelta, timezone
from math import inf, nan

from vita_nps11.memory.scoring import MemoryPolicy, score_memory


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


class MemoryScoringTests(unittest.TestCase):

    def calculate_score(self, **overrides):
        values = {
            "observed_at": NOW - timedelta(days=0),
            "now": NOW,
            "salience": 1.0,
            "confidence": 1.0,
            "role_weight": 1.0,
            "source_weight": 1.0,
            "memory_tags": ("betrayal",),
            "query_tags": ("betrayal",),
            "policy": MemoryPolicy(),
        }
        values.update(overrides)
        return score_memory(**values)

    # ---------------------------------------------------------
    # TEMPORAL DECAY
    # ---------------------------------------------------------

    def test_decay_never_increases_with_age(self):
        recent = self.calculate_score(
            observed_at=NOW - timedelta(days=1)
        )
        old = self.calculate_score(
            observed_at=NOW - timedelta(days=60)
        )
        self.assertGreater(recent.final_score, old.final_score)

    def test_decay_is_half_after_one_half_life(self):
        result = self.calculate_score(
            observed_at=NOW - timedelta(days=30)
        )
        self.assertAlmostEqual(result.temporal_decay, 0.5)

    def test_decay_is_quarter_after_two_half_lives(self):
        result = self.calculate_score(
            observed_at=NOW - timedelta(days=60)
        )
        self.assertAlmostEqual(result.temporal_decay, 0.25)

    def test_future_observation_has_zero_age(self):
        result = self.calculate_score(
            observed_at=NOW + timedelta(days=5)
        )
        self.assertEqual(result.age_days, 0.0)
        self.assertAlmostEqual(result.temporal_decay, 1.0)

    # ---------------------------------------------------------
    # ROLE AND SOURCE WEIGHTS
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
        for role, weight in expected.items():
            with self.subTest(role=role):
                self.assertEqual(policy.role_weight(role), weight)

    def test_unknown_role_has_zero_weight(self):
        self.assertEqual(MemoryPolicy().role_weight("unknown"), 0.0)

    def test_default_source_weights(self):
        policy = MemoryPolicy()
        expected = {
            "direct": 1.00,
            "witnessed": 0.90,
            "testimony": 0.55,
            "document": 0.70,
            "inference": 0.40,
        }
        for source, weight in expected.items():
            with self.subTest(source=source):
                self.assertEqual(policy.source_weight(source), weight)

    def test_unknown_source_has_zero_weight(self):
        self.assertEqual(MemoryPolicy().source_weight("unknown"), 0.0)

    def test_role_weight_changes_score(self):
        victim = self.calculate_score(role_weight=1.0)
        witness = self.calculate_score(role_weight=0.75)
        self.assertGreater(victim.final_score, witness.final_score)

    def test_source_weight_changes_score(self):
        direct = self.calculate_score(source_weight=1.0)
        testimony = self.calculate_score(source_weight=0.55)
        self.assertGreater(direct.final_score, testimony.final_score)

    # ---------------------------------------------------------
    # CONTEXT MATCHING
    # ---------------------------------------------------------

    def test_matching_context_uses_match_factor(self):
        result = self.calculate_score(
            memory_tags=("betrayal", "trust"),
            query_tags=("betrayal",),
        )
        self.assertEqual(result.context_factor, 1.0)

    def test_mismatching_context_uses_mismatch_factor(self):
        result = self.calculate_score(
            memory_tags=("battle",),
            query_tags=("betrayal",),
        )
        self.assertEqual(result.context_factor, 0.55)

    def test_unspecified_context_uses_unspecified_factor(self):
        result = self.calculate_score(
            memory_tags=(),
            query_tags=("betrayal",),
        )
        self.assertEqual(result.context_factor, 0.80)

    def test_context_matching_is_symmetric(self):
        first = self.calculate_score(
            memory_tags=("betrayal",),
            query_tags=("trust", "betrayal"),
        )
        second = self.calculate_score(
            memory_tags=("trust", "betrayal"),
            query_tags=("betrayal",),
        )
        self.assertEqual(first.context_factor, second.context_factor)

    # ---------------------------------------------------------
    # COMBINED SCORING MODEL
    # ---------------------------------------------------------

    def test_final_score_matches_multiplicative_formula(self):
        result = self.calculate_score(
            observed_at=NOW - timedelta(days=30),
            salience=0.9,
            confidence=0.95,
            role_weight=0.75,
            source_weight=0.90,
        )
        expected = 0.9 * 0.95 * 0.75 * 0.90 * 0.50 * 1.00
        self.assertAlmostEqual(result.final_score, expected)

    def test_zero_weight_produces_zero_score(self):
        result = self.calculate_score(role_weight=0.0)
        self.assertEqual(result.final_score, 0.0)

    # ---------------------------------------------------------
    # HALF-LIFE VALIDATION
    # ---------------------------------------------------------

    def test_non_positive_half_life_is_rejected(self):
        for value in (0, -1, -0.5):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    MemoryPolicy(half_life_days=value)

    def test_non_finite_half_life_is_rejected(self):
        for value in (nan, inf, -inf):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    MemoryPolicy(half_life_days=value)

    def test_boolean_half_life_is_rejected(self):
        for value in (True, False):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    MemoryPolicy(half_life_days=value)

    def test_non_numeric_half_life_is_rejected(self):
        for value in ("30", None, object()):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    MemoryPolicy(half_life_days=value)

    # ---------------------------------------------------------
    # WEIGHT TABLE VALIDATION
    # ---------------------------------------------------------

    def test_weights_outside_unit_interval_are_rejected(self):
        invalid_values = (-0.1, 1.1, -1, 2)
        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    MemoryPolicy(
                        role_weights=(("victim", value),)
                    )

    def test_non_finite_weights_are_rejected(self):
        for value in (nan, inf, -inf):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    MemoryPolicy(
                        role_weights=(("victim", value),)
                    )

    def test_boolean_weight_is_rejected(self):
        with self.assertRaises(TypeError):
            MemoryPolicy(
                role_weights=(("victim", True),)
            )

    def test_non_numeric_weight_is_rejected(self):
        for value in ("0.5", None, object()):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    MemoryPolicy(
                        role_weights=(("victim", value),)
                    )

    def test_weight_table_must_be_tuple(self):
        with self.assertRaises(TypeError):
            MemoryPolicy(role_weights=[("victim", 1.0)])

    def test_weight_entry_must_be_pair(self):
        for entry in (("victim",), ("victim", 1.0, "extra"), "invalid"):
            with self.subTest(entry=entry):
                with self.assertRaises(ValueError):
                    MemoryPolicy(role_weights=(entry,))

    def test_weight_key_must_be_non_empty_string(self):
        for key in ("", " ", 123):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    MemoryPolicy(
                        role_weights=((key, 1.0),)
                    )

    def test_duplicate_weight_keys_are_rejected(self):
        with self.assertRaises(ValueError):
            MemoryPolicy(
                role_weights=(
                    ("victim", 1.0),
                    ("victim", 0.8),
                )
            )

    def test_source_weight_table_is_validated(self):
        with self.assertRaises(ValueError):
            MemoryPolicy(
                source_weights=(("direct", 1.5),)
            )

    # ---------------------------------------------------------
    # CONTEXT FACTOR VALIDATION
    # ---------------------------------------------------------

    def test_context_factors_outside_unit_interval_are_rejected(self):
        fields = (
            "context_match_factor",
            "context_mismatch_factor",
            "context_unspecified_factor",
        )
        for field in fields:
            for value in (-0.1, 1.1):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        MemoryPolicy(**{field: value})

    def test_non_finite_context_factors_are_rejected(self):
        fields = (
            "context_match_factor",
            "context_mismatch_factor",
            "context_unspecified_factor",
        )
        for field in fields:
            for value in (nan, inf, -inf):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        MemoryPolicy(**{field: value})

    def test_boolean_context_factor_is_rejected(self):
        with self.assertRaises(TypeError):
            MemoryPolicy(context_match_factor=True)

    # ---------------------------------------------------------
    # DATETIME VALIDATION
    # ---------------------------------------------------------

    def test_non_datetime_observation_is_rejected(self):
        for value in ("2026-01-01", None, 123):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    self.calculate_score(observed_at=value)

    def test_non_datetime_current_time_is_rejected(self):
        for value in ("2026-01-01", None, 123):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    self.calculate_score(now=value)

    def test_naive_observation_datetime_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "observed_at must be timezone-aware",
        ):
            self.calculate_score(
                observed_at=datetime(2026, 1, 1)
            )

    def test_naive_current_datetime_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "now must be timezone-aware",
        ):
            self.calculate_score(
                now=datetime(2026, 11, 28)
            )


if __name__ == "__main__":
    unittest.main()
