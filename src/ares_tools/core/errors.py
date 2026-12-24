"""错误类型与退出码。"""

from __future__ import annotations

from typing import ClassVar

# 设计文档 4.4 节定义的退出码。
EXIT_OK = 0
EXIT_INTERNAL = 1
EXIT_USAGE = 2
EXIT_INPUT = 3
EXIT_ARTIFACT = 4
EXIT_IO = 5
EXIT_OPTIONAL_DEPENDENCY = 6


class AresToolsError(Exception):
    """项目可预期错误基类。"""

    # 基类兜底退出码；正常输入不应直接触发基类。
    exit_code: ClassVar[int] = EXIT_INTERNAL

    def __init__(self, message: str, *, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint

    def __str__(self) -> str:
        if self.hint:
            return f"{self.message}\nHint: {self.hint}"
        return self.message


class UsageError(AresToolsError):
    """CLI 用法或交互边界错误。"""

    exit_code = EXIT_USAGE


class InputError(AresToolsError):
    """配置、结构、输入文件或参数内容错误。"""

    exit_code = EXIT_INPUT


class ArtifactError(AresToolsError):
    """缺失产物或产物格式不支持。"""

    exit_code = EXIT_ARTIFACT


class FileIOError(AresToolsError):
    """写入冲突、权限、备份或 I/O 错误。"""

    exit_code = EXIT_IO


class OptionalDependencyError(AresToolsError):
    """可选依赖未安装。"""

    exit_code = EXIT_OPTIONAL_DEPENDENCY
