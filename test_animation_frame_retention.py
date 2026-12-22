import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

CLI = Path(__file__).with_name("animation_frame_retention.py")


class RetentionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)

    def make(self, name, count=1, poster=False, size=(8, 12)):
        colors = ["red", "white", "blue", "green"]
        images = [Image.new("RGB", size, color) for color in colors[:count + poster]]
        path = self.path / name
        options = {}
        if count > 1 or poster:
            options = dict(save_all=True, append_images=images[1:], duration=70, loop=0)
            if poster:
                options["default_image"] = True
        images[0].save(path, **options)
        return path

    def compare(self, before, after, expected):
        p = subprocess.run([sys.executable, str(CLI), str(before), str(after)],
                           text=True, capture_output=True, check=False)
        self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
        return json.loads(p.stdout) if expected != 2 else {}

    def test_webp_flattened(self):
        result = self.compare(self.make("before.webp", 3), self.make("after.webp"), 1)
        self.assertEqual((result["before"]["frames"], result["after"]["frames"]), (3, 1))

    def test_apng_flattened(self):
        result = self.compare(self.make("before.png", 3), self.make("after.png"), 1)
        self.assertEqual((result["before"]["frames"], result["after"]["frames"]), (3, 1))

    def test_still_webp(self):
        self.compare(self.make("before.webp"), self.make("after.webp", size=(12, 8)), 0)

    def test_still_png(self):
        self.compare(self.make("before.png"), self.make("after.png", size=(12, 8)), 0)

    def test_animation_retained_through_resize_and_format_change(self):
        self.compare(self.make("before.webp", 3), self.make("after.png", 3, size=(12, 8)), 0)

    def test_partial_loss_is_not_retained(self):
        self.compare(self.make("before.webp", 3), self.make("after.webp", 2), 1)

    def test_apng_poster_not_an_animation_frame(self):
        result = self.compare(self.make("before.png", 3, True), self.make("after.png", 3), 0)
        self.assertEqual(result["before"]["frames"], 3)
        self.assertTrue(result["before"]["poster"])

    def test_unsupported_file_does_not_pass(self):
        self.compare(self.make("before.webp"), self.make("after.jpg"), 2)
