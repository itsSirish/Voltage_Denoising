"""Shim: splatgui.py imports `from utils import load_ojami_tiff`.
Re-export it from splat_and_reconstruct.py."""
from splat_and_reconstruct import load_ojami_tiff  # noqa: F401
