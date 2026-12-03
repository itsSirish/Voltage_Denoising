"""vrecon — scattered-data reconstruction for accelerated 2-photon voltage imaging.

The microscope does not record an image. It records samples at irregular (y, x) positions
(resonant fast-x scan + EOD vertical dither), so "reconstruction" means turning a scattered
point cloud back into a picture — and the choice of how you do that is the whole question
this package exists to answer.

    vrecon.splatting   lab I/O + the reference Gaussian splat + EOD matched filter
    vrecon.geometry    scan model: raw frame -> scattered samples (py, px, val)
    vrecon.methods     the 6 recon methods + REGISTRY (their default params, in ONE place)
    vrecon.pipeline    run a method over a whole acquisition, in parallel (mean or full movie)
    vrecon.metrics     recon-quality metrics (edge-SNR, bg-noise, banding, ...)
    vrecon.spikes      ROI waveforms + spike/SNR scoring

Typical use:

    from vrecon.pipeline import recon_mean
    means, n = recon_mean("acq.tif", "splat_params.json", ["splat", "adaptive"])

or from the command line:

    reconstruct --method adaptive --raw acq.tif --params splat_params.json --out out/
"""
from . import geometry, methods, metrics, pipeline, spikes, splatting  # noqa: F401
from .methods import ALL, COMPARE, REGISTRY, method_params, recon_one  # noqa: F401
from .pipeline import recon_mean, recon_stack  # noqa: F401

__version__ = "1.0.0"
__all__ = [
    "geometry", "methods", "metrics", "pipeline", "spikes", "splatting",
    "REGISTRY", "COMPARE", "ALL", "method_params", "recon_one",
    "recon_mean", "recon_stack", "__version__",
]
