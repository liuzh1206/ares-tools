"""错误类型与退出码测试。"""

import pytest

from ares_tools.core.errors import (
    EXIT_ARTIFACT,
    EXIT_INPUT,
    EXIT_INTERNAL,
    EXIT_IO,
    EXIT_OPTIONAL_DEPENDENCY,
    EXIT_USAGE,
    AresToolsError,
    ArtifactError,
    FileIOError,
    InputError,
    OptionalDependencyError,
    UsageError,
)


@pytest.mark.parametrize(
    ("error_type", "exit_code"),
    [
        (AresToolsError, EXIT_INTERNAL),
        (UsageError, EXIT_USAGE),
        (InputError, EXIT_INPUT),
        (ArtifactError, EXIT_ARTIFACT),
        (FileIOError, EXIT_IO),
        (OptionalDependencyError, EXIT_OPTIONAL_DEPENDENCY),
    ],
)
def test_error_exit_codes(error_type, exit_code):
    error = error_type("message")
    assert error_type.exit_code == exit_code
    assert error.exit_code == exit_code


def test_error_str_includes_hint():
    error = InputError("bad input", hint="check the field")
    assert error.message == "bad input"
    assert error.hint == "check the field"
    assert str(error) == "bad input\nHint: check the field"


def test_error_str_without_hint():
    assert str(UsageError("bad usage")) == "bad usage"
