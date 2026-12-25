"""matplotlib 展示层；只消费已解析的结果数据。"""

from ares_tools.plotting.bands import plot_bands
from ares_tools.plotting.dos import plot_dos
from ares_tools.plotting.optics import plot_optics

__all__ = ["plot_bands", "plot_dos", "plot_optics"]
