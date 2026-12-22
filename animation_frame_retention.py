"""Check frame count and animation presence after an image edit."""
import argparse
import json
import sys
import warnings
from pathlib import Path

from PIL import Image


def inspect(path):
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(path, formats=["PNG", "WEBP"]) as image:
            frames = getattr(image, "n_frames", 1)
            apng_poster = image.format == "PNG" and bool(image.info.get("default_image"))
            frames -= int(apng_poster)
            if frames < 1:
                raise ValueError("image has no counted frames")
            return {"format": image.format, "frames": frames,
                    "animated": bool(getattr(image, "is_animated", False)),
                    "poster": apng_poster}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    images = {}
    for side in ("before", "after"):
        try:
            images[side] = inspect(getattr(args, side))
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError,
                Image.DecompressionBombWarning) as error:
            print(f"invalid or unsupported {side} image ({type(error).__name__})", file=sys.stderr)
            return 2
    changed = any(images["before"][key] != images["after"][key] for key in ("frames", "animated"))
    print(json.dumps({**images, "retained": not changed}))
    return int(changed)


if __name__ == "__main__":
    sys.exit(main())
