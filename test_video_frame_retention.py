import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from video_frame_retention import inspect_video, summarize_framehash


class FrameHashTests(unittest.TestCase):
    def test_counts_adjacent_only(self):
        rows = [f"0, {i}, {i}, 1, 3, {ch * 64}"
                for i, ch in enumerate("aabbbab")]
        self.assertEqual(summarize_framehash(["#format: frame checksums", *rows]), (7, 3, 2, 3))

    def test_no_frames_and_bad_row_fail(self):
        for rows in (["#format: frame checksums"], ["0, nope"]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                summarize_framehash(rows)

    def test_only_decodes_requested_local_sample(self):
        with self.assertRaisesRegex(ValueError, "10000"):
            inspect_video("does-not-exist", frames=10001)
        with self.assertRaisesRegex(ValueError, "local video"):
            inspect_video("https://example.test/video.mp4")


FFMPEG = os.environ.get("FRAME_RETENTION_FFMPEG") or shutil.which("ffmpeg")


@unittest.skipUnless(FFMPEG, "set FRAME_RETENTION_FFMPEG to a local FFmpeg binary")
class VideoFixtureTests(unittest.TestCase):
    def test_60fps_container_can_hold_30_distinct_frames(self):
        with TemporaryDirectory() as folder:
            clean = Path(folder, "clean.mkv")
            degraded = Path(folder, "holds.mkv")
            # 60 unique images. A moving bar and frame-coded background avoid ambiguous holds.
            frames = b"".join(
                b"".join(bytes([255 - i, 0, 0]) if x == i else bytes([i * 4, 20, 30])
                         for x in range(64)) * 16 for i in range(60)
            )
            subprocess.run(
                [FFMPEG, "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                 "-s", "64x16", "-r", "60", "-i", "-", "-c:v", "ffv1", str(clean)],
                input=frames, check=True, capture_output=True, timeout=30,
            )
            subprocess.run(
                [FFMPEG, "-v", "error", "-i", str(clean), "-vf", "fps=30,fps=60",
                 "-c:v", "ffv1", str(degraded)],
                check=True, capture_output=True, timeout=30,
            )
            self.assertEqual(inspect_video(clean, ffmpeg=FFMPEG), (60, 0, None, 1))
            self.assertEqual(inspect_video(degraded, ffmpeg=FFMPEG), (60, 30, 2, 2))
            self.assertEqual(inspect_video(degraded, ffmpeg=FFMPEG, frames=5), (5, 2, 2, 2))
            cli = [sys.executable, "-B", str(Path(__file__).with_name("video_frame_retention.py"))]
            for clip, options, expected in ((clean, [], 0), (degraded, [], 1),
                                            (degraded, ["--max-repeats", "30"], 0),
                                            (Path(folder, "missing.mkv"), [], 2)):
                with self.subTest(clip=clip, options=options):
                    result = subprocess.run(
                        [*cli, str(clip), "--ffmpeg", FFMPEG, *options], capture_output=True,
                        text=True, timeout=30,
                    )
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
