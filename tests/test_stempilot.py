import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "stem-pilot" / "scripts"))
import stempilot as sp

class ModelChoice(unittest.TestCase):
    def test_large_needs_7gb(self):
        self.assertEqual(sp.recommend_model(8), "v1-Large")
        self.assertEqual(sp.recommend_model(7), "v1-Large")
    def test_small_below_7gb_and_unknown(self):
        self.assertEqual(sp.recommend_model(6), "v1-Small")
        self.assertEqual(sp.recommend_model(None), "v1-Small")
    def test_dereverb(self):
        self.assertEqual(sp.recommend_model(24, dereverb=True), "dereverb-v1-Large")

class StemsAndCommands(unittest.TestCase):
    def test_validate_stems_canonical_order(self):
        self.assertEqual(sp.validate_stems(["bass", "vocals", "bass"]), ["vocals", "bass"])
    def test_validate_stems_rejects_unknown(self):
        with self.assertRaises(ValueError):
            sp.validate_stems(["guitar"])
    def test_build_command_subset_and_quality(self):
        cmd = sp.build_command(Path("song.wav"), Path("out"), "v1-Small", ["vocals"], "medium")
        self.assertEqual(cmd[:2], ["stem-fission", "song.wav"])
        self.assertIn("--stems", cmd)
        self.assertIn("vocals", cmd)
        self.assertIn("medium", cmd)
    def test_build_command_all_stems_omits_flag(self):
        cmd = sp.build_command(Path("song.wav"), Path("out"), "v1-Large", list(sp.STEMS))
        self.assertNotIn("--stems", cmd)
    def test_build_command_rejects_bad_model(self):
        with self.assertRaises(ValueError):
            sp.build_command(Path("song.wav"), Path("out"), "v9", ["vocals"])

class OutputChecks(unittest.TestCase):
    def test_find_stem_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "song_vocals.wav").write_bytes(b"x")
            (root / "song_drums.wav").write_bytes(b"x")
            found = sp.find_stem_files(root, ["vocals", "drums", "bass"])
            self.assertTrue(found["vocals"].endswith("song_vocals.wav"))
            self.assertTrue(found["drums"].endswith("song_drums.wav"))
            self.assertIsNone(found["bass"])
    def test_karaoke_command_needs_three_stems(self):
        with self.assertRaises(ValueError):
            sp.karaoke_command({"drums": "d.wav", "bass": None, "other": "o.wav"}, Path("inst.wav"))
        cmd = sp.karaoke_command({"drums": "d.wav", "bass": "b.wav", "other": "o.wav"}, Path("inst.wav"))
        self.assertEqual(cmd[0], "ffmpeg")
        self.assertEqual(cmd[-1], "inst.wav")
    def test_dry_run_plans_without_input_file(self):
        result = sp.separate_one(Path("nope.wav"), Path("stems"), "v1-Small", ["vocals"], None, dry_run=True, karaoke=False)
        self.assertEqual(result["status"], "planned")
    def test_rejects_non_audio(self):
        with self.assertRaises(ValueError):
            sp.separate_one(Path("notes.txt"), Path("stems"), "v1-Small", ["vocals"], None, dry_run=True, karaoke=False)

class Preflight(unittest.TestCase):
    def test_preflight_shape(self):
        info = sp.preflight(vram_gb=4)
        self.assertEqual(info["recommended_model"], "v1-Small")
        self.assertIn("stem-fission", info["install_command"])

if __name__ == "__main__":
    unittest.main()
