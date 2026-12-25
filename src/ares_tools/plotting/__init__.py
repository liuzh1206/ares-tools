"""matplotlib 展示层；只消费已解析的结果数据。"""

from ares_tools.plotting.bands import plot_bands
from ares_tools.plotting.dos import plot_dos
from ares_tools.plotting.epc import (
    plot_alpha2f,
    plot_epc_table,
    plot_phonon_dos,
    plot_phonon_spectrum,
    plot_phonon_thermal,
)
from ares_tools.plotting.optics import plot_optics
from ares_tools.plotting.pao import (
    plot_pao_bands,
    plot_pao_dos,
    plot_pao_eps,
    plot_pao_parameterized,
    plot_pao_table,
)

__all__ = [
    "plot_alpha2f",
    "plot_epc_table",
    "plot_bands",
    "plot_dos",
    "plot_optics",
    "plot_pao_bands",
    "plot_pao_dos",
    "plot_pao_eps",
    "plot_pao_parameterized",
    "plot_pao_table",
    "plot_phonon_dos",
    "plot_phonon_spectrum",
    "plot_phonon_thermal",
]
