#!/usr/bin/env python3
"""Overlay a Chloe host video on an AINews episode.

The host track is a PiP video layer. It is deliberately separate from the
narration timeline: if the host asset is missing or composition fails, the
original episode is kept unchanged.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


def compose_host_track(
    episode: Path,
    host: Path,
    output: Path,
    *,
    width: int = 360,
    margin: int = 24,
    ffmpeg: str = "ffmpeg",
) -> bool:
    if not episode.is_file() or not host.is_file():
        return False
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f".{output.stem}-host.mp4")
    command = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(episode),
        "-stream_loop",
        "-1",
        "-i",
        str(host),
        "-filter_complex",
        f"[1:v]scale={width}:-2:force_original_aspect_ratio=decrease[host];"
        f"[0:v][host]overlay=W-w-{margin}:{margin}:shortest=1[v]",
        "-map",
        "[v]",
        "-map",
        "0:a?",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(temporary),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0 or not temporary.is_file():
        temporary.unlink(missing_ok=True)
        return False
    temporary.replace(output)
    return True


def compose_with_fallback(episode: Path, host: Path | None, output: Path) -> bool:
    if host is not None and compose_host_track(episode, host, output):
        return True
    shutil.copyfile(episode, output)
    return False


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", type=Path, required=True)
    parser.add_argument("--host", type=Path, default=None)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    hosted = compose_with_fallback(args.episode, args.host, args.output)
    print("hosted" if hosted else "fallback-without-host")


if __name__ == "__main__":
    main()
