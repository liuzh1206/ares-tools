"""运行和结果读取的薄门面。

这里只绑定运行位置并转发现有的发现、解析和读取函数；不实现新的文件名规则，
也不读写或缓存科学数据。
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from ares_tools.ares.artifacts import (
    ArtifactKind,
    DataSource,
    RunContext,
    inspect_payload,
    inspect_run,
    resolve_data_source,
    resolve_result_root,
)
from ares_tools.core.errors import ArtifactError, InputError
from ares_tools.core.schemas import Dataset
from ares_tools.results.bands import BandData, EigenData
from ares_tools.results.bands import read as read_bands
from ares_tools.results.dos import DosData, PdosData
from ares_tools.results.dos import read_projected as read_pdos
from ares_tools.results.dos import read_total as read_dos
from ares_tools.results.epc import (
    EPC_FIXED_FILES,
    EPC_KIND_ARTIFACTS,
    Alpha2fData,
    EpcTable,
    PhononDosData,
    PhononSpectrumData,
    PhononThermalData,
    read_alpha2f,
    read_phonon_dos,
    read_phonon_spectrum,
    read_phonon_thermal,
)
from ares_tools.results.epc import read_dataset as read_epc_dataset
from ares_tools.results.epc import read_table as read_epc_table
from ares_tools.results.optics import OpticsData
from ares_tools.results.optics import read as read_optics
from ares_tools.results.pao import (
    PAO_KIND_ARTIFACTS,
    PaoEpsData,
    PaoTable,
    parameterized_cond_targets,
    parameterized_linresp_targets,
    read_pao_eps,
)
from ares_tools.results.pao import read_dataset as read_pao_dataset
from ares_tools.results.pao import read_table as read_pao_table

__all__ = ["AresRun", "ResultReader"]


class ResultReader:
    """Read result data from a fixed run location.

    The reader stores only the run location (directory, optional config, prefix,
    and outdir). Each method resolves the requested artifact with the same rules
    as the CLI and reads the data on demand.
    """

    def __init__(
        self,
        directory: str | Path = ".",
        *,
        config: str | Path | None = None,
        prefix: str | None = None,
        outdir: str | None = None,
    ) -> None:
        self.directory = Path(directory)
        self.config = None if config is None else Path(config)
        self.prefix = prefix
        self.outdir = outdir

    def _source(
        self,
        kinds: Sequence[ArtifactKind],
        *,
        file: str | Path | None = None,
        fixed_files: Mapping[ArtifactKind, str] | None = None,
    ) -> DataSource:
        return resolve_data_source(
            self.directory,
            config=self.config,
            prefix=self.prefix,
            outdir=self.outdir,
            file=file,
            kinds=kinds,
            fixed_files=fixed_files,
        )

    @staticmethod
    def _pao_artifact(kind: str) -> str:
        try:
            return PAO_KIND_ARTIFACTS[kind]
        except KeyError as error:
            supported = ", ".join(PAO_KIND_ARTIFACTS)
            raise InputError(
                f"unsupported PAO result kind: {kind!r}",
                hint=f"choose one of: {supported}",
            ) from error

    @staticmethod
    def _epc_artifact(kind: str) -> str:
        try:
            return EPC_KIND_ARTIFACTS[kind]
        except KeyError as error:
            supported = ", ".join(EPC_KIND_ARTIFACTS)
            raise InputError(
                f"unsupported EPC result kind: {kind!r}",
                hint=f"choose one of: {supported}",
            ) from error

    def _epc_source(
        self,
        kind: str,
        *,
        file: str | Path | None = None,
    ) -> DataSource:
        artifact = self._epc_artifact(kind)
        return self._source(
            (artifact,),
            file=file,
            fixed_files={artifact: EPC_FIXED_FILES[artifact]},
        )

    def bands(self, *, file: str | Path | None = None) -> BandData | EigenData:
        """Read the run's band or eigenvalue table."""

        return read_bands(self._source(("bands", "eigen"), file=file).artifact)

    def dos(self, *, file: str | Path | None = None) -> DosData:
        """Read the run's total DOS table."""

        return read_dos(self._source(("dos",), file=file).artifact)

    def pdos(self, *, file: str | Path | None = None) -> PdosData:
        """Read the run's projected DOS table."""

        return read_pdos(self._source(("pdos",), file=file).artifact)

    def optics(self, *, file: str | Path | None = None) -> OpticsData:
        """Read the run's native optics table."""

        return read_optics(self._source(("optics",), file=file).artifact)

    def pao(self, kind: str, *, file: str | Path | None = None) -> Dataset:
        """Read one PAO result as a neutral Dataset."""

        artifact = self._pao_artifact(kind)
        return read_pao_dataset(self._source((artifact,), file=file).artifact)

    def pao_eps(self, *, file: str | Path | None = None) -> PaoEpsData:
        """Read the PAO dielectric result as its typed data model."""

        artifact = PAO_KIND_ARTIFACTS["eps"]
        return read_pao_eps(self._source((artifact,), file=file).artifact)

    def pao_table(self, kind: str, *, file: str | Path | None = None) -> PaoTable:
        """Read one PAO result as a generic table."""

        artifact = self._pao_artifact(kind)
        return read_pao_table(self._source((artifact,), file=file).artifact)

    def pao_series(
        self,
        kind: str,
        *,
        component: str = "all",
        spin: int | None = None,
        label: str | None = None,
    ) -> list[tuple[str, Dataset]]:
        """Read the input-selected PAO cond/linresp series."""

        if kind not in {"cond", "linresp"}:
            raise InputError(
                f"unsupported PAO parameterized kind: {kind!r}",
                hint="choose cond or linresp",
            )
        root = resolve_result_root(
            self.directory,
            config=self.config,
            prefix=self.prefix,
            outdir=self.outdir,
        )
        if root.config is None or root.document is None:
            raise InputError(
                f"PAO kind {kind!r} requires an input configuration",
                hint="pass a directory with ares.toml or config=FILE",
            )
        if kind == "cond":
            targets = parameterized_cond_targets(
                root.document,
                prefix=root.prefix,
                outdir=root.outdir,
                component=component,
                spin=spin,
            )
        else:
            targets = parameterized_linresp_targets(
                root.document,
                prefix=root.prefix,
                outdir=root.outdir,
                label=label,
            )
        missing = [path for _label, path in targets if not path.is_file()]
        if missing:
            raise ArtifactError(
                f"input requests PAO {kind} outputs that are missing: "
                + ", ".join(str(path) for path in missing),
                hint="rerun ares-pao or use pao(..., file=...) for one table",
            )
        return [(target_label, read_pao_dataset(path)) for target_label, path in targets]

    def epc(self, kind: str, *, file: str | Path | None = None) -> Dataset:
        """Read one ARES-EPC result as a neutral Dataset."""

        source = self._epc_source(kind, file=file)
        return read_epc_dataset(source.artifact)

    def epc_table(self, kind: str, *, file: str | Path | None = None) -> EpcTable:
        """Read one ARES-EPC result as a generic table."""

        source = self._epc_source(kind, file=file)
        return read_epc_table(source.artifact)

    def phonon_spectrum(self, *, file: str | Path | None = None) -> PhononSpectrumData:
        """Read the EPC phonon spectrum."""

        return read_phonon_spectrum(self._epc_source("phonon-spectrum", file=file).artifact)

    def phonon_dos(self, *, file: str | Path | None = None) -> PhononDosData:
        """Read the EPC phonon DOS."""

        return read_phonon_dos(self._epc_source("phonon-dos", file=file).artifact)

    def phonon_thermal(self, *, file: str | Path | None = None) -> PhononThermalData:
        """Read the EPC phonon thermal data."""

        return read_phonon_thermal(self._epc_source("phonon-thermal", file=file).artifact)

    def alpha2f(self, *, file: str | Path | None = None) -> Alpha2fData:
        """Read the EPC alpha2F data."""

        return read_alpha2f(self._epc_source("alpha2f", file=file).artifact)


class AresRun:
    """Convenience facade for one ARES run directory."""

    def __init__(
        self,
        directory: str | Path = ".",
        *,
        config: str | Path | None = None,
        prefix: str | None = None,
        outdir: str | None = None,
    ) -> None:
        self.directory = Path(directory)
        self.config = None if config is None else Path(config)
        self.prefix = prefix
        self.outdir = outdir

    @property
    def results(self) -> ResultReader:
        """A result reader bound to this run location."""

        return ResultReader(
            self.directory,
            config=self.config,
            prefix=self.prefix,
            outdir=self.outdir,
        )

    def inspect(self) -> RunContext:
        """Inspect the run directory and its declared artifacts."""

        return inspect_run(
            self.directory,
            config=self.config,
            prefix=self.prefix,
            outdir=self.outdir,
        )

    def inspect_payload(self) -> dict[str, object]:
        """Return the same JSON document used by ``inspect --json``."""

        return inspect_payload(self.inspect())
