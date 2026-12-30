"""Is this the mod whose source lies here? Compares a downloaded package with the source, file by file. Reads only, runs nothing of it.

python -I pack/verify.py weather_time_ultra.sdkmod                    or the zip with the weather file

Take the source of the same version: `git checkout v0.12.0-alpha`, or the source archive of the release."""

import hashlib
import io
import sys
import zipfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "src" / "weather_time_ultra"
MOST = 4 * 1024 * 1024


def package(data: bytes) -> zipfile.ZipFile:
    outer = zipfile.ZipFile(io.BytesIO(data))
    inner = [name for name in outer.namelist() if name.endswith(f"{SOURCE.name}.sdkmod")]
    return zipfile.ZipFile(io.BytesIO(outer.read(inner[0]))) if inner else outer


def sources() -> list[Path]:
    return [file for file in SOURCE.rglob("*") if file.is_file() and "__pycache__" not in file.parts]


def differences(data: bytes) -> list[str]:
    ours = {file.relative_to(SOURCE.parent).as_posix(): file.read_bytes() for file in sources()}
    with package(data) as packed:
        theirs = [item for item in packed.infolist() if not item.is_dir()]
        found = [f"not in the source: {item.filename}" for item in theirs if item.filename not in ours]
        found += [f"twice in the package: {name}" for name in ours if sum(item.filename == name for item in theirs) > 1]
        found += [f"different: {item.filename}" for item in theirs
                  if item.filename in ours and (item.file_size > MOST or packed.read(item) != ours[item.filename])]
    return found + [f"missing in the package: {name}" for name in sorted(ours.keys() - {item.filename for item in theirs})]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    data = Path(sys.argv[1]).read_bytes()
    print(f"SHA-256 {hashlib.sha256(data).hexdigest()}")
    found = differences(data)
    print("\n".join(found) if found else f"The same {len(sources())} files as in the source.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
