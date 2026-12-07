
import sys, types, unittest

# The game-rule tests can run even before Flask is installed.
try:
    import flask  # noqa
except ModuleNotFoundError:
    fake = types.ModuleType("flask")
    class FakeFlask:
        def __init__(self, *a, **k): self.config = {}
        def get(self, *a, **k): return lambda f: f
        def post(self, *a, **k): return lambda f: f
        def errorhandler(self, *a, **k): return lambda f: f
        def run(self, *a, **k): pass
    fake.Flask = FakeFlask
    fake.jsonify = lambda *a, **k: a[0] if a else {}
    fake.render_template = lambda *a, **k: ""
    fake.request = types.SimpleNamespace(get_json=lambda **k: {})
    sys.modules["flask"] = fake

from app import new_game, apply_task, finish_if_needed, TASK_CARDS, resolve_tile, do_turn, BOARD

class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = new_game({"names":["甲","乙"],"roles":["表演者","編劇"]})

    def test_create_game_initial_state(self):
        self.assertEqual(len(self.game["players"]), 2)
        self.assertEqual(self.game["version"], 0)
        self.assertEqual(self.game["players"][0]["靈感"], 3)
        self.assertEqual(self.game["players"][0]["position"], 0)

    def test_invalid_player_count(self):
        with self.assertRaises(ValueError):
            new_game({"names":["只有一人"],"roles":["表演者"]})

    def test_task_reward_only_once(self):
        p = self.game["players"][0]
        card = next(c for c in TASK_CARDS if c[0] == "即興表演")
        first = apply_task(p, card, force_success=True)
        score = p["score"]
        second = apply_task(p, card, force_success=True)
        self.assertEqual(first["type"], "task_success")
        self.assertEqual(second["type"], "task_duplicate")
        self.assertEqual(p["score"], score)
        self.assertEqual(score, 2)

    def test_ability_score_formula(self):
        p = self.game["players"][0]
        q = self.game["players"][1]
        p["演技"], p["創作"], p["技術"] = 4, 2, 3
        p["finished"] = q["finished"] = True
        finish_if_needed(self.game)
        self.assertEqual(p["score_breakdown"]["能力"], 3)
        self.assertEqual(p["score"], 3)

    def test_stage_awarded_once(self):
        p = self.game["players"][0]
        p["position"] = len(BOARD) - 1
        first = resolve_tile(p)
        second = resolve_tile(p)
        self.assertEqual(first["type"], "stage_show")
        self.assertEqual(p["score_breakdown"]["演出"], 10)
        self.assertEqual(p["score"], 10)

    def test_turn_advances_and_version(self):
        old = self.game["version"]
        result = do_turn(self.game, {"choice":"演技"})
        self.assertIn("dice", result)
        self.assertEqual(self.game["version"], old + 1)
        self.assertNotEqual(self.game["current_index"], -1)

if __name__ == "__main__":
    unittest.main()
