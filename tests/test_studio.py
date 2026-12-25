import copy
import json
import tempfile
import unittest
from pathlib import Path
from studio import prepare, validate

PACK = json.loads((Path(__file__).resolve().parents[1] / "episodes/nokia_pilot.json").read_text(encoding="utf-8"))

class StudioTests(unittest.TestCase):
    def test_pilot(self):
        self.assertEqual(validate(PACK), [])
    def test_unknown_claim(self):
        p = copy.deepcopy(PACK)
        p["scenes"][0]["claim_ids"] = ["fake"]
        self.assertTrue(validate(p))
    def test_unresolved_rights(self):
        p = copy.deepcopy(PACK)
        p["scenes"][0]["rights_status"] = "unknown"
        self.assertTrue(validate(p))
    def test_recreation_label(self):
        p = copy.deepcopy(PACK)
        p["scenes"][1].pop("label")
        self.assertTrue(validate(p))
    def test_duration(self):
        p = copy.deepcopy(PACK)
        p["scenes"][0]["seconds"] = 999
        self.assertTrue(validate(p))
    def test_unknown_cast(self):
        p = copy.deepcopy(PACK)
        p["scenes"][2]["character_ids"] = ["missing"]
        self.assertTrue(validate(p))
    def test_no_fixed_host(self):
        p = copy.deepcopy(PACK)
        p["character_policy"] = "fixed_host"
        self.assertTrue(validate(p))
    def test_character_scene_requires_cast(self):
        p = copy.deepcopy(PACK)
        p["scenes"][2]["character_ids"] = []
        self.assertTrue(validate(p))
    def test_visual_style(self):
        p = copy.deepcopy(PACK)
        p["visual_style"] = "3d"
        self.assertTrue(validate(p))
    def test_missing_camera(self):
        p = copy.deepcopy(PACK)
        p["scenes"][0]["direction"].pop("camera")
        self.assertTrue(validate(p))
    def test_blank_lighting(self):
        p = copy.deepcopy(PACK)
        p["scenes"][0]["direction"]["lighting"] = " "
        self.assertTrue(validate(p))
    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(prepare(PACK, tmp), 75)
            result = json.loads((Path(tmp) / "timeline.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "PREPRODUCTION_ONLY")
            self.assertEqual(result["visual_style"], "cinematic_2d")
            self.assertIn("emotional_beat", result["scenes"][0]["direction"])
            self.assertEqual(len(result["characters"]), 3)
            self.assertEqual(result["scenes"][-1]["end_seconds"], 75)

if __name__ == "__main__":
    unittest.main()
