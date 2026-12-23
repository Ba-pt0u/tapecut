# PyInstaller recipe: pyinstaller packaging/tapecut.spec (run fetch_ffmpeg.py first)
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

root = Path(SPECPATH).parent
sys.path.insert(0, str(root))
from tapecut import __version__

datas, binaries, hidden = collect_all("rapidocr_onnxruntime")
datas += [(str(root / "tapecut/web"), "tapecut/web"),
          (str(root / "packaging/bin/FFMPEG.txt"), "."), (str(root / "LICENSE"), ".")]
binaries += [(str(p), "bin") for p in (root / "packaging/bin").glob("ff*") if p.suffix != ".txt"]

analysis = Analysis([str(root / "packaging/launch.py")], pathex=[str(root)], datas=datas,
                    binaries=binaries, hiddenimports=hidden, excludes=["tkinter", "matplotlib"])
exe = EXE(PYZ(analysis.pure), analysis.scripts, [], exclude_binaries=True, name="tapecut",
          console=False, upx=False,
          icon=str(root / "packaging/tapecut.ico") if sys.platform == "win32" else None)
folder = COLLECT(exe, analysis.binaries, analysis.datas, name="tapecut", upx=False)
if sys.platform == "darwin":
    BUNDLE(folder, name="tapecut.app", icon=str(root / "packaging/tapecut.icns"), bundle_identifier="io.github.ba-pt0u.tapecut",
           version=__version__, info_plist={"NSHighResolutionCapable": True,
                                            "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True}})
