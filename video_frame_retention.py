"""Count exact adjacent decoded frames rather than trusting the advertised FPS."""
import argparse
from pathlib import Path
import subprocess


def summarize_framehash(lines):
    previous = None
    count = repeats = run = longest = 0
    first_repeat = None
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        row = line.rstrip().split(",")
        if len(row) != 6 or row[0].strip() != "0":
            raise ValueError("unexpected FFmpeg framehash row")
        digest = row[-1].strip()
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("invalid SHA-256 framehash")
        count += 1
        if digest == previous:
            repeats += 1
            if first_repeat is None:
                first_repeat = count
            run += 1
        else:
            run = 1
        longest = max(longest, run)
        previous = digest
    if not count:
        raise ValueError("no video frames decoded")
    return count, repeats, first_repeat, longest


def inspect_video(path, *, ffmpeg="ffmpeg", frames=600):
    if not 1 <= frames <= 10000:
        raise ValueError("frames must be between 1 and 10000")
    path = Path(path)
    if not path.is_file():
        raise ValueError("expected a local video file")
    result = subprocess.run(
        [ffmpeg, "-v", "error", "-xerror", "-nostdin", "-i", str(path.resolve()), "-map", "0:v:0",
         "-fps_mode", "passthrough", "-frames:v", str(frames), "-f", "framehash", "-hash", "sha256", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
    )
    if result.returncode:
        raise ValueError("FFmpeg could not decode the video")
    return summarize_framehash(result.stdout.splitlines())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--frames", type=int, default=600)
    parser.add_argument("--max-repeats", type=int, default=0,
                        help="allowed number of exact adjacent repetitions (default: 0)")
    args = parser.parse_args()
    if args.max_repeats < 0:
        parser.error("--max-repeats cannot be negative")
    try:
        count, repeats, first, longest = inspect_video(
            args.video, ffmpeg=args.ffmpeg, frames=args.frames
        )
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"Could not inspect: {error}")
        return 2
    print(f"Decoded frames: {count}; exact adjacent repeats: {repeats}; "
          f"first repeated frame (1-based): {first or 'none'}; longest identical run: {longest}")
    return int(repeats > args.max_repeats)


if __name__ == "__main__":
    raise SystemExit(main())
