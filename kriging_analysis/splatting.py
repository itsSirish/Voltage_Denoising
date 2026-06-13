"""Shim: splatgui.py imports `from splatting import ...`, but locally the
reconstruction code lives in splat_and_reconstruct.py. Re-export the names."""
from splat_and_reconstruct import DEFAULT_PARAMS, splat_series, load_params  # noqa: F401
