"""Optional offline extraction. Only verified, private copies reach native tools."""

import json
import os
import re
import selectors
import shutil
import signal
import stat
import subprocess
import time
import wave
from array import array
from collections import defaultdict
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

from .evidence import Extraction, Finding, Region, Timed
from .sources import Media, regular_file, signature_matches

BASE_EN = "a03779c86df3323075f5e796cb2ce5029f00ec8869eee3fdfb897afe36c6d002"
OUTPUT_LIMIT = 4 * 1024 * 1024
MAX_SECONDS = 1800
MAX_PIXELS = 24_000_000
TOOLS = ("ffmpeg", "ffprobe", "whisper-cli", "tesseract")


class Unavailable(Exception):
    """Fixed messages only. Never propagate process output or private paths."""


def available(path: Path) -> bool:
    try:
        return stat.S_ISREG(path.lstat().st_mode) and os.access(path, os.R_OK)
    except OSError:
        return False


def preflight(source: Media, path: Path | None, model: Path | None) -> str:
    if path is None:
        return "media not supplied"
    if not available(path):
        return "media unavailable"
    video = source.category == "video"
    tools = list(TOOLS) if video else ["ffmpeg", "tesseract"]
    plan = "verify and read image text"
    if video:
        plan = "verify, sample frames, read visible text and transcribe speech"
        if model is None:
            plan += " (speech unavailable without --model)"
        elif not available(model):
            plan += " (local speech model unavailable)"
    missing = [name for name in tools if not shutil.which(name)]
    if missing:
        plan += " | unavailable: " + ", ".join(missing)
    return plan


def run_tool(
    folder: Path, name: str, args: list[str], timeout: float = 90
) -> tuple[bytes, bytes]:
    """Bound both pipes while the process runs. Stop the entire job on interruption."""
    binary = shutil.which(name) if name in TOOLS else None
    if not binary:
        raise Unavailable(f"{name} unavailable")
    env = {"HOME": str(folder), "TMPDIR": str(folder), "LC_ALL": "C", "OMP_THREAD_LIMIT": "1"}
    deadline = time.monotonic() + timeout
    with (
        subprocess.Popen(
            [os.path.abspath(binary), *args],
            cwd=folder,
            env=env,
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as child,
        selectors.DefaultSelector() as selector,
    ):
        output, error = bytearray(), bytearray()
        try:
            selector.register(child.stdout, selectors.EVENT_READ, output)
            selector.register(child.stderr, selectors.EVENT_READ, error)
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise Unavailable(f"{name} timed out")
                for key, _ in selector.select(remaining):
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        selector.unregister(key.fd)
                    elif len(key.data) + len(chunk) > OUTPUT_LIMIT:
                        raise Unavailable(f"{name} output limit")
                    else:
                        key.data.extend(chunk)
            if child.wait(timeout=max(0, deadline - time.monotonic())):
                raise Unavailable(f"{name} failed")
        except subprocess.TimeoutExpired:
            raise Unavailable(f"{name} timed out") from None
        finally:
            if child.returncode is None:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
    return bytes(output), bytes(error)


def verified_copy(path: Path, destination: Path, digest: str, size: int):
    checksum = sha256()
    with regular_file(path) as handle, destination.open("xb") as target:
        if os.fstat(handle.fileno()).st_size != size:
            raise Unavailable("size mismatch")
        remaining = size
        while chunk := handle.read(min(1024 * 1024, remaining + 1)):
            remaining -= len(chunk)
            if remaining < 0:
                raise Unavailable("size mismatch")
            checksum.update(chunk)
            target.write(chunk)
    if checksum.hexdigest() != digest:
        raise Unavailable("fingerprint mismatch")


def input_options(source: Media) -> list[str]:
    options = ["-protocol_whitelist", "file", "-max_pixels", str(MAX_PIXELS)]
    if source.category == "video":
        return options + ["-f", "mov", "-enable_drefs", "0", "-use_absolute_path", "0"]
    return options + [
        "-f",
        "png_pipe" if source.filename.lower().endswith(".png") else "jpeg_pipe",
    ]


def probe(folder: Path, options: list[str]) -> tuple[dict, dict | None]:
    stdout, _ = run_tool(
        folder,
        "ffprobe",
        [
            "-v",
            "error",
            *options,
            "-show_entries",
            "stream=codec_type,start_time,width,height,duration:stream_disposition=attached_pic",
            "-of",
            "json",
            "input",
        ],
    )
    streams = json.loads(stdout)["streams"]
    video = next(
        (
            s
            for s in streams
            if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    if not video or not 0 < video["width"] * video["height"] <= MAX_PIXELS:
        raise Unavailable("unsupported video stream or dimensions")
    return video, next((s for s in streams if s["codec_type"] == "audio"), None)


def parse_ocr(raw: bytes, slot: int, frame_ms: int | None) -> list[Finding]:
    lines = raw.decode("utf-8").splitlines()
    if (
        not lines
        or lines[0].split()
        != "level page_num block_num par_num line_num word_num left top width height conf text".split()
    ):
        raise ValueError
    groups = defaultdict(list)
    dimensions = None
    for row in lines[1:]:
        fields = row.split("\t", 11)
        if len(fields) != 12 or fields[0] not in ("1", "2", "3", "4", "5"):
            raise ValueError
        left, top, width, height = map(int, fields[6:10])
        if fields[0] == "1":
            if dimensions or width <= 0 or height <= 0 or width * height > MAX_PIXELS:
                raise ValueError
            dimensions = width, height
        elif fields[0] == "5" and fields[11].strip():
            score = float(fields[10])
            if not 0 <= score <= 100 or min(left, top) < 0 or min(width, height) <= 0:
                raise ValueError
            groups[tuple(fields[1:5])].append(
                (left, top, left + width, top + height, score, fields[11])
            )
    if not dimensions:
        raise ValueError
    result = []
    for words in groups.values():
        left, top, right, bottom, scores, text = zip(*words, strict=True)
        region = Region(
            slot=slot,
            frame_ms=frame_ms,
            image_width=dimensions[0],
            image_height=dimensions[1],
            left=min(left),
            top=min(top),
            width=max(right) - min(left),
            height=max(bottom) - min(top),
            confidence=round(sum(scores) / len(scores), 2),
        )
        result.append(Finding(text=" ".join(text), locator=region))
    return result


def frames(
    folder: Path, options: list[str], video: bool
) -> tuple[list[tuple[str, int | None]], bool]:
    args = [
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "info",
        *options,
        "-i",
        "input",
        "-map",
        "0:V:0",
        "-map_metadata",
        "-1",
        "-an",
        "-sn",
        "-dn",
        "-threads",
        "1",
    ]
    if not video:
        run_tool(folder, "ffmpeg", [*args, "-frames:v", "1", "still.png"])
        return [("still.png", None)], False
    select = (
        "setpts=PTS-STARTPTS,select='if(isnan(prev_selected_t),1,"
        "gte(t-prev_selected_t,1)*(gt(scene,0.4)+gte(t-prev_selected_t,5)))',showinfo"
    )
    _, log = run_tool(
        folder,
        "ffmpeg",
        [*args, "-vf", select, "-fps_mode", "passthrough", "-frames:v", "60", "frame%03d.png"],
    )
    stamps = re.findall(
        rb"(?m)^\[Parsed_showinfo_[^\]]+\]\s+n:\s*(\d+)\s+pts:\s*-?\d+\s+pts_time:([^\s]+)", log
    )
    files = sorted(folder.glob("frame*.png"))
    if (
        not files
        or len(files) > 60
        or len(stamps) < len(files)
        or (len(files) < 60 and len(stamps) != len(files))
        or any(int(n) != i for i, (n, _) in enumerate(stamps))
    ):
        raise ValueError
    if any(p.name != f"frame{i:03d}.png" for i, p in enumerate(files, 1)):
        raise ValueError
    times = [round(float(t) * 1000) for _, t in stamps[: len(files)]]
    if times[0] != 0 or any(b - a < 1000 for a, b in pairwise(times)):
        raise ValueError
    return [(p.name, t) for p, t in zip(files, times, strict=True)], len(files) == 60


def transcription(data: bytes, slot: int, offset: int, duration: int) -> list[Finding]:
    segments = json.loads(data)["transcription"]
    if not isinstance(segments, list):
        raise ValueError
    result = []
    previous = 0
    for segment in segments:
        start, end = segment["offsets"]["from"], segment["offsets"]["to"]
        if (
            type(start) is not int
            or type(end) is not int
            or not previous <= start < end <= duration
        ):
            raise ValueError
        previous = start
        result.append(
            Finding(
                text=segment["text"],
                locator=Timed(
                    origin="speech", slot=slot, start_ms=start + offset, end_ms=end + offset
                ),
            )
        )
    return result


def speech(
    folder: Path, options: list[str], slot: int, model: Path, video: dict, audio: dict
) -> list[Finding]:
    offset = round((float(audio["start_time"]) - float(video["start_time"])) * 1000)
    duration = float(audio["duration"])
    if not 0 < duration <= MAX_SECONDS:
        raise Unavailable("unsupported audio duration")
    run_tool(
        folder,
        "ffmpeg",
        [
            "-nostdin",
            "-v",
            "error",
            *options,
            "-i",
            "input",
            "-map",
            "0:a:0",
            "-map_metadata",
            "-1",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-t",
            str(MAX_SECONDS),
            "-c:a",
            "pcm_s16le",
            "audio.wav",
        ],
    )
    with wave.open(str(folder / "audio.wav"), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
            raise ValueError
        length = round(wav.getnframes() / 16)
        while block := wav.readframes(16000):
            if any(abs(v) > 32 for v in array("h", block)):
                break
        else:
            raise Unavailable("silent audio, review manually")
    if abs(length - duration * 1000) > 250:
        raise Unavailable("inconsistent audio timing")
    verified_copy(model, folder / "model.bin", BASE_EN, 147964211)
    run_tool(
        folder,
        "whisper-cli",
        [
            "-ng",
            "-np",
            "-l",
            "en",
            "-m",
            "model.bin",
            "-f",
            "audio.wav",
            "-oj",
            "-of",
            "speech",
        ],
        timeout=300,
    )
    with regular_file(folder / "speech.json") as handle:
        data = handle.read(OUTPUT_LIMIT + 1)
    if len(data) > OUTPUT_LIMIT:
        raise ValueError
    return transcription(data, slot, offset, length)


def extract(slot: int, source: Media, path: Path | None, model: Path | None):
    """Keep independently successful operations, and disclose every coverage gap."""
    results = []
    operations = []

    def record(operation, status, detail, times=None):
        operations.append(
            Extraction(
                slot=slot,
                operation=operation,
                status=status,
                detail=detail,
                frame_times_ms=times,
            )
        )

    def attempt(operation, fn):
        try:
            return fn()
        except Unavailable as exc:
            record(operation, "failed", str(exc))
        except OSError:
            record(operation, "failed", "file or local tool unavailable")
        except (
            ValueError,
            KeyError,
            TypeError,
            OverflowError,
            IndexError,
            wave.Error,
            EOFError,
            AttributeError,
            RecursionError,
        ):
            record(operation, "failed", "invalid output or timing")
        return None

    if path is None:
        record("media", "skipped", "original not supplied")
        return results, operations

    with TemporaryDirectory(prefix="creator-analysis-") as tmp:
        folder = Path(tmp)
        options = input_options(source)
        video = source.category == "video"

        def verify():
            verified_copy(path, folder / "input", source.sha256, source.byte_count)
            with (folder / "input").open("rb") as f:
                if not signature_matches(
                    Path(source.filename).suffix.lower(), f.read(16), source.byte_count
                ):
                    raise Unavailable("media header mismatch")
            return probe(folder, options) if video else ({}, None)

        streams = attempt("media", verify)
        if streams is None:
            return results, operations
        visual, audio = streams
        record("media", "ok", "verified original")
        if video:
            if not audio:
                record("speech", "skipped", "no audio stream")
            elif not model:
                record("speech", "skipped", "no local model supplied")
            else:
                words = attempt(
                    "speech", lambda: speech(folder, options, slot, model, visual, audio)
                )
                if words is not None:
                    results.extend(words)
                    record(
                        "speech",
                        "ok" if words else "skipped",
                        f"{len(words)} estimated segments",
                    )
        sampled = attempt("frames", lambda: frames(folder, options, video))
        if sampled is not None:
            images, truncated = sampled
            record(
                "frames",
                "truncated" if truncated else "ok",
                f"{len(images)} sampled",
                [t for _, t in images] if video else None,
            )

            def recognize():
                found = []
                for name, timestamp in images:
                    stdout, _ = run_tool(
                        folder, "tesseract", [name, "stdout", "-l", "eng", "--psm", "6", "tsv"]
                    )
                    found.extend(parse_ocr(stdout, slot, timestamp))
                return found

            lines = attempt("ocr", recognize)
            if lines is not None:
                results.extend(lines)
                record("ocr", "ok" if lines else "skipped", f"{len(lines)} visible text lines")
    return results, operations
