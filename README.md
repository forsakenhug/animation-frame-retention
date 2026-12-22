# Animation Frame Retention

A small read-only check for a pair of PNG/APNG or WebP files. It flags an unexpected change in the number of frames or the presence of animation after rotation, crop, resize, or export. APNG default images are reported separately and not counted as animation frames.

From a Python environment with Pillow and WebP support:

    python animation_frame_retention.py before.webp after.webp
    python -B -m unittest -v

Exit 0 means frame count and presence of animation match, 1 means they changed, and 2 means a file could not be inspected or the format was not supported. This checks metadata exposed by Pillow, not pixel content, timing, playback correctness, decodability of every frame, or preservation of a separate poster. It writes no images.

The tests create small encoded fixtures with Pillow, including animated PNG and WebP, static controls, a partially lost sequence, and APNG with a poster. They model the frame loss reported in [web-files #40](https://github.com/KobeBrandt/web-files/issues/40), not a run of the editor.
