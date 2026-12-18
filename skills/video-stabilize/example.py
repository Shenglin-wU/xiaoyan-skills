"""Make a short shaky clip (a slow pan with a jerky hand), steady it, and read the shake
of both films back."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tests"))

from _footage import film  # noqa: E402  (synthetic footage helper used by the tests)

from video_stabilize import shake_of, stabilize_file  # noqa: E402

folder = Path(tempfile.mkdtemp(prefix="video_stabilize_"))
shaky = film(folder / "shaky.mp4", 4, shake=4.0, pan=1.0)
out = folder / "steadied.mp4"
report = stabilize_file(shaky, out)
print(f"changed={report['changed']} reason={report['reason'] or '-'} zoom={report['zoom']}")
before, after = shake_of(shaky), shake_of(out)
print(f"shake before {before:.5f}, after {after:.5f}  ({(1 - after / before) * 100:.0f}% less)")
print(f"written: {out}")
