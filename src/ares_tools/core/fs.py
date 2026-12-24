"""文件与路径基础设施：路径解析、原子写入、备份和 stdout/文件输出。"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from ares_tools.core.errors import FileIOError

__all__ = ["write_bytes", "write_text"]


def write_bytes(
    path: str | Path,
    data: bytes,
    *,
    force: bool = False,
) -> None:
    """Write bytes atomically, refusing to replace an existing file by default."""

    target = Path(path)
    if target.exists() and not force:
        raise FileIOError(
            f"output file already exists: {target}",
            hint="choose a different path or pass --force to replace it",
        )

    directory = target.parent
    temporary: str | None = None
    try:
        descriptor, temporary = tempfile.mkstemp(
            dir=directory,
            prefix=f".{target.name}.",
        )
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        mode = 0o644
        if target.exists():
            mode = target.stat().st_mode & 0o777
        os.chmod(temporary, mode)
        os.replace(temporary, target)
        temporary = None
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot write output file {target}: {detail}",
            hint="check the output directory and permissions",
        ) from error
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary)
            except OSError:
                pass


def write_text(path: str | Path, text: str, *, force: bool = False) -> None:
    """Write UTF-8 text atomically, refusing to replace an existing file by default."""

    write_bytes(path, text.encode("utf-8"), force=force)
