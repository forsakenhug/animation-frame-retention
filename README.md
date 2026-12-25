# Animation Frame Retention

A small read-only check for a pair of PNG/APNG or WebP files. It flags an unexpected change in the number of frames or the presence of animation after rotation, crop, resize, or export. APNG default images are reported separately and not counted as animation frames.

From a Python environment with Pillow and WebP support:

    python animation_frame_retention.py before.webp after.webp
    python -B -m unittest -v

Exit 0 means frame count and presence of animation match, 1 means they changed, and 2 means a file could not be inspected or the format was not supported. This checks metadata exposed by Pillow, not pixel content, timing, playback correctness, decodability of every frame, or preservation of a separate poster. It writes no images.

The tests create small encoded fixtures with Pillow, including animated PNG and WebP, static controls, a partially lost sequence, and APNG with a poster. They model the frame loss reported in [web-files #40](https://github.com/KobeBrandt/web-files/issues/40), not a run of the editor.


## Check video exports for exact frame holds

With FFmpeg 5.1+ on PATH (or pass its path with `--ffmpeg`):

    python video_frame_retention.py export.mkv --frames 600

The video check decodes the first video stream without forcing a new frame rate. It counts **exactly identical adjacent decoded frames**, reports the first repeated frame and longest identical run, and never reads audio. It does not trust the advertised FPS. It exits 0 if repetitions are within `--max-repeats` (default 0), 1 above that limit, and 2 if it cannot inspect the input. It only reads local files and does not modify them.

Use it with a known moving test clip, ideally with a different frame number on each image. A freeze frame or static title can legitimately repeat. Lossy encoders can make two copies of the same image differ slightly; no exact duplicates does **not** rule out judder, missing frames, variable frame timing or near-identical frames.

Run `python -B -m unittest -v test_video_frame_retention`. With `FRAME_RETENTION_FFMPEG` set to a local FFmpeg binary (or FFmpeg on PATH), the integration test makes a one-second lossless clip at 60 fps and a 30→60 fps copy. Both decode to 60 frames; only the latter repeats 30. This reproduces the symptom class from [Kinoklip #121](https://github.com/SeniorMatt/kinoklip/issues/121), not the editor's Linux export itself.
