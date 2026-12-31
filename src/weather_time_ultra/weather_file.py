"""Which weather file belongs to this version of the mod. Written by pack/build_pack.py.

Whoever updates the mod can forget the other file. A pak begins with the checksum of what is in it, so 48 bytes say whether it is the right one; its
size would not: a version that only changes numbers has the same."""

AT = slice(28, 48)
MARK = "26cde5170d2d36a851a3b6820701303e990ca168"
