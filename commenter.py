"""Find Kotlin files and add a user-supplied comment to each one."""

import os
import stat
import tempfile
from pathlib import Path


STYLES = ("Single-line", "Multi-line", "KDoc")
UTF8_BOM = b"\xef\xbb\xbf"


def find_kotlin_files(folder: Path) -> list[Path]:
    if not folder.is_dir():
        raise ValueError("Choose an existing folder.")

    def raise_error(error: OSError) -> None:
        raise error

    files = []
    for root, dirs, names in os.walk(folder, followlinks=False, onerror=raise_error):
        root_path = Path(root)
        dirs[:] = sorted(d for d in dirs if not (root_path / d).is_symlink())
        for name in sorted(names):
            path = root_path / name
            if name.endswith(".kt") and not path.is_symlink() and path.is_file():
                files.append(path)
    return files


def format_comment(text: str, style: str, newline: str = "\n") -> bytes:
    text = text.strip()
    if not text:
        raise ValueError("Enter comment text.")
    if style not in STYLES:
        raise ValueError("Choose a valid comment style.")
    if style != "Single-line" and ("/*" in text or "*/" in text):
        raise ValueError("Multi-line and KDoc text cannot contain /* or */.")

    lines = text.splitlines()
    if style == "Single-line":
        comment = newline.join("// " + line if line else "//" for line in lines)
    else:
        opening = "/*" if style == "Multi-line" else "/**"
        comment = newline.join([opening, *(" * " + line if line else " *" for line in lines), " */"])
    return (comment + newline).encode("utf-8")


def add_comment(path: Path, text: str, style: str) -> None:
    """Atomically replace a regular file, retaining its contents and permission bits."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as source:
        original_stat = os.fstat(source.fileno())
        if not stat.S_ISREG(original_stat.st_mode):
            raise ValueError(f"Not a regular file: {path}")
        data = source.read()

    try:
        data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("File is not UTF-8 encoded.") from error
    if b"\x00" in data:
        raise ValueError("File contains NUL bytes and may not be UTF-8 text.")

    first_lf = data.find(b"\n")
    newline = "\r\n" if first_lf > 0 and data[first_lf - 1:first_lf] == b"\r" else "\n"
    comment = format_comment(text, style, newline)
    bom = UTF8_BOM if data.startswith(UTF8_BOM) else b""
    content = data[len(bom):]
    prefix = bom
    if content.startswith(b"#!"):
        end = content.find(b"\n")
        if end == -1:
            prefix += content + newline.encode()
            content = b""
        else:
            prefix += content[:end + 1]
            content = content[end + 1:]

    temp_name = None
    try:
        temp_fd, temp_name = tempfile.mkstemp(prefix=".kotlin-commenter-", dir=path.parent)
        with os.fdopen(temp_fd, "wb") as target:
            target.write(prefix + comment + content)
        os.chmod(temp_name, stat.S_IMODE(original_stat.st_mode))
        current_stat = path.stat(follow_symlinks=False)
        if (current_stat.st_dev, current_stat.st_ino, current_stat.st_size, current_stat.st_mtime_ns) != (
            original_stat.st_dev, original_stat.st_ino, original_stat.st_size, original_stat.st_mtime_ns
        ):
            raise OSError(f"File changed while it was being processed: {path}")
        os.replace(temp_name, path)
        temp_name = None
    finally:
        if temp_name is not None:
            os.unlink(temp_name)
