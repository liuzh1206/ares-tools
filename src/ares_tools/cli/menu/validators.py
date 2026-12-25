"""Menu input validators."""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path

from ares_tools.ares.kpoints import parse_generators, parse_manual_path
from ares_tools.ares.structure_edit import parse_atom_selection, parse_axes
from ares_tools.core.errors import InputError


def _finite_float(value: str, what: str) -> float:
    try:
        number = float(value)
    except ValueError as error:
        raise ValueError(f"{what} must be a number") from error
    if not math.isfinite(number):
        raise ValueError(f"{what} must be finite")
    return number


def _int_triplet(
    what: str,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 3:
            raise ValueError(f"{what} must contain exactly 3 integers")
        numbers: list[int] = []
        for part in parts:
            try:
                number = int(part)
            except ValueError as error:
                raise ValueError(f"{what} must contain only integers") from error
            if minimum is not None and number < minimum:
                raise ValueError(f"{what} values must be >= {minimum}")
            if maximum is not None and number > maximum:
                raise ValueError(f"{what} values must be <= {maximum}")
            numbers.append(number)
        return " ".join(str(number) for number in numbers)

    return validate


def _float_triplet(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 3:
            raise ValueError(f"{what} must contain exactly 3 numbers")
        numbers = [_finite_float(part, what) for part in parts]
        return " ".join(str(number) for number in numbers)

    return validate


def _positive_int(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            number = int(value)
        except ValueError as error:
            raise ValueError(f"{what} must be an integer") from error
        if number < 1:
            raise ValueError(f"{what} must be >= 1")
        return str(number)

    return validate


def _int_at_least(what: str, minimum: int) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            number = int(value)
        except ValueError as error:
            raise ValueError(f"{what} must be an integer") from error
        if number < minimum:
            raise ValueError(f"{what} must be >= {minimum}")
        return str(number)

    return validate


def _int_in_range(what: str, minimum: int, maximum: int) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            number = int(value)
        except ValueError as error:
            raise ValueError(f"{what} must be an integer") from error
        if not minimum <= number <= maximum:
            raise ValueError(f"{what} must be in {minimum}..={maximum}")
        return str(number)

    return validate


def _unit_interval(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            number = float(value)
        except ValueError as error:
            raise ValueError(f"{what} must be a number") from error
        if not 0.0 <= number <= 1.0:
            raise ValueError(f"{what} must be in [0, 1]")
        return str(number)

    return validate


def _positive_float(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        number = _finite_float(value, what)
        if number <= 0:
            raise ValueError(f"{what} must be > 0")
        return str(number)

    return validate


def _nonnegative_float(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        number = _finite_float(value, what)
        if number < 0:
            raise ValueError(f"{what} must be >= 0")
        return str(number)

    return validate


def _validate_file(value: str) -> str:
    if not Path(value).is_file():
        raise ValueError(f"file not found: {value}")
    return value


def _validate_generators(value: str) -> str:
    try:
        parse_generators(value)
    except InputError as error:
        raise ValueError(error.message) from error
    return value


def _validate_manual_path(value: str) -> str:
    try:
        parse_manual_path(value)
    except InputError as error:
        raise ValueError(error.message) from error
    return value


def _int_pair(what: str, *, minimum: int | None = None) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 2:
            raise ValueError(f"{what} must contain exactly 2 integers")
        numbers: list[int] = []
        for part in parts:
            try:
                number = int(part)
            except ValueError as error:
                raise ValueError(f"{what} must contain only integers") from error
            if minimum is not None and number < minimum:
                raise ValueError(f"{what} values must be >= {minimum}")
            numbers.append(number)
        return " ".join(str(number) for number in numbers)

    return validate


def _finite_number(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        return str(_finite_float(value, what))

    return validate


def _float_pair(what: str, *, increasing: bool = False) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 2:
            raise ValueError(f"{what} must contain exactly 2 numbers")
        low = _finite_float(parts[0], what)
        high = _finite_float(parts[1], what)
        if increasing and low >= high:
            raise ValueError(f"{what} lower bound must be less than upper bound")
        return f"{low} {high}"

    return validate


def _window(
    what: str,
    *,
    minimum_count: int,
    strict_order: bool,
    positive_low: bool = False,
) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 3:
            raise ValueError(f"{what} must contain LOW HIGH COUNT")
        low = _finite_float(parts[0], what)
        high = _finite_float(parts[1], what)
        count_value = _finite_float(parts[2], what)
        if not count_value.is_integer():
            raise ValueError(f"{what} COUNT must be an integer")
        count = int(count_value)
        if count < minimum_count:
            raise ValueError(f"{what} COUNT must be >= {minimum_count}")
        if strict_order and low >= high:
            raise ValueError(f"{what} lower bound must be less than upper bound")
        if not strict_order and high < low:
            raise ValueError(f"{what} upper bound must be >= lower bound")
        if positive_low and low <= 0:
            raise ValueError(f"{what} lower bound must be > 0")
        return f"{low} {high} {count}"

    return validate


def _doping_values(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if not parts:
            raise ValueError(f"{what} must contain at least one concentration")
        numbers: list[str] = []
        for part in parts:
            number = _finite_float(part, what)
            if number == 0 or abs(number) > 1.0e23:
                raise ValueError(f"{what} values must be non-zero and at most 1e23 cm^-3")
            numbers.append(str(number))
        return " ".join(numbers)

    return validate


def _entry(value: str, what: str, count: int) -> list[str]:
    parts = [part.strip() for part in value.split(":")]
    if len(parts) != count or any(not part for part in parts):
        raise ValueError(f"{what} must contain {count} non-empty ':'-separated fields")
    return parts


def _validate_magnetization_entry(value: str) -> str:
    _label, raw = _entry(value, "starting magnetization", 2)
    _finite_float(raw, "starting magnetization value")
    return value


def _validate_spin_angle_entry(value: str) -> str:
    _label, angle1, angle2 = _entry(value, "spin angle", 3)
    _finite_float(angle1, "spin angle")
    _finite_float(angle2, "spin angle")
    return value


def _validate_species_entry(value: str) -> str:
    _label, _pseudo = _entry(value, "species entry", 2)
    return value


def _validate_hubbard_entry(value: str) -> str:
    parts = [part.strip() for part in value.split(":")]
    if len(parts) not in (3, 4) or any(not part for part in parts):
        raise ValueError("Hubbard entry must be TARGET:ORBITAL:U[:J]")
    u = float(_finite_float(parts[2], "Hubbard U"))
    j = float(_finite_float(parts[3], "Hubbard J")) if len(parts) == 4 else 0.0
    if u < 0 or j < 0 or j > u:
        raise ValueError("Hubbard U/J must satisfy 0 <= J <= U")
    return value


def _validate_atom_hubbard_entry(value: str) -> str:
    parts = [part.strip() for part in value.split(":")]
    if len(parts) not in (3, 4) or any(not part for part in parts):
        raise ValueError("Hubbard atom entry must be ATOM:ORBITAL:U[:J]")
    target = parts[0]
    if not target.isdigit() or int(target) < 1:
        raise ValueError("Hubbard atom target must be a positive integer")
    return _validate_hubbard_entry(value)


def _validate_axes(value: str) -> str:
    try:
        parse_axes(value)
    except InputError as error:
        raise ValueError(error.message) from error
    return value


def _atom_selector_validator(natoms: int) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            parse_atom_selection(value, natoms)
        except InputError as error:
            raise ValueError(error.message) from error
        return value

    return validate


def _validate_nspin(value: str) -> str:
    if value not in {"1", "2", "4"}:
        raise ValueError("NSPIN must be 1, 2, or 4")
    return value
