"""Is this the mod whose source lies here? Compares a downloaded package with the source, file by file. Reads only, runs nothing of it.

python -I pack/verify.py weather_time_ultra.sdkmod                    or the zip with the weather file

Take the source of the same version: `git checkout v0.12.0-alpha`, or the source archive of the release."""

import hashlib
import io
import sys
import zipfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "src" / "weather_time_ultra"
MOD, PAK = f"sdk_mods/{SOURCE.name}.sdkmod", "OakGame/Content/Paks/WeatherTimeUltra_999_P.pak"         # all there is in the zip with both
MOST, MOST_PAK = 4 * 1024 * 1024, 32 * 1024 * 1024                         # bytes; a file made to unpack for ever is refused


def sdkmod(data: bytes) -> tuple[bytes, list[str], str]:
    """The mod itself, what does not belong beside it, and the checksum of the weather file in a zip that holds both."""
    with zipfile.ZipFile(io.BytesIO(data)) as outer:
        items = [item for item in outer.infolist() if not item.is_dir()]
        if not any(item.filename.lower().endswith(".sdkmod") for item in items):
            return data, [], ""
        found = [f"does not belong here: {item.filename}" for item in items if item.filename not in (MOD, PAK)]
        found += [f"missing, or there twice: {name}" for name in (MOD, PAK) if sum(item.filename == name for item in items) != 1]
        found += [f"too big: {item.filename}" for item in items if item.file_size > (MOST_PAK if item.filename == PAK else MOST)]
        return (b"", found, "") if found else (outer.read(MOD), [], hashlib.sha256(outer.read(PAK)).hexdigest())


def sources() -> list[Path]:
    return [file for file in SOURCE.rglob("*") if file.is_file() and "__pycache__" not in file.parts]


def differences(data: bytes) -> list[str]:
    ours = {file.relative_to(SOURCE.parent).as_posix(): file.read_bytes() for file in sources()}
    data, wrong, _pak = sdkmod(data)
    if wrong:
        return wrong
    with zipfile.ZipFile(io.BytesIO(data)) as packed:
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
    if not found and (pak := sdkmod(data)[2]):
        print(f"The weather file beside it is not compared, it holds no program. Its SHA-256, to compare with SHA256SUMS.txt: {pak}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
