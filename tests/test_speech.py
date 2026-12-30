"""Run with python -m unittest discover -s tests from the project root."""
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
import wave
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import speech_sync as sync
import build_addon

SAMPLE = ROOT / "examples/dialogue"
TAKE = json.loads((SAMPLE / "performance.json").read_text(encoding="utf-8"))


class DialogueTests(unittest.TestCase):
    def generate(self, directory, **kwargs):
        return sync.generate(SAMPLE / "voice.wav", Path(directory) / "take",
                             cues=SAMPLE / "performance.json", **kwargs)

    def test_timing_and_weights(self):
        with wave.open(str(SAMPLE / "voice.wav"), "rb") as source:
            self.assertAlmostEqual(TAKE["duration"], source.getnframes() / source.getframerate())
        self.assertEqual(len(TAKE["frames"]), math.ceil(TAKE["duration"] * TAKE["fps"]) + 1)
        for row in TAKE["frames"]:
            self.assertEqual(len(row["values"]), len(TAKE["channels"]))
            self.assertTrue(all(0 <= x <= 1 for x in row["values"]))

    def test_rebuild_sample(self):
        with tempfile.TemporaryDirectory() as d:
            track = self.generate(d, acting=TAKE["acting"], style=TAKE["style"], beats=TAKE["beats"])
            self.assertEqual(track["channels"], TAKE["channels"])
            self.assertEqual(track["frames"], TAKE["frames"])
            self.assertEqual((Path(d) / "take/voice.wav").read_bytes(), (SAMPLE / "voice.wav").read_bytes())

    def test_seal_pause_and_vowels(self):
        ix = TAKE["channels"].index("jawOpen")
        peak = 0
        for cue in TAKE["mouthCues"]:
            middle = round((cue["start"] + cue["end"]) * 0.5 * TAKE["fps"])
            gap = TAKE["frames"][middle]["values"][ix]
            if cue["value"] in ("X", "A") and cue["end"] - cue["start"] > .05:
                self.assertAlmostEqual(gap, 0)
            peak = max(gap, peak)
        self.assertGreater(peak, .5)

    def test_visemes_and_untouched_recording(self):
        with tempfile.TemporaryDirectory() as d:
            track = self.generate(d, profile="visemes", acting=0, fps=30)
            self.assertEqual(len(track["channels"]), 9)
            for row in track["frames"]:
                self.assertAlmostEqual(sum(row["values"]), 1., places=4)
            with self.assertRaises(FileExistsError):
                self.generate(d)

    def test_reject_overlaps_and_wrong_duration(self):
        with self.assertRaises(ValueError):
            sync.read_cues({"mouthCues": [{"start":0,"end":.4,"value":"X"},
                                        {"start":.1,"end":.7,"value":"A"}]}, 1)
        with self.assertRaises(ValueError):
            sync.read_cues({"metadata":{"duration":2},"mouthCues":[]}, 1)

    def test_addon_contents(self):
        with tempfile.TemporaryDirectory() as d:
            with zipfile.ZipFile(build_addon.build(Path(d) / "test.zip")) as z:
                self.assertEqual(z.read("pose_links/__init__.py"),
                                 (ROOT / "engines/blender/pose_links.py").read_bytes())
                self.assertEqual(z.read("pose_links/speech_sync.py"),
                                 (ROOT / "scripts/speech_sync.py").read_bytes())


if __name__ == "__main__":
    unittest.main()
