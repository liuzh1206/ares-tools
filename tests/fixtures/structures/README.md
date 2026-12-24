# Structure fixtures

These small `ares.cell` files are independently constructed for T03 from the documented
`ares.cell` format. Lengths in the files are Angstrom; the parser converts them to Bohr
internally.

- `valid/direct_with_flags.cell`: comments, blank lines, Direct coordinates, mixed 0/1 and
  F/T movement flags.
- `valid/cartesian_implicit_flags.cell`: Cartesian coordinates, omitted flags on one atom and
  explicit 0/1/F flags on the other.
- `valid/selective_dynamics.cell`: accepted Selective dynamics header with required flags.
- `invalid/*.cell`: negative/three-component scaling, degenerate lattice, duplicate species
  labels, count mismatch, bad movement flag, coordinate mode error, missing atom, extra content,
  and flags required by Selective dynamics.

The files are read-only test inputs; tests never write them. They are not copied from ARES
source code.
