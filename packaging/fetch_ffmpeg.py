"""Download static GPL builds of ffmpeg and ffprobe for this platform into packaging/bin.

Windows and Linux: github.com/BtbN/FFmpeg-Builds. macOS: ffmpeg.martin-riedl.de.
Every archive is checked against the checksum published next to it.
`--system` copies the ffmpeg found on PATH instead (local test builds only).
"""

import hashlib
import io
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
TARGET = HERE / "bin"
BTBN = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest"
BRANCH = "8.1"
BTBN_FILES = {
    ("Linux", "x86_64"): f"ffmpeg-n{BRANCH}-latest-linux64-gpl-{BRANCH}.tar.xz",
    ("Linux", "aarch64"): f"ffmpeg-n{BRANCH}-latest-linuxarm64-gpl-{BRANCH}.tar.xz",
    ("Windows", "AMD64"): f"ffmpeg-n{BRANCH}-latest-win64-gpl-{BRANCH}.zip",
}
MAC = "https://ffmpeg.martin-riedl.de/redirect/latest/macos"
TOOLS = ("ffmpeg", "ffprobe")


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "tapecut-build"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return response.read(), response.geturl()


def verified(data, expected, name):
    found = hashlib.sha256(data).hexdigest()
    if found != expected:
        raise SystemExit(f"checksum mismatch for {name}")
    print(f"{name} sha256 {found}")
    return data


def extract(data, name):
    """Write only the two expected programs, whatever else the archive holds."""
    wanted = {n for t in TOOLS for n in (t, f"{t}.exe")}
    if name.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for member in archive.namelist():
                if Path(member).name in wanted:
                    (TARGET / Path(member).name).write_bytes(archive.read(member))
    else:
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            for member in archive:
                if member.isfile() and Path(member.name).name in wanted:
                    (TARGET / Path(member.name).name).write_bytes(archive.extractfile(member).read())


def main():
    shutil.rmtree(TARGET, ignore_errors=True)
    TARGET.mkdir()
    system, machine = platform.system(), platform.machine()
    if "--system" in sys.argv:
        sources = ["ffmpeg from the build machine"]
        for tool in TOOLS:
            shutil.copy(shutil.which(tool), TARGET)
    elif system == "Darwin":
        arch, sources = {"arm64": "arm64", "x86_64": "amd64"}[machine], []
        for tool in TOOLS:
            data, url = get(f"{MAC}/{arch}/release/{tool}.zip")
            checksum = get(f"{url}.sha256")[0].split()[0].decode()
            extract(verified(data, checksum, f"{tool}.zip"), f"{tool}.zip")
            sources.append(url)
    else:
        name = BTBN_FILES[system, machine]
        sums = dict(line.split()[::-1] for line in get(f"{BTBN}/checksums.sha256")[0].decode().splitlines())
        extract(verified(get(f"{BTBN}/{name}")[0], sums[name], name), name)
        sources = [f"{BTBN}/{name}"]
    suffix = ".exe" if system == "Windows" else ""
    for tool in TOOLS:
        (TARGET / f"{tool}{suffix}").chmod(0o755)
    version = subprocess.run([str(TARGET / f"ffmpeg{suffix}"), "-version"],
                             capture_output=True, text=True, check=True).stdout
    (TARGET / "FFMPEG.txt").write_text(
        "tapecut ships these unmodified GPL builds of FFmpeg.\n"
        f"Binaries: {' '.join(sources)}\nSource code: https://ffmpeg.org/releases/ and "
        f"https://git.ffmpeg.org/ffmpeg.git (version below)\n\n{version}", encoding="utf-8")
    print(version.splitlines()[0])


if __name__ == "__main__":
    main()
