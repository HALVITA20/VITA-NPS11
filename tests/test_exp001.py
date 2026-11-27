import unittest

from vita_nps11.experiments.decision_baseline import (
    DecisionAction, DecisionEngine, DecisionPolicy,
)
from vita_nps11.experiments.metrics import calculate_metrics
from vita_nps11.experiments.scenarios import build_betrayal_scenario


class Experiment001Tests(unittest.TestCase):
    def setUp(self):
        self.engine = DecisionEngine()

    def test_scenario_has_three_distinct_perspectives(self):
        scenario = build_betrayal_scenario()
        self.assertEqual(len(scenario.event.participants), 3)
        self.assertEqual(len(scenario.perceptions), 3)
        self.assertEqual(len({p.character_id for p in scenario.perceptions}), 3)

    def test_time_skip_is_exactly_thirty_days(self):
        scenario = build_betrayal_scenario()
        self.assertEqual(
            (scenario.decision_time - scenario.event.occurred_at).days, 30
        )

    def test_control_without_memory_cooperates(self):
        result = self.engine.decide(
            character_id="character_b", target_character_id="character_a",
            evidence_score=0.0, recalled_memory_count=0,
        )
        self.assertEqual(result.action, DecisionAction.COOPERATE)

    def test_stronger_memory_produces_more_cautious_decision(self):
        low = self.engine.decide(
            character_id="character_c", target_character_id="character_a",
            evidence_score=0.28, recalled_memory_count=1,
        )
        high = self.engine.decide(
            character_id="character_b", target_character_id="character_a",
            evidence_score=0.42, recalled_memory_count=1,
        )
        self.assertEqual(low.action, DecisionAction.CAUTIOUS)
        self.assertEqual(high.action, DecisionAction.REFUSE)

    def test_invalid_threshold_order_is_rejected(self):
        with self.assertRaises(ValueError):
            DecisionPolicy(cautious_threshold=0.5, refuse_threshold=0.4)

    def test_metrics_detect_memory_influence_and_consistency(self):
        control = (
            self.engine.decide(character_id="b", target_character_id="a",
                               evidence_score=0.0, recalled_memory_count=0),
            self.engine.decide(character_id="c", target_character_id="a",
                               evidence_score=0.0, recalled_memory_count=0),
        )
        experimental = (
            self.engine.decide(character_id="b", target_character_id="a",
                               evidence_score=0.42, recalled_memory_count=1),
            self.engine.decide(character_id="c", target_character_id="a",
                               evidence_score=0.28, recalled_memory_count=1),
        )
        metrics = calculate_metrics(control, experimental)
        self.assertAlmostEqual(metrics["consequence_influence_score"], 0.75)
        self.assertEqual(metrics["decision_consistency"], 1.0)
        self.assertEqual(metrics["decision_shift_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
