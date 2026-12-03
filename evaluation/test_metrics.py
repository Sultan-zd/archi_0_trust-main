import unittest

from evaluation.metrics import override_frequency, summarize
from evaluation.workload import ATTACKS, accounts, generate


def row(case, attack, decision, category="normal", risk=10):
    return {"case": case, "attack": attack, "category": category, "role": "User", "decision": decision,
            "flag_replay": False, "flag_unknown_device": False, "history_points": 0, "risk": risk,
            "wall_ms": 100.0, "ai_ms": 10.0, "policy_ms": 5.0, "audit_ms": 20.0}


class MetricsTest(unittest.TestCase):
    def test_far_frr_accuracy_follow_the_classification_rule(self):
        rows = [
            row(0, False, "ALLOW"), row(1, False, "MFA"), row(2, False, "DENY"), row(3, False, "ALLOW"),
            row(4, True, "DENY", "rejeu"), row(5, True, "MFA", "usurpation"), row(6, True, "ALLOW", "horaire"),
            row(7, True, "DENY", "rejeu"),
        ]
        s = summarize(rows)
        self.assertEqual(s["far"], 0.25)       # 1 attaque acceptee sur 4 (MFA = bloquee)
        self.assertEqual(s["frr"], 0.25)       # 1 demande normale refusee sur 4 (MFA != refus)
        self.assertEqual(s["accuracy"], 0.75)
        self.assertEqual(s["legit_mfa"], 0.25)
        self.assertEqual(s["adr"], 3 / 8)
        self.assertEqual(s["blocked_by_category"], {"horaire": 0.0, "rejeu": 1.0, "usurpation": 1.0})

    def test_override_counts_corrections_and_degradations(self):
        with_ai = [row(0, True, "DENY", "reseau"), row(1, False, "DENY"), row(2, False, "ALLOW")]
        without = [row(0, True, "ALLOW", "reseau"), row(1, False, "ALLOW"), row(2, False, "ALLOW")]
        o = override_frequency(with_ai, without)
        self.assertEqual((o["pairs"], o["corrected"], o["degraded"]), (3, 1, 1))
        self.assertAlmostEqual(o["frequency"], 2 / 3)


class WorkloadTest(unittest.TestCase):
    def test_workload_is_reproducible_and_matches_the_article_distribution(self):
        people = accounts(100, 42)
        cases = generate(10_000, people, 42)
        self.assertEqual(cases, generate(10_000, people, 42))
        self.assertEqual(sum(not c["attack"] for c in cases), 5200)
        for attack in ATTACKS:
            self.assertEqual(sum(c["category"] == attack for c in cases), 800)

    def test_privilege_escalation_always_targets_a_higher_role(self):
        for c in generate(2000, accounts(100, 1), 1):
            if c["category"] == "escalade":
                self.assertNotEqual(c["role"], "Admin")
                self.assertIn(c["resource"], ["admin:firmware"] if c["role"] == "Fleet" else ["admin:firmware", "fleet:dashboard"])


if __name__ == "__main__":
    unittest.main()
