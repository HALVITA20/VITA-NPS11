import unittest
from datetime import datetime, timedelta, timezone

from vita_nps11.memory.scoring import MemoryPolicy, score_memory


class MemoryScoringTests(unittest.TestCase):
    def test_decay_never_increases_with_age(self):
        now = datetime(2026, 11, 28, tzinfo=timezone.utc)
        policy = MemoryPolicy()
        recent = score_memory(
            observed_at=now - timedelta(days=1), now=now,
            salience=1, confidence=1, role_weight=1, source_weight=1,
            memory_tags=(), query_tags=(), policy=policy,
        )
        old = score_memory(
            observed_at=now - timedelta(days=60), now=now,
            salience=1, confidence=1, role_weight=1, source_weight=1,
            memory_tags=(), query_tags=(), policy=policy,
        )
        self.assertGreater(recent.final_score, old.final_score)

    def test_role_weight_changes_score(self):
        now = datetime(2026, 11, 28, tzinfo=timezone.utc)
        policy = MemoryPolicy()
        victim = score_memory(
            observed_at=now, now=now, salience=1, confidence=1,
            role_weight=1, source_weight=1, memory_tags=(), query_tags=(),
            policy=policy,
        )
        witness = score_memory(
            observed_at=now, now=now, salience=1, confidence=1,
            role_weight=0.75, source_weight=1, memory_tags=(), query_tags=(),
            policy=policy,
        )
        self.assertGreater(victim.final_score, witness.final_score)

    def test_invalid_half_life_rejected(self):
        with self.assertRaises(ValueError):
            MemoryPolicy(half_life_days=0)


if __name__ == "__main__":
    unittest.main()
