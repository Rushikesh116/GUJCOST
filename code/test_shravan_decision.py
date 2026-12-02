import math, unittest
from shravan_decision import *

def two_views(true_xy=(2.0, 0.5), err=0.05):
    out = []
    for rx in (0.0, 0.3):                       # robot moved 30 cm along its lane between views
        dx, dy = true_xy[0] - rx, true_xy[1]
        out.append(View((rx, 0.0), math.atan2(dy, dx), math.hypot(dx, dy) + err))
    return out

class T(unittest.TestCase):
    def test_old_rule_never_fires_for_static_single_cue(self):
        heat = Candidate(1, {"heat"}, 1.0, two_views())
        colour = Candidate(2, {"colour"}, 1.0, two_views())
        self.assertFalse(declare_old(heat, "thermal_only"))
        self.assertFalse(declare_old(colour, "colour_only"))

    def test_new_rule_fires_early_for_static_single_cue(self):
        for cue in ("heat", "colour"):
            c = Candidate(1, {cue}, 1.0, two_views())
            self.assertTrue(declare(c, 30.0), cue)

    def test_single_view_single_cue_waits_then_falls_back(self):
        c = Candidate(1, {"heat"}, 1.0, two_views()[:1])
        self.assertFalse(declare(c, 30.0))
        self.assertFalse(declare(c, 119.0))
        self.assertTrue(declare(c, 200.0))      # late-run fallback: spend the pod

    def test_both_cues_fire_at_once(self):
        self.assertTrue(declare(Candidate(1, {"heat", "colour"}, 0.9), 5.0))

    def test_flicker_is_rejected_even_late(self):
        c = Candidate(1, {"heat", "colour"}, 0.2, two_views())
        self.assertFalse(declare(c, 250.0))

    def test_parallax_rejects_two_different_objects(self):
        a = View((0.0, 0.0), math.atan2(0.5, 2.0), math.hypot(2.0, 0.5))
        b = View((0.3, 0.0), math.atan2(1.5, 1.7), math.hypot(1.7, 1.5))   # a different object
        self.assertFalse(parallax_ok([a, b]))

    def test_parallax_needs_a_baseline(self):
        v = two_views()[0]
        self.assertFalse(parallax_ok([v, View((0.05, 0.0), v.bearing_rad, v.range_m)]))

    def test_threshold_shape(self):
        self.assertEqual(threshold(0), THRESH_NORMAL)
        self.assertEqual(threshold(300), THRESH_FORCED)
        self.assertTrue(THRESH_FORCED < threshold(160) < THRESH_NORMAL)

    def test_pods_go_to_best_candidates_first(self):
        cs = [Candidate(1, {"heat"}, 1.0, two_views()),                 # 1.8
              Candidate(2, {"heat", "colour"}, 1.0, two_views()),       # 2.6
              Candidate(3, {"heat", "colour", "motion"}, 1.0),          # 2.5
              Candidate(4, {"heat"}, 0.3, two_views())]                 # flicker
        self.assertEqual(allocate_pods(cs, 50.0, 2), [2, 3])

if __name__ == "__main__":
    unittest.main()
