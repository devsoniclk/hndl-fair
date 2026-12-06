import json, os, random, unittest
from hndl_fair.model import simulate, migration_value, sample_arrival
EX = os.path.join(os.path.dirname(__file__), "..", "examples", "scenario.json")


def sc(**kw):
    base = {"start_year": 2027, "arrival_curve": [[2035, 1.0]], "assets": [
        {"name": "a", "records_per_year": 100, "shelf_life_years": 20, "value_per_record": [10, 10], "migrated_year": 2030}]}
    base.update(kw); return base


class T(unittest.TestCase):
    def test_arrival_sampling(self):
        rng = random.Random(0)
        ys = [sample_arrival(rng, [[2030, 0.5], [2040, 1.0]]) for _ in range(5000)]
        self.assertAlmostEqual(sum(1 for y in ys if y <= 2030) / 5000, 0.5, delta=0.03)
        self.assertIsNone(sample_arrival(random.Random(1), [[2030, 0.0]]))

    def test_deterministic_case(self):
        # CRQC in 2035, captured 2027-2029 (3 years x 100), shelf life 20 -> all exposed, value 10
        r = simulate(sc(), trials=100)
        self.assertAlmostEqual(r["expected_loss"], 3000)

    def test_short_shelf_life_safe(self):
        s = sc(); s["assets"][0]["shelf_life_years"] = 2
        self.assertEqual(simulate(s, trials=100)["expected_loss"], 0)

    def test_already_migrated_safe(self):
        s = sc(); s["assets"][0]["migrated_year"] = 2027
        self.assertEqual(simulate(s, trials=100)["expected_loss"], 0)

    def test_discounting(self):
        r = simulate(sc(discount_rate=0.1), trials=100)
        self.assertAlmostEqual(r["expected_loss"], 3000 / 1.1 ** 8, places=3)

    def test_earlier_migration_helps(self):
        mv = migration_value(json.load(open(EX)), "patient-records", trials=3000)
        losses = [m["expected_loss"] for m in mv]
        self.assertTrue(all(losses[i] >= losses[i + 1] for i in range(len(losses) - 1)))

    def test_bad_curve(self):
        with self.assertRaises(ValueError):
            simulate(sc(arrival_curve=[[2040, 0.5], [2030, 0.6]]))


if __name__ == "__main__":
    unittest.main()
