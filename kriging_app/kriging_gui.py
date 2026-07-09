"""kriging_gui.py — PORTABLE live kriging tuner (PyQt6 + pyqtgraph).

Runs on any desktop: loads the small bundles shipped in ./data (made on the cluster
with make_bundles.py), then computes kriging LIVE on the mean sample cloud — any
continuous param value, no fixed grid. Tab 1 = spatial recon (splatting reference vs
RBF / Ordinary Kriging). Tab 2 = temporal preprocessing (notch/high-pass/de-cardio/
motion) on the shipped preview window.

Run:
    pip install -r requirements.txt
    python kriging_gui.py
"""
import os, sys, glob, traceback
import numpy as np
import scipy.ndimage as ndi
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtGui, QtWidgets

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import krig_backend as B
from krig_backend import Cloud, sharpness

# ROI-waveform / spike-SNR tab is a cluster-side feature (needs extracted.pkl + recon tifs
# in the repo-root data/). Imported optionally so the portable desktop build still runs.
try:
    import roi_snr as RS
except Exception:
    RS = None
REPO_DATA = os.path.join(os.path.dirname(HERE), "data")
SNR_COL = {"splat": (150, 150, 150), "kriging": (50, 120, 230),
           "idw": (40, 170, 80), "nearest": (230, 120, 40)}

DATA_DIR = os.path.join(HERE, "data")
RBF_KERNELS = ["thin_plate_spline", "gaussian", "multiquadric", "linear", "cubic", "quintic"]
SCALE_FREE = {"thin_plate_spline", "cubic", "linear", "quintic"}   # ignore epsilon
OK_MODELS = ["gaussian", "exponential", "spherical", "linear"]
FR = 440.0

BTN_READY = ("QPushButton{background:rgb(33,102,204);color:white;border-radius:6px;"
             "padding:9px;font-weight:bold;} QPushButton:disabled{background:rgb(150,150,150);}")
BTN_STALE = ("QPushButton{background:rgb(214,140,0);color:white;border-radius:6px;"
             "padding:9px;font-weight:bold;}")


def _dspin(lo, hi, val, dec=3, step=0.05, w=120):
    s = QtWidgets.QDoubleSpinBox(); s.setRange(lo, hi); s.setDecimals(dec)
    s.setSingleStep(step); s.setValue(val); s.setMaximumWidth(w); return s


def _ispin(lo, hi, val, w=120):
    s = QtWidgets.QSpinBox(); s.setRange(lo, hi); s.setValue(val); s.setMaximumWidth(w); return s


Signal = getattr(QtCore, "Signal", None) or QtCore.pyqtSignal


# Colormap for every image panel. Default is a blue→red map ('turbo') per user request;
# switchable live via the View toolbar dropdown. Built from matplotlib so any cmap name works.
CMAP_NAME = "turbo"


def _lut(name=None):
    """256-row uint8 LUT for a matplotlib colormap name (None -> current CMAP_NAME)."""
    name = name or CMAP_NAME
    try:
        import matplotlib
        try:
            cmap = matplotlib.colormaps[name]
        except Exception:
            import matplotlib.pyplot as _plt
            cmap = _plt.get_cmap(name)
        return (np.asarray(cmap(np.linspace(0.0, 1.0, 256)))[:, :3] * 255).astype(np.ubyte)
    except Exception:
        return None


class SmoothImageItem(pg.ImageItem):
    """ImageItem that (a) BILINEARLY interpolates when zoomed in (vs pyqtgraph's default
    nearest-neighbour hard pixels) and (b) uses a shared, switchable colormap (default
    blue→red 'turbo'). Every instance is registered so one dropdown restyles all panels."""
    _instances = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        SmoothImageItem._instances.append(self)
        lut = _lut()
        if lut is not None:
            self.setLookupTable(lut)

    def paint(self, painter, *args):
        painter.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform, True)
        super().paint(painter, *args)

    @classmethod
    def set_colormap(cls, name):
        """Re-LUT every live image panel to the named colormap (drops dead C++ items)."""
        global CMAP_NAME
        CMAP_NAME = name
        lut = _lut(name)
        if lut is None:
            return
        for it in list(cls._instances):
            try:
                it.setLookupTable(lut)
                it.update()
            except (RuntimeError, ReferenceError):
                cls._instances.remove(it)


class LabeledSlider(QtWidgets.QWidget):
    """Horizontal slider over a float range with a live value label. Drag to explore;
    emits valueChanged(float). .value()/.setValue() behave like a spinbox."""
    valueChanged = Signal(float)

    def __init__(self, lo, hi, val, dec=2, steps=1000):
        super().__init__()
        self.lo, self.hi, self.steps, self.dec = float(lo), float(hi), int(steps), dec
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(6)
        self.s = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.s.setRange(0, self.steps); self.s.setMinimumWidth(130)
        self.lab = QtWidgets.QLabel(); self.lab.setMinimumWidth(46)
        lay.addWidget(self.s, 1); lay.addWidget(self.lab, 0)
        self.s.valueChanged.connect(self._on)
        self.setValue(val)

    def _to_float(self, i):
        return self.lo + (self.hi - self.lo) * i / self.steps

    def _to_int(self, v):
        return int(round((float(v) - self.lo) / (self.hi - self.lo) * self.steps))

    def _on(self, i):
        v = self._to_float(i); self.lab.setText(f"{v:.{self.dec}f}"); self.valueChanged.emit(v)

    def value(self):
        return self._to_float(self.s.value())

    def setValue(self, v):
        self.s.blockSignals(True); self.s.setValue(max(0, min(self.steps, self._to_int(v))))
        self.s.blockSignals(False); self.lab.setText(f"{self.value():.{self.dec}f}")


def discover_bundles():
    out = []
    for p in sorted(glob.glob(os.path.join(DATA_DIR, "bundle_*.npz"))):
        out.append((os.path.basename(p)[len("bundle_"):-4], p))
    return out


def apply_image(item, arr, lo=None, hi=None):
    """setImage with NaN/inf scrubbed and NON-degenerate contrast levels. Building a QImage
    from NaN levels or hi<=lo is a macOS Cocoa crash vector (EXC_BREAKPOINT in the Qt paint
    layer), so every image update goes through here. `arr` is already display-oriented
    (transposed for pyqtgraph's col-major)."""
    a = np.nan_to_num(np.asarray(arr, np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    if lo is None or hi is None or not (np.isfinite(lo) and np.isfinite(hi)) or hi <= lo:
        lo = float(a.min())
        hi = float(a.max())
        if hi <= lo:
            hi = lo + 1.0
    item.setImage(a, levels=(float(lo), float(hi)))


class _PerFrameWorker(QtCore.QThread):
    """Runs the heavy per-frame reconstruction OFF the GUI thread. Progress is delivered as a
    SIGNAL (auto-queued to the main thread) instead of calling QApplication.processEvents()
    inside the compute loop — that in-loop pumping re-entered Qt's Cocoa paint from within a
    still-running slot and was the macOS SIGTRAP. The worker touches NO Qt widgets/images; the
    main thread does all drawing in the done/failed slots."""
    progress = Signal(int, int)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, cloud, which, nframes, kw, blur, parent=None):
        super().__init__(parent)
        self._cloud, self._which, self._n = cloud, which, int(nframes)
        self._kw, self._blur = kw, float(blur)
        self._last = -1

    def run(self):
        try:
            def prog(i, n):
                step = max(1, n // 100)                 # throttle: ~100 signals per render
                if i == n or i - self._last >= step:
                    self._last = i
                    self.progress.emit(i, n)
            img = self._cloud.perframe_from_raw(self._which, nframes=self._n,
                                                progress=prog, **self._kw)
            if self._blur > 0:
                img = ndi.gaussian_filter(img.astype(np.float32), self._blur)
            self.done.emit(np.ascontiguousarray(img, dtype=np.float32))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class _RoiSeriesWorker(QtCore.QThread):
    """Reconstruct ONE ROI's pixels from the raw over a frame window with the current
    method+params (Cloud.roi_series), reduce to the ROI spike band, all OFF the GUI thread.
    Emits the finished band — the Spikes & SNR tab then shows the tuned-config waveform."""
    progress = Signal(int, int)
    done = Signal(object, object, str, int)         # band, x(frames), label, roi
    failed = Signal(str)

    def __init__(self, cloud, which, kw, query, rw, bw, w0, w1, roi, label, parent=None):
        super().__init__(parent)
        self._a = (cloud, which, kw, query, rw, bw, int(w0), int(w1), int(roi), label)
        self._last = -1

    def run(self):
        cloud, which, kw, query, rw, bw, w0, w1, roi, label = self._a
        try:
            def prog(i, n):
                if i == n or i - self._last >= max(1, n // 100):
                    self._last = i
                    self.progress.emit(i, n)
            sub = cloud.roi_series(which, query, w0, w1, progress=prog, **kw)   # (Npix, F)
            trace = rw @ sub - bw @ sub
            band = RS.band_1d(trace) if RS is not None else (trace - np.median(trace))
            x = np.arange(w0, w0 + len(band))
            self.done.emit(np.ascontiguousarray(band, np.float32),
                           np.ascontiguousarray(x), label, roi)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class _PreprocWorker(QtCore.QThread):
    """Reconstruct the TUNED recon per-frame from raw over a window (Cloud.recon_stack), apply
    the temporal preprocessing to that stack, and reduce to the final recon MEAN + spike-window
    MIP (before vs after) + global trace/PSD — all OFF the GUI thread. Emits a results dict so
    the preprocessing tab shows the actual tuned-recon output, cleaned (not the splat preview)."""
    progress = Signal(int, int)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, cloud, which, kw, w0, w1, pp, parent=None):
        super().__init__(parent)
        self._a = (cloud, which, kw, int(w0), int(w1), pp)
        self._last = -1

    def run(self):
        cloud, which, kw, w0, w1, pp = self._a
        try:
            def prog(i, n):
                if i == n or i - self._last >= max(1, n // 100):
                    self._last = i
                    self.progress.emit(i, n)
            stk = cloud.recon_stack(which, w0, w1, progress=prog, **kw)      # (F, fy, fx)
            after, info = B.preprocess(stk.copy(), fr=FR, **pp)
            # spike window from the BEFORE stack; MIP BOTH stacks over the SAME frames (each with
            # its own baseline, since high-pass shifts the DC) so before/after are comparable.
            dF = stk - np.median(stk, axis=0)
            g = ndi.gaussian_filter1d(dF.reshape(len(stk), -1).mean(1), 2.0)
            ts = int(np.argmax(g)); h = 8
            a0, a1 = max(0, ts - h), min(len(stk), ts + h + 1)

            def mip(s):
                d = ndi.gaussian_filter1d((s - np.median(s, axis=0))[a0:a1], 1.0, axis=0)
                return d.max(0)
            g0 = stk.reshape(len(stk), -1).mean(1)
            g1 = after.reshape(len(after), -1).mean(1)
            f0, P0 = B.psd(g0, FR); f1, P1 = B.psd(g1, FR)
            mb, ma = stk.mean(0), after.mean(0)
            mean_chg = 100 * float(np.median(np.abs(mb - ma)) / (mb.max() - mb.min() + 1e-9))
            self.done.emit(dict(mean_b=mb, mean_a=ma, mip_b=mip(stk), mip_a=mip(after),
                                g0=g0, g1=g1, f0=f0, P0=P0, f1=f1, P1=P1,
                                spike=(a0 + w0, a1 + w0), info=info, mean_chg=mean_chg, N=len(stk)))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class KrigGui(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kriging Reconstruction Tuner (portable)")
        self.resize(1500, 820)
        self.cloud = None
        self._build_ui()
        self._build_colormap_toolbar()

    def _build_colormap_toolbar(self):
        tb = self.addToolBar("View")
        tb.addWidget(QtWidgets.QLabel(" colormap: "))
        self.cmap_combo = QtWidgets.QComboBox()
        self.cmap_combo.addItems(["turbo", "jet", "coolwarm", "bwr", "magma", "viridis", "gray"])
        self.cmap_combo.setCurrentText(CMAP_NAME)
        self.cmap_combo.setToolTip("Colormap for all recon / preproc / MIP image panels.")
        self.cmap_combo.currentTextChanged.connect(SmoothImageItem.set_colormap)
        tb.addWidget(self.cmap_combo)

    # ----------------------------------------------------------------- UI ----
    def _build_ui(self):
        splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.setCentralWidget(splitter)
        left = QtWidgets.QWidget(); L = QtWidgets.QVBoxLayout(left); L.setContentsMargins(8, 8, 8, 8)

        gdata = QtWidgets.QGroupBox("Data")
        fdata = QtWidgets.QFormLayout(gdata)
        # --- load your own raw .tif (splatgui-style) ---
        self.raw_edit = QtWidgets.QLineEdit(); self.raw_edit.setPlaceholderText("raw ScanImage .tif")
        self.raw_edit.setReadOnly(True)
        self.btn_browse = QtWidgets.QPushButton("Browse…"); self.btn_browse.clicked.connect(self._browse_raw)
        raw_row = QtWidgets.QWidget(); rl = QtWidgets.QHBoxLayout(raw_row); rl.setContentsMargins(0, 0, 0, 0)
        rl.addWidget(self.raw_edit, 1); rl.addWidget(self.btn_browse, 0)
        self.params_edit = QtWidgets.QLineEdit(); self.params_edit.setPlaceholderText("splat_params.json (auto-found)")
        self.btn_pbrowse = QtWidgets.QPushButton("…"); self.btn_pbrowse.setMaximumWidth(30)
        self.btn_pbrowse.clicked.connect(self._browse_params)
        prow = QtWidgets.QWidget(); pl = QtWidgets.QHBoxLayout(prow); pl.setContentsMargins(0, 0, 0, 0)
        pl.addWidget(self.params_edit, 1); pl.addWidget(self.btn_pbrowse, 0)
        self.navg_spin = _ispin(20, 2640, 1000, w=90)
        self.win_spin = _ispin(64, 2640, 660, w=90)
        navg_tip = ("Frames averaged into the recon sample VALUES (Avg frames). This is what "
                    "makes the kriged image clean vs grainy: ~1000+ matches the full-stack mean "
                    "projection; ~200 is visibly grainy; <100 is noisy. More = cleaner but slower "
                    "to load. Applies ONLY to 'Load raw .tif' — click that button to apply. "
                    "Example bundles are precomputed, so this is ignored for them.")
        win_tip = ("Preview-window length for the Preprocessing tab only (does NOT affect the "
                   "recon/kriging image). Applies ONLY to 'Load raw .tif'.")
        self.navg_spin.setToolTip(navg_tip); self.win_spin.setToolTip(win_tip)
        self.navg_spin.setEnabled(False); self.win_spin.setEnabled(False)  # enabled once a raw tif is chosen
        self.raw_edit.textChanged.connect(
            lambda t: (self.navg_spin.setEnabled(bool(t)), self.win_spin.setEnabled(bool(t))))
        self.btn_load_raw = QtWidgets.QPushButton("Load raw .tif")
        self.btn_load_raw.setStyleSheet("QPushButton{background:rgb(46,125,50);color:white;"
                                        "border-radius:6px;padding:6px;}")
        self.btn_load_raw.clicked.connect(self._load_raw)
        fdata.addRow("Raw tif", raw_row)
        fdata.addRow("Params", prow)
        fdata.addRow("Avg frames (raw only)", self.navg_spin)
        fdata.addRow("Preview win (raw only)", self.win_spin)
        fdata.addRow(self.btn_load_raw)
        # --- or a shipped example bundle ---
        self.bundle_combo = QtWidgets.QComboBox()
        for label, path in discover_bundles():
            self.bundle_combo.addItem(label, path)
        self.btn_load = QtWidgets.QPushButton("Load example bundle")
        self.btn_load.clicked.connect(self._load_clicked)
        if self.bundle_combo.count():
            fdata.addRow(QtWidgets.QLabel("— or shipped example —"))
            fdata.addRow("Bundle", self.bundle_combo)
            fdata.addRow(self.btn_load)
        L.addWidget(gdata)

        gmeth = QtWidgets.QGroupBox("Kriging method (right panel)")
        fmeth = QtWidgets.QFormLayout(gmeth)
        self.method_combo = QtWidgets.QComboBox()
        self.method_combo.addItems(["RBF kriging (fast)", "Local Ordinary Kriging (variogram)",
                                    "IDW (inverse distance)", "Nearest (Voronoi)"])
        self.method_combo.currentIndexChanged.connect(self._method_changed)
        fmeth.addRow("Method", self.method_combo)
        L.addWidget(gmeth)

        self.grbf = QtWidgets.QGroupBox("RBF kriging params")
        frbf = QtWidgets.QFormLayout(self.grbf)
        self.rbf_kernel = QtWidgets.QComboBox(); self.rbf_kernel.addItems(RBF_KERNELS)
        # gaussian eps=1.78 is the lab "trained-pipeline kriging" (recon_mean_methods'
        # krige_g) — a WIDE smoothing kernel = the smooth reference look. thin_plate_spline
        # interpolates exactly through every scattered sample → grainy/blocky where the
        # cloud is sparse (that was the long-standing "blocky GUI" bug).
        self.rbf_kernel.setCurrentText("gaussian")
        self.rbf_eps = LabeledSlider(0.05, 20.0, 1.78, dec=2)
        self.rbf_smooth = LabeledSlider(0.0, 50.0, 1.0, dec=2)
        self.rbf_k = _ispin(4, 24, 16)
        self.rbf_kernel.setToolTip("Kernel = the weight-vs-distance shape.\n"
            "thin_plate_spline / cubic / linear / quintic are SCALE-FREE (ignore epsilon);\n"
            "gaussian / multiquadric use epsilon as their length-scale.")
        self.rbf_eps.setToolTip("Epsilon = length-scale of the kernel (≈ the variogram RANGE).\n"
            "Bigger = narrower bumps = sharper/noisier. Only affects gaussian / multiquadric.")
        self.rbf_smooth.setToolTip("Smoothing = the kriging NUGGET.\n"
            "0 = interpolate exactly through the samples (grainy);\n"
            "larger = denoise / smooth. This is the sharp↔smooth dial.")
        self.rbf_k.setToolTip("Number of nearest samples used to solve each pixel "
            "(local neighbourhood). Lower = more local, higher = smoother.")
        self.lbl_eps = QtWidgets.QLabel("epsilon (length)")
        frbf.addRow("kernel", self.rbf_kernel); frbf.addRow(self.lbl_eps, self.rbf_eps)
        frbf.addRow("smoothing (nugget)", self.rbf_smooth); frbf.addRow("neighbors k", self.rbf_k)
        self.rbf_kernel.currentIndexChanged.connect(self._update_eps_enabled)
        L.addWidget(self.grbf)

        self.gok = QtWidgets.QGroupBox("Ordinary Kriging params")
        fok = QtWidgets.QFormLayout(self.gok)
        self.ok_model = QtWidgets.QComboBox(); self.ok_model.addItems(OK_MODELS)
        self.ok_nugget = LabeledSlider(0.0, 1.0, 0.30, dec=3)
        self.ok_sill = LabeledSlider(0.1, 5.0, 1.0, dec=2)
        self.ok_range = LabeledSlider(0.3, 40.0, 4.5, dec=2)
        self.ok_k = _ispin(4, 24, 12)
        self.ok_model.setToolTip("Variogram MODEL = how the correlation falls off with "
            "distance (gaussian smoothest, exponential rougher, spherical bounded).")
        self.ok_nugget.setToolTip("Nugget as a FRACTION of the sill = measurement noise.\n"
            "0 = exact interpolation; higher = more denoising.")
        self.ok_sill.setToolTip("Sill = total variance, as a multiple of the sample variance.\n"
            "Scales the whole variogram; 1.0 = use the data variance as-is.")
        self.ok_range.setToolTip("Range (px) = correlation length. Beyond it, samples are "
            "treated as ~uncorrelated. Bigger = smoother, more far-reaching weights.")
        self.ok_k.setToolTip("Number of nearest samples used to solve each pixel.")
        fok.addRow("variogram", self.ok_model); fok.addRow("nugget (frac of sill)", self.ok_nugget)
        fok.addRow("sill (×variance)", self.ok_sill)
        fok.addRow("range (px)", self.ok_range); fok.addRow("neighbors k", self.ok_k)
        L.addWidget(self.gok)

        self.gidw = QtWidgets.QGroupBox("IDW params")
        fidw = QtWidgets.QFormLayout(self.gidw)
        self.idw_power = LabeledSlider(0.5, 6.0, 2.0, dec=2)
        self.idw_k = _ispin(2, 24, 8)
        self.idw_power.setToolTip("Distance power p: weight = 1/dist^p over the k nearest "
            "samples.\nHigher p = more local / sharper (near samples dominate); lower = smoother.")
        self.idw_k.setToolTip("Number of nearest samples averaged per pixel.")
        fidw.addRow("power p", self.idw_power); fidw.addRow("neighbors k", self.idw_k)
        L.addWidget(self.gidw)

        self.gnear = QtWidgets.QGroupBox("Nearest params")
        fnear = QtWidgets.QFormLayout(self.gnear)
        _nl = QtWidgets.QLabel("k=1 Voronoi — no parameters.\nSharpest, noisiest recon.")
        _nl.setWordWrap(True); fnear.addRow(_nl)
        L.addWidget(self.gnear)

        # --- smoothness: a gaussian post-blur that de-grains/de-blocks the single-cloud
        #     recon the same way splat's gaussian spread does — cheap, checkerboard-free
        #     (per-frame ANCHOR averaging left medium-scale blocks; a blur does not) ---
        sm_row = QtWidgets.QWidget(); sml = QtWidgets.QHBoxLayout(sm_row)
        sml.setContentsMargins(0, 0, 0, 0)
        self.smooth_px = LabeledSlider(0.0, 3.0, 1.0, dec=2)
        self.smooth_px.setToolTip(
            "Gaussian post-blur (px) applied to the recon — mimics the splatting gaussian "
            "spread that makes the SPLAT reference smooth.\n"
            "0 = raw single mean cloud (grainy/blocky); ~1.0 = smooth, de-grained, cells "
            "clear; higher = softer. This is the cheap, checkerboard-free de-blocker "
            "(unlike per-frame anchor averaging, which left medium-scale blocks).")
        self.smooth_px.valueChanged.connect(self._mark_stale)
        sml.addWidget(QtWidgets.QLabel("smooth (blur px)")); sml.addWidget(self.smooth_px, 1)
        L.addWidget(sm_row)

        # --- preview frames: 1 = instant single cloud + blur; >1 = de-BLOCKED per-frame ---
        #     (the single mean cloud sits at one EOD phase → Voronoi blockiness; reconstructing
        #     several frames from their OWN positions and averaging washes it out. The >1 path
        #     runs on the background worker thread — the old in-loop processEvents version of this
        #     control was the macOS SIGTRAP, so it now never pumps Qt's paint from the solve.)
        pf_row = QtWidgets.QWidget(); pfl = QtWidgets.QHBoxLayout(pf_row); pfl.setContentsMargins(0, 0, 0, 0)
        self.preview_frames = _ispin(1, 2200, 1, w=70)
        self.preview_frames.setToolTip(
            "Frames the live Recompute reconstructs.\n"
            "1 = instant single mean cloud + the blur above.\n"
            ">1 = de-BLOCKED per-frame preview: reconstruct that many raw frames from their OWN "
            "EOD positions and AVERAGE them → washes out the single-EOD-phase Voronoi blockiness "
            "(especially for IDW / Nearest). Runs on a background thread (no freeze, no crash); "
            "~30–70 ms/frame for IDW/Nearest, ~1 s/frame for RBF, so 12–48 is a good quick "
            "de-block. Needs a raw .tif load — bundles fall back to single + blur.")
        self.preview_frames.valueChanged.connect(self._mark_stale)
        pfl.addWidget(QtWidgets.QLabel("preview frames")); pfl.addWidget(self.preview_frames); pfl.addStretch(1)
        L.addWidget(pf_row)

        # --- MANUAL recompute (no laggy auto-update) ---
        self.btn_recompute = QtWidgets.QPushButton("↻  Recompute")
        self.btn_recompute.setStyleSheet(BTN_READY)
        self.btn_recompute.clicked.connect(self._recompute)
        L.addWidget(self.btn_recompute)
        # --- smooth per-frame render (on-demand; matches the MIP mean images) ---
        self.btn_final = QtWidgets.QPushButton("✨  Final render (smooth, per-frame from raw)")
        self.btn_final.setStyleSheet(
            "QPushButton{background:rgb(120,60,180);color:white;border-radius:6px;"
            "padding:9px;font-weight:bold;} QPushButton:disabled{background:rgb(150,150,150);}")
        self.btn_final.setToolTip(
            "Reference-quality render: reconstructs EACH of 'Final render frames' raw frames "
            "from its own sample positions AND values (with the current method + params), then "
            "averages the images — the live single cloud is grainy because its positions sit at "
            "one EOD phase; averaging frames washes that out → the smooth mean the MIP figures "
            "show. Works for both RBF and Ordinary Kriging. Slow (several solves) so it's "
            "on-demand, not live. Needs a raw .tif load — greyed out for example bundles.")
        self.btn_final.clicked.connect(self._final_render)
        self.btn_final.setEnabled(False)
        L.addWidget(self.btn_final)
        # how many raw frames the smooth per-frame render reconstructs and averages
        fs_row = QtWidgets.QWidget(); fsl = QtWidgets.QHBoxLayout(fs_row); fsl.setContentsMargins(0, 0, 0, 0)
        self.final_frames = _ispin(8, 2200, 100, w=70)
        self.final_frames.setToolTip(
            "How many raw frames the smooth 'Final render' reconstructs and averages. Each frame "
            "is kriged from its OWN sample positions AND values, then the images are averaged — "
            "the reference recipe (identical to the standalone recon scripts). More frames = "
            "cleaner but slower (~0.3-2 s/frame depending on method). 100 matches the reference; "
            "at matched frames it looks the same as the instant single-cloud Recompute, so this "
            "button is mainly for exact-recipe parity. Needs a raw .tif load (bundles have none). "
            "Works for ALL 4 methods now — for IDW/Nearest (sharp, so grainier) it removes the "
            "single-EOD-phase Voronoi BLOCKINESS; those solvers are cheap (~30–70 ms/frame vs RBF "
            "~1 s), so push frames to 500–1000 for a clean de-blocked result.")
        fsl.addWidget(QtWidgets.QLabel("Final render frames")); fsl.addWidget(self.final_frames); fsl.addStretch(1)
        L.addWidget(fs_row)
        self.lbl_status = QtWidgets.QLabel("Load an acquisition, then click Recompute.")
        self.lbl_status.setWordWrap(True)
        L.addWidget(self.lbl_status)

        gdisp = QtWidgets.QGroupBox("Display")
        fdisp = QtWidgets.QFormLayout(gdisp)
        self.clip_lo = _dspin(0.0, 49.0, 1.0, dec=1, step=0.5)
        self.clip_hi = _dspin(51.0, 100.0, 99.5, dec=1, step=0.5)
        self.show_diff = QtWidgets.QCheckBox("right = kriging − splat")
        for w in (self.clip_lo, self.clip_hi):
            w.valueChanged.connect(self._refresh_levels)
        self.show_diff.stateChanged.connect(self._redraw)
        fdisp.addRow("clip low %", self.clip_lo); fdisp.addRow("clip high %", self.clip_hi)
        fdisp.addRow(self.show_diff)
        L.addWidget(gdisp)

        self.lbl_info = QtWidgets.QLabel("Pick an acquisition and Load.")
        self.lbl_info.setWordWrap(True); L.addWidget(self.lbl_info)
        self.btn_save = QtWidgets.QPushButton("Save current kriging recon (TIFF)")
        self.btn_save.clicked.connect(self._save_clicked); L.addWidget(self.btn_save)
        L.addStretch(1)
        splitter.addWidget(left)

        # right: tabs
        self.tabs = QtWidgets.QTabWidget()
        tab1 = QtWidgets.QWidget(); T1 = QtWidgets.QVBoxLayout(tab1); T1.setContentsMargins(0, 0, 0, 0)
        glw = pg.GraphicsLayoutWidget()
        self.vb_splat = glw.addViewBox(row=0, col=0, lockAspect=True)
        self.vb_krig = glw.addViewBox(row=0, col=1, lockAspect=True)
        self.vb_splat.invertY(True); self.vb_krig.invertY(True)   # row 0 at top (image convention)
        self.img_splat = SmoothImageItem(); self.vb_splat.addItem(self.img_splat)
        self.img_krig = SmoothImageItem(); self.vb_krig.addItem(self.img_krig)
        self.vb_krig.setXLink(self.vb_splat); self.vb_krig.setYLink(self.vb_splat)
        glw.addLabel("SPLATTING (reference — bars)", row=1, col=0)
        self.lbl_krig_title = glw.addLabel("KRIGING", row=1, col=1)
        T1.addWidget(glw)
        self.tabs.addTab(tab1, "Spatial recon (kriging)")
        self.tabs.addTab(self._build_preproc_tab(), "Preprocessing (temporal)")
        self.tabs.addTab(self._build_snr_tab(), "Spikes & SNR (ROI)")
        self.tabs.addTab(self._build_compare_tab(), "Compare methods (MIP)")
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(0, 0); splitter.setStretchFactor(1, 1)
        splitter.setSizes([360, 1140])

        for w in (self.rbf_kernel, self.ok_model):
            w.currentIndexChanged.connect(self._mark_stale)
        for w in (self.rbf_eps, self.rbf_smooth, self.rbf_k,
                  self.ok_nugget, self.ok_sill, self.ok_range, self.ok_k,
                  self.idw_power, self.idw_k):
            w.valueChanged.connect(self._mark_stale)
        self._update_eps_enabled()
        self._method_changed()

    # ----------------------------------------------------------- handlers ----
    def _update_eps_enabled(self, *a):
        on = self.rbf_kernel.currentText() not in SCALE_FREE
        self.rbf_eps.setEnabled(on)
        self.lbl_eps.setText("epsilon (length)" if on else "epsilon (n/a for this kernel)")

    def _method_changed(self):
        i = self.method_combo.currentIndex()
        self.grbf.setVisible(i == 0); self.gok.setVisible(i == 1)
        self.gidw.setVisible(i == 2); self.gnear.setVisible(i == 3)
        self.lbl_krig_title.setText(["RBF KRIGING", "ORDINARY KRIGING", "IDW", "NEAREST"][i])
        # the smooth per-frame 'Final render' works for all four methods (needs a raw load)
        if hasattr(self, "btn_final"):
            self.btn_final.setEnabled(bool(self.cloud) and self.cloud.has_raw())
        self._mark_stale()

    def _browse_raw(self):
        p, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Select raw ScanImage .tif",
                                                     "", "TIFF (*.tif *.tiff)")
        if not p:
            return
        self.raw_edit.setText(p)
        # auto-find splat_params.json next to the tif
        cand = os.path.join(os.path.dirname(p), "splat_params.json")
        if os.path.exists(cand):
            self.params_edit.setText(cand)

    def _browse_params(self):
        p, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Select splat_params.json",
                                                     "", "JSON (*.json)")
        if p:
            self.params_edit.setText(p)

    def _load_raw(self):
        raw = self.raw_edit.text().strip()
        params = self.params_edit.text().strip() or None
        if not raw or not os.path.exists(raw):
            QtWidgets.QMessageBox.information(self, "No file", "Browse to a raw .tif first."); return
        if params is None or not os.path.exists(params):
            QtWidgets.QMessageBox.warning(self, "No params",
                "splat_params.json not found next to the tif — pick it with the '…' button.")
            return
        dlg = QtWidgets.QProgressDialog("Reading raw tif + building cloud…", None, 0, 0, self)
        dlg.setWindowTitle("Load raw"); dlg.setCancelButton(None)
        dlg.setWindowModality(QtCore.Qt.WindowModality.ApplicationModal); dlg.setMinimumDuration(0); dlg.show()
        QtWidgets.QApplication.processEvents()
        try:
            self.cloud = Cloud.from_raw(raw, params, navg=int(self.navg_spin.value()),
                                        win=int(self.win_spin.value()), kmax=24)
        except Exception as e:
            dlg.close()
            QtWidgets.QMessageBox.critical(self, "Load failed", f"{e}\n\n{traceback.format_exc()}"); return
        dlg.close()
        self._after_cloud_loaded()

    def _load_clicked(self):
        path = self.bundle_combo.currentData()
        if not path:
            QtWidgets.QMessageBox.information(self, "No bundles",
                                             f"No bundle_*.npz found in {DATA_DIR}"); return
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.WaitCursor)
        try:
            self.cloud = Cloud.from_bundle(path, kmax=24)
        except Exception as e:
            QtWidgets.QApplication.restoreOverrideCursor()
            QtWidgets.QMessageBox.critical(self, "Load failed", f"{e}\n\n{traceback.format_exc()}"); return
        QtWidgets.QApplication.restoreOverrideCursor()
        self._after_cloud_loaded()

    def _after_cloud_loaded(self):
        self._splat_img = self.cloud.splat()
        self._set_image(self.img_splat, self.vb_splat, self._splat_img, autorange=True)
        self.statusBar().showMessage(f"{self.cloud.label}: grid {self.cloud.fy}×{self.cloud.fx}, "
                                     f"{len(self.cloud.vals)} samples", 6000)
        has_raw = self.cloud.has_raw()
        self.btn_final.setEnabled(has_raw)
        if not has_raw:
            self.btn_final.setToolTip("Example bundles carry no raw frames — load a raw .tif "
                                      "(Browse…) to enable the smooth per-frame render.")
        self._recompute()
        # keep the Preprocessing (Final output) tab in sync with the loaded acq so it isn't a
        # dead island — show the tuned recon mean as a teaser; the full before/after recon MIP is
        # on demand (it re-reconstructs the raw, so we don't auto-run a multi-second render).
        try:
            self._pp_prime()
        except Exception:
            pass

    def _mark_stale(self, *a):
        """A param changed — flag that the shown image is out of date (no auto-run)."""
        if self.cloud is not None:
            self.lbl_status.setText("⚠  parameters changed — click Recompute")
            self.lbl_status.setStyleSheet("color: rgb(200,120,0);")
            self.btn_recompute.setStyleSheet(BTN_STALE)

    def _method_kwargs(self):
        """(which, kwargs, desc) for the current method + params — shared by the single-cloud
        preview, the per-frame preview, and the final render (one source of truth)."""
        i = self.method_combo.currentIndex()
        if i == 0:
            kw = dict(kernel=self.rbf_kernel.currentText(), epsilon=float(self.rbf_eps.value()),
                      smoothing=float(self.rbf_smooth.value()), k=int(self.rbf_k.value()))
            return "rbf", kw, (f"RBF {kw['kernel']} eps={kw['epsilon']:g} "
                               f"nug={kw['smoothing']:g} k={kw['k']}")
        if i == 1:
            sill = float(self.cloud.vals.var()) * float(self.ok_sill.value())
            kw = dict(model=self.ok_model.currentText(), nugget=float(self.ok_nugget.value()) * sill,
                      sill=sill, rng=float(self.ok_range.value()), k=int(self.ok_k.value()))
            return "ok", kw, (f"OK {kw['model']} nug={self.ok_nugget.value():.0%}·sill "
                              f"range={kw['rng']:g}px k={kw['k']}")
        if i == 2:
            kw = dict(power=float(self.idw_power.value()), k=int(self.idw_k.value()))
            return "idw", kw, f"IDW power={kw['power']:g} k={kw['k']}"
        return "nearest", {}, "Nearest (Voronoi) k=1"

    def _recompute(self):
        if self.cloud is None:
            self.lbl_status.setText("Load an acquisition first.")
            return
        # 'preview frames' > 1 → de-blocked per-frame preview on the background worker thread.
        N = int(self.preview_frames.value())
        if N > 1:
            if self.cloud.has_raw():
                self._start_preview_perframe(N)
                return
            self.statusBar().showMessage(
                "preview frames >1 needs a raw .tif (bundle has none) — showing single cloud + blur",
                5000)
        import time
        # show the "processing" state and force a repaint BEFORE the heavy solve
        self.btn_recompute.setEnabled(False)
        self.lbl_status.setText("⏳  Processing…")
        self.lbl_status.setStyleSheet("color: rgb(30,90,200);")
        QtWidgets.QApplication.processEvents()
        t0 = time.time()
        try:
            which, kw, desc = self._method_kwargs()
            single = {"rbf": self.cloud.rbf, "ok": self.cloud.ok,
                      "idw": self.cloud.idw, "nearest": lambda **k: self.cloud.nearest()}[which]
            img = single(**kw)
            s = float(self.smooth_px.value())
            if s > 0:
                img = ndi.gaussian_filter(img.astype(np.float32), s)
                desc = f"{desc}  +blur {s:g}px"
            self._krig_img = img
            self._redraw()
            dt = (time.time() - t0) * 1000
            self.lbl_info.setText(f"{desc}\nsharpness  splat={sharpness(self._splat_img):.1f}  "
                                  f"kriging={sharpness(img):.1f}  (kriging-to-kriging only)")
            self.lbl_status.setText(f"✓  Done  ({dt:.0f} ms)")
            self.lbl_status.setStyleSheet("color: rgb(30,140,60);")
        except Exception as e:
            self.lbl_status.setText(f"✗  failed: {e}")
            self.lbl_status.setStyleSheet("color: rgb(200,40,40);")
            self.statusBar().showMessage(f"recompute failed: {e}", 6000)
        finally:
            self.btn_recompute.setEnabled(True)
            self.btn_recompute.setStyleSheet(BTN_READY)

    def _start_preview_perframe(self, N):
        """De-blocked LIVE preview: per-frame reconstruct N raw frames + average, on the same
        background worker as Final render (no event-loop pumping). Progress goes to the status
        label — non-modal — so it feels like a preview, not a blocking export."""
        if getattr(self, "_worker", None) is not None and self._worker.isRunning():
            return                                          # a render is already running
        import time
        which, kw, dbase = self._method_kwargs()
        blur = float(self.smooth_px.value())
        self.btn_recompute.setEnabled(False); self.btn_final.setEnabled(False)
        self.lbl_status.setText(f"⏳  per-frame preview (0/{N})…")
        self.lbl_status.setStyleSheet("color: rgb(120,60,180);")
        self._render_t0 = time.time()
        w = self._worker = _PerFrameWorker(self.cloud, which, N, kw, blur, self)
        w.progress.connect(lambda i, n: self.lbl_status.setText(f"⏳  per-frame preview ({i}/{n})…"))
        w.done.connect(lambda img: self._render_done(img, None, dbase, N))
        w.failed.connect(lambda msg: self._render_failed(msg, None))
        w.finished.connect(lambda: setattr(self, "_worker", None))
        w.start()

    def _final_render(self):
        """Smooth reference-quality render: reconstruct each of N raw frames from its own
        positions+values with the current method, average the images. Runs on a BACKGROUND
        thread (_PerFrameWorker) with progress via signals — never pumps the event loop from
        inside the solve, so it can't SIGTRAP on macOS. On-demand (several solves)."""
        if self.cloud is None or not self.cloud.has_raw():
            return
        if getattr(self, "_worker", None) is not None and self._worker.isRunning():
            return                                          # a render is already running
        import time
        N = int(self.final_frames.value())
        which, kw, dbase = self._method_kwargs()
        blur = float(self.smooth_px.value())
        dlg = QtWidgets.QProgressDialog(
            f"Rendering smooth per-frame recon ({N} frames)…", None, 0, N, self)
        dlg.setWindowTitle("Final render"); dlg.setCancelButton(None)
        dlg.setWindowModality(QtCore.Qt.WindowModality.ApplicationModal)
        dlg.setMinimumDuration(0); dlg.show()
        self.btn_final.setEnabled(False); self.btn_recompute.setEnabled(False)
        self.lbl_status.setText("⏳  Smooth render…")
        self.lbl_status.setStyleSheet("color: rgb(120,60,180);")
        self._render_t0 = time.time()
        w = self._worker = _PerFrameWorker(self.cloud, which, N, kw, blur, self)
        w.progress.connect(lambda i, n: dlg.setValue(i))
        w.done.connect(lambda img: self._render_done(img, dlg, dbase, N))
        w.failed.connect(lambda msg: self._render_failed(msg, dlg))
        w.finished.connect(lambda: setattr(self, "_worker", None))
        w.start()

    def _render_done(self, img, dlg, dbase, N):
        import time
        if dlg is not None:
            dlg.close()
        desc = f"per-frame {dbase}"
        s = float(self.smooth_px.value())
        if s > 0:
            desc = f"{desc}  +blur {s:g}px"           # blur already applied in the worker
        self._krig_img = img
        self._redraw()
        dt = time.time() - getattr(self, "_render_t0", time.time())
        self.lbl_info.setText(
            f"{desc}\nsmooth per-frame render over {N} frames  ·  "
            f"sharpness  splat={sharpness(self._splat_img):.1f}  "
            f"recon={sharpness(img):.1f}  (lower = smoother)")
        self.lbl_status.setText(f"✓  per-frame render done  ({dt:.1f}s, {N} frames)")
        self.lbl_status.setStyleSheet("color: rgb(30,140,60);")
        self._end_render()

    def _render_failed(self, msg, dlg):
        if dlg is not None:
            dlg.close()
        self.lbl_status.setText(f"✗  render failed: {msg}")
        self.lbl_status.setStyleSheet("color: rgb(200,40,40);")
        self.statusBar().showMessage(f"per-frame render failed: {msg}", 6000)
        self._end_render()

    def _end_render(self):
        """Re-enable the buttons after a per-frame render (preview or final). Final render stays
        enabled only when a raw .tif is loaded (bundles carry no frames)."""
        self.btn_recompute.setEnabled(True)
        self.btn_final.setEnabled(self.cloud is not None and self.cloud.has_raw())

    def _shared_levels(self):
        """ONE contrast window for BOTH panels, taken from the splat reference. The splat and
        the recon are the same underlying values (both clipped to vals.min/max), so mapping them
        through the magma LUT with the SAME (lo,hi) makes equal values = equal colors. Clipping
        each panel to its OWN percentiles (the old bug) made the identical LUT look like two
        different colormaps — the 'reference splat colors don't match' report. Splat is the
        reference basis so the scale stays stable when you switch recon method."""
        ref = self._splat_img
        lo, hi = np.nanpercentile(ref, [self.clip_lo.value(), self.clip_hi.value()])
        return float(lo), float(hi)

    def _redraw(self, *a):
        if getattr(self, "_krig_img", None) is None:
            return
        if self.show_diff.isChecked():
            d = self._krig_img - self._splat_img
            lim = float(np.nanpercentile(np.abs(d), 99)) + 1e-9
            apply_image(self.img_krig, d.T, -lim, lim)
        else:
            lo, hi = self._shared_levels()
            apply_image(self.img_krig, self._krig_img.T, lo, hi)
        self._refresh_levels()

    def _set_image(self, item, vb, img, autorange=False):
        lo, hi = np.nanpercentile(img, [self.clip_lo.value(), self.clip_hi.value()])
        apply_image(item, img.T, lo, hi)
        if autorange:
            vb.autoRange()

    def _refresh_levels(self, *a):
        if getattr(self, "_splat_img", None) is None:
            return
        lo, hi = self._shared_levels()                       # shared window -> matched colors
        apply_image(self.img_splat, self._splat_img.T, lo, hi)
        if getattr(self, "_krig_img", None) is not None and not self.show_diff.isChecked():
            apply_image(self.img_krig, self._krig_img.T, lo, hi)

    def _save_clicked(self):
        if getattr(self, "_krig_img", None) is None:
            return
        import tifffile
        out = QtWidgets.QFileDialog.getSaveFileName(self, "Save kriging recon",
                                                    "kriging_tuned.tif", "TIFF (*.tif)")[0]
        if not out:
            return
        tifffile.imwrite(out, self._krig_img.astype(np.float32))
        self.statusBar().showMessage(f"saved {os.path.abspath(out)}", 8000)

    # ============================ Preprocessing tab ======================== #
    def _build_preproc_tab(self):
        w = QtWidgets.QWidget(); V = QtWidgets.QVBoxLayout(w)
        note = QtWidgets.QLabel(
            "FINAL OUTPUT of the pipeline you tuned in Tab 1. Click Apply: it reconstructs YOUR "
            "recon (idw/kriging/…) per-frame from the raw over N frames, cleans the temporal "
            "SIGNAL (notch / high-pass / de-cardio / motion), and shows the recon MEAN (anatomy) "
            "+ the spike-window MIP (the flash) BEFORE vs AFTER preprocessing. Anatomy is ~"
            "unchanged by design (preprocessing cleans the trace); the MIP + trace/PSD are where "
            "you see the effect. Needs a raw .tif load (bundles carry no frames).")
        note.setWordWrap(True)
        note.setStyleSheet("QLabel{color:rgb(150,150,160); font-style:italic; padding:2px;}")
        V.addWidget(note)
        ctl = QtWidgets.QHBoxLayout()
        self.pp_apply = QtWidgets.QPushButton("↻  Apply — reconstruct + preprocess")
        self.pp_apply.setStyleSheet(BTN_READY)
        self.pp_apply.clicked.connect(self._pp_recompute)
        ctl.addWidget(self.pp_apply)
        ctl.addWidget(QtWidgets.QLabel("MIP frames"))
        self.mip_frames = _ispin(20, 2200, 200, w=80)
        self.mip_frames.setToolTip(
            "How many raw frames to reconstruct for the recon stack that the MEAN + spike-window "
            "MIP + trace/PSD are computed from. More = cleaner MIP + longer trace (better filter "
            "settling) but slower. IDW/Nearest ~30–70 ms/frame; RBF ~1 s/frame (a warning fires "
            "for large RBF renders).")
        self.mip_frames.valueChanged.connect(self._pp_mark_stale)
        ctl.addWidget(self.mip_frames); ctl.addStretch(1)
        V.addLayout(ctl)

        tog = QtWidgets.QHBoxLayout()
        self.cb_notch = QtWidgets.QCheckBox("Notch 60/120/180")
        self.cb_hp = QtWidgets.QCheckBox("High-pass"); self.hp_cut = _dspin(0.2, 20.0, 2.0, dec=1, step=0.5, w=70)
        self.cb_dc = QtWidgets.QCheckBox("De-cardio")
        self.dc_lo = _dspin(0.1, 5.0, 0.8, dec=2, step=0.1, w=65); self.dc_hi = _dspin(1.0, 30.0, 8.0, dec=1, step=0.5, w=65)
        self.cb_mc = QtWidgets.QCheckBox("Motion-correct")
        for c in (self.cb_notch, self.cb_hp, self.cb_dc, self.cb_mc):
            c.stateChanged.connect(self._pp_mark_stale)
        for s in (self.hp_cut, self.dc_lo, self.dc_hi):
            s.valueChanged.connect(self._pp_mark_stale)
        tog.addWidget(self.cb_notch); tog.addWidget(self.cb_hp); tog.addWidget(self.hp_cut); tog.addWidget(QtWidgets.QLabel("Hz"))
        tog.addWidget(self.cb_dc); tog.addWidget(self.dc_lo); tog.addWidget(self.dc_hi); tog.addWidget(QtWidgets.QLabel("Hz band"))
        tog.addWidget(self.cb_mc); tog.addStretch(1)
        V.addLayout(tog)

        self.pp_info = QtWidgets.QLabel("Load a raw acquisition in Tab 1, then click Apply.")
        self.pp_info.setWordWrap(True); V.addWidget(self.pp_info)

        glw = pg.GraphicsLayoutWidget()
        # 2×2 grid: recon MEAN before|after (row0) + spike-window MIP before|after (row2)
        self.vb_mean_b = glw.addViewBox(row=0, col=0, lockAspect=True)
        self.vb_mean_a = glw.addViewBox(row=0, col=1, lockAspect=True)
        self.vb_mip_b = glw.addViewBox(row=2, col=0, lockAspect=True)
        self.vb_mip_a = glw.addViewBox(row=2, col=1, lockAspect=True)
        self.img_mean_b = SmoothImageItem(); self.vb_mean_b.addItem(self.img_mean_b)
        self.img_mean_a = SmoothImageItem(); self.vb_mean_a.addItem(self.img_mean_a)
        self.img_mip_b = SmoothImageItem(); self.vb_mip_b.addItem(self.img_mip_b)
        self.img_mip_a = SmoothImageItem(); self.vb_mip_a.addItem(self.img_mip_a)
        self._pp_vbs = (self.vb_mean_b, self.vb_mean_a, self.vb_mip_b, self.vb_mip_a)
        for vb in self._pp_vbs:
            vb.invertY(True)
        for vb in self._pp_vbs[1:]:                              # link pan/zoom across all 4
            vb.setXLink(self.vb_mean_b); vb.setYLink(self.vb_mean_b)
        glw.addLabel("recon MEAN — BEFORE", row=1, col=0)
        glw.addLabel("recon MEAN — AFTER (preproc)", row=1, col=1)
        glw.addLabel("spike-window MIP — BEFORE", row=3, col=0)
        glw.addLabel("spike-window MIP — AFTER (preproc)", row=3, col=1)
        self.p_trace = glw.addPlot(row=4, col=0, colspan=2)
        self.p_trace.setTitle("recon global-mean trace (before=grey, after=red)")
        self.p_trace.showGrid(x=True, y=True, alpha=0.2)
        self.p_psd = glw.addPlot(row=5, col=0, colspan=2)
        self.p_psd.setTitle("recon global-mean PSD (log-log) — watch 60Hz & <2Hz drift")
        self.p_psd.setLogMode(x=True, y=True); self.p_psd.showGrid(x=True, y=True, alpha=0.2)
        V.addWidget(glw, 1)
        return w

    def _pp_prime(self):
        """Called when an acquisition loads — keep the tab in sync without a slow auto-render.
        If the tuned recon mean exists, show it in the BEFORE-mean panel as an instant teaser and
        invite a click; the full before/after recon MIP is on demand (it re-reconstructs raw)."""
        if getattr(self, "_krig_img", None) is not None:
            mlo, mhi = np.nanpercentile(self._krig_img, [1, 99.5])
            apply_image(self.img_mean_b, self._krig_img.T, float(mlo), float(mhi))
            self.vb_mean_b.autoRange()
        if self.cloud is not None and not self.cloud.has_raw():
            self.pp_info.setText("Loaded a bundle — the final recon MIP needs a raw .tif (Browse… "
                                 "in Tab 1); bundles carry no frames.")
        else:
            self.pp_info.setText("Tab-1 recon shown (BEFORE-mean). Click Apply to reconstruct the "
                                 "recon stack and see the spike-MIP + preprocessing before/after.")

    def _pp_mark_stale(self, *a):
        if self.cloud is not None:
            self.pp_info.setText("⚠  settings changed — click 'Apply' to re-render.")

    def _pp_recompute(self):
        if self.cloud is None:
            self.pp_info.setText("Load an acquisition in Tab 1 first."); return
        if not self.cloud.has_raw():
            self.pp_info.setText("The final recon MIP reconstructs your tuned recon per-frame from "
                                 "the RAW — load a raw .tif in Tab 1 (bundles carry no frames).")
            return
        if getattr(self, "_ppworker", None) is not None and self._ppworker.isRunning():
            return
        which, kw, desc = self._method_kwargs()
        N = int(self.mip_frames.value())
        if which == "rbf" and N > 120:
            r = QtWidgets.QMessageBox.question(
                self, "Slow render",
                f"RBF kriging is ~1 s/frame → about {N} s for {N} frames.\n"
                "IDW / Nearest are ~30–70 ms/frame — much faster for the MIP.\n\nContinue anyway?")
            if r != QtWidgets.QMessageBox.StandardButton.Yes:
                return
        pp = dict(notch=self.cb_notch.isChecked(), hp=self.cb_hp.isChecked(),
                  hp_cut=float(self.hp_cut.value()), decardio=self.cb_dc.isChecked(),
                  dc_band=(float(self.dc_lo.value()), float(self.dc_hi.value())),
                  motion=self.cb_mc.isChecked())
        self.pp_apply.setEnabled(False)
        self.pp_info.setText(f"⏳  reconstructing tuned {desc} over {N} frames…")
        import time; self._pp_t0 = time.time()
        w = self._ppworker = _PreprocWorker(self.cloud, which, kw, 0, N, pp, self)
        w.progress.connect(lambda i, n: self.pp_info.setText(
            f"⏳  reconstructing {which} recon ({i}/{n} frames)…"))
        w.done.connect(self._pp_done)
        w.failed.connect(self._pp_failed)
        w.finished.connect(lambda: setattr(self, "_ppworker", None))
        w.start()

    def _pp_done(self, R):
        import time
        mb, ma, pb, pa = R["mean_b"], R["mean_a"], R["mip_b"], R["mip_a"]
        # MEAN panels share one window; MIP panels share their own (different value range)
        mlev = tuple(float(x) for x in np.nanpercentile(mb, [1, 99.5]))
        plev = (0.0, float(np.nanpercentile(pb, 99.5)) + 1e-9)
        apply_image(self.img_mean_b, mb.T, *mlev); apply_image(self.img_mean_a, ma.T, *mlev)
        apply_image(self.img_mip_b, pb.T, *plev); apply_image(self.img_mip_a, pa.T, *plev)
        self.vb_mean_b.autoRange()
        t = np.arange(len(R["g0"])) / FR
        self.p_trace.clear()
        self.p_trace.plot(t, R["g0"] - R["g0"].mean(), pen=pg.mkPen((150, 150, 150), width=1))
        self.p_trace.plot(t, R["g1"] - R["g1"].mean(), pen=pg.mkPen((220, 40, 40), width=1))
        self.p_psd.clear()
        self.p_psd.plot(R["f0"][1:], R["P0"][1:], pen=pg.mkPen((150, 150, 150), width=1))
        self.p_psd.plot(R["f1"][1:], R["P1"][1:], pen=pg.mkPen((220, 40, 40), width=1))
        dt = time.time() - getattr(self, "_pp_t0", time.time())
        s0, s1 = R["spike"]; info = R["info"]
        mc = f"  ·  motion_rms={info['motion_rms_px']:.3f}px" if "motion_rms_px" in info else ""
        head = (f"✓  tuned recon over {R['N']} frames  ·  spike-window MIP = frames {s0}–{s1}  ·  "
                f"trace/PSD grey=before red=after — 60 Hz spike (notch), low-Hz end (high-pass)"
                f"{mc}  ({dt:.1f}s).  ")
        # a 2 Hz high-pass needs ~1/cutoff s (~FR/cutoff frames) to settle; over a short window the
        # transient fakes a big MEAN shift — flag it rather than mislabel it "anatomy preserved".
        settle = FR / max(float(self.hp_cut.value()), 0.1)
        if self.cb_hp.isChecked() and R["N"] < settle:
            self.pp_info.setText(head + f"⚠ MEAN change {R['mean_chg']:.1f}% is mostly the high-pass "
                                 f"TRANSIENT — it needs ≥~{int(settle)} frames to settle; raise MIP "
                                 f"frames for a clean before/after.")
        else:
            self.pp_info.setText(head + f"MEAN change {R['mean_chg']:.2f}% — anatomy ~preserved by "
                                 f"design (preprocessing cleans the trace; the MIP shows the flash).")
        self.pp_apply.setEnabled(True)

    def _pp_failed(self, msg):
        self.pp_info.setText(f"✗  preprocess failed: {msg}")
        self.statusBar().showMessage(f"preprocess failed: {msg}", 6000)
        self.pp_apply.setEnabled(True)

    # ========================= Spikes & SNR (ROI) tab ====================== #
    def _build_snr_tab(self):
        """ROI waveform + interactive spike threshold + live SNR. Loads the precomputed
        recon stacks (splat/kriging/idw/nearest for acq 00050), extracts each ROI's spike
        band, then lets you drag a threshold (in units of sigma) to define spikes and watch
        the SNR / amplitude / count update — the exact spike_snr_eval metric, live."""
        w = QtWidgets.QWidget(); V = QtWidgets.QVBoxLayout(w)
        # coalesce rapid slider drags into ONE redraw ~60 ms later: tearing down + rebuilding
        # the whole pyqtgraph plot on every intermediate value during a drag is a macOS crash
        # site (and needless churn). Sliders schedule via this timer; loads redraw immediately.
        self._snr_timer = QtCore.QTimer(self); self._snr_timer.setSingleShot(True)
        self._snr_timer.setInterval(60); self._snr_timer.timeout.connect(self._snr_redraw_now)

        r1 = QtWidgets.QHBoxLayout()
        self.snr_load = QtWidgets.QPushButton("Load ROI waveforms (precomputed recons, acq 00050)")
        self.snr_load.setStyleSheet("QPushButton{background:rgb(46,125,50);color:white;"
                                    "border-radius:6px;padding:6px;}")
        self.snr_load.clicked.connect(self._snr_load)
        r1.addWidget(self.snr_load)
        r1.addWidget(QtWidgets.QLabel("ROI")); self.snr_roi = _ispin(0, 18, 5, w=60)
        self.snr_roi.valueChanged.connect(self._snr_redraw); r1.addWidget(self.snr_roi)
        r1.addWidget(QtWidgets.QLabel("win start")); self.snr_w0 = _ispin(0, 2199, 1600, w=80)
        r1.addWidget(self.snr_w0)
        r1.addWidget(QtWidgets.QLabel("len")); self.snr_wlen = _ispin(50, 2200, 560, w=80)
        r1.addWidget(self.snr_wlen); r1.addStretch(1)
        V.addLayout(r1)

        r2 = QtWidgets.QHBoxLayout()
        r2.addWidget(QtWidgets.QLabel("show:"))
        self.snr_cbs = {}
        for m, defon in [("splat", False), ("kriging", True), ("idw", True), ("nearest", False)]:
            cb = QtWidgets.QCheckBox(m); cb.setChecked(defon)
            cb.stateChanged.connect(self._snr_redraw)
            self.snr_cbs[m] = cb; r2.addWidget(cb)
        r2.addSpacing(24)
        r2.addWidget(QtWidgets.QLabel("threshold (×σ)"))
        self.snr_thr = LabeledSlider(1.0, 8.0, 3.0, dec=2)
        self.snr_thr.valueChanged.connect(self._snr_redraw)
        r2.addWidget(self.snr_thr, 1)
        V.addLayout(r2)

        # --- tuned-config path: reconstruct THIS ROI from the raw with Tab-1's live params ---
        r3 = QtWidgets.QHBoxLayout()
        self.snr_cfg_btn = QtWidgets.QPushButton("★  Compute selected ROI from current config (raw)")
        self.snr_cfg_btn.setStyleSheet(
            "QPushButton{background:rgb(120,60,180);color:white;border-radius:6px;padding:6px;"
            "font-weight:bold;} QPushButton:disabled{background:rgb(150,150,150);}")
        self.snr_cfg_btn.setToolTip(
            "Reconstruct the SELECTED ROI's pixels straight from the raw over [win start, +len] "
            "with the method + epsilon/nugget/k you set in Tab 1, then overlay its spike "
            "waveform (★) on top of the fixed reference traces. This is how your tuning flows to "
            "the SNR. Needs the raw old-FOV3 00050 .tif loaded (Browse… in Tab 1). Runs on a "
            "background thread (~20 s idw/nearest, ~45 s RBF for 560 frames).")
        self.snr_cfg_btn.clicked.connect(self._snr_compute_config)
        r3.addWidget(self.snr_cfg_btn)
        self.snr_cfg_note = QtWidgets.QLabel("← reflects Tab-1 params (needs raw 00050 loaded)")
        self.snr_cfg_note.setStyleSheet("color:rgb(150,150,160); font-style:italic;")
        r3.addWidget(self.snr_cfg_note); r3.addStretch(1)
        V.addLayout(r3)

        self.snr_plot = pg.PlotWidget()
        self.snr_plot.showGrid(x=True, y=True, alpha=0.2)
        self.snr_plot.setLabel("bottom", "frame")
        self.snr_plot.setLabel("left", "spike band (ROI mean − bg)")
        self.snr_plot.addLegend(offset=(10, 10))
        self.snr_plot.getViewBox().setAspectLocked(False)
        # keep the trace LANDSCAPE (was taking all vertical stretch -> tall/compressed-in-time)
        self.snr_plot.setMinimumHeight(240); self.snr_plot.setMaximumHeight(430)
        V.addWidget(self.snr_plot, 0)

        # prominent metrics panel (was a plain label pinned to the bottom edge, easy to miss)
        self.snr_info = QtWidgets.QLabel(
            "'Load ROI waveforms' = the FIXED reference recons. '★ Compute … from current "
            "config' = reconstruct the selected ROI from the raw with your Tab-1 params and "
            "overlay it (★) — this is how tuning flows to the SNR. Drag the threshold: spikes = "
            "local maxima above threshold×σ; raising it keeps fewer, taller spikes → higher "
            "median amplitude → higher SNR. σ = robust MAD noise of the band (refined off-spike).")
        self.snr_info.setWordWrap(True)
        self.snr_info.setStyleSheet(
            "QLabel{font-family:'DejaVu Sans Mono',monospace; font-size:13px; "
            "background:rgb(24,24,28); color:rgb(232,232,238); "
            "border:1px solid rgb(90,90,115); border-radius:6px; padding:8px;}")
        self.snr_info.setMinimumHeight(150)
        self.snr_info.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse)
        V.addWidget(self.snr_info, 0)
        V.addStretch(1)
        self._snr_bands = None
        self._snr_tuned = None          # {band, x, label, roi} from the current-config compute
        self._roi_masks = None          # (roi, bg) masks, loaded lazily from the portable npz
        return w

    def _snr_load(self):
        """Prefer the tiny portable bundle (kriging_app/data/roi_waveforms_00050.npz, ships
        with the repo → works off-cluster); fall back to the big cluster recon tifs in
        ../data if the bundle is absent."""
        import glob
        if RS is None:
            QtWidgets.QMessageBox.warning(self, "unavailable",
                "roi_snr.py could not be imported (feature needs numpy/scipy/tifffile)."); return
        w0 = int(self.snr_w0.value()); w1 = w0 + int(self.snr_wlen.value())
        bundle = os.path.join(DATA_DIR, "roi_waveforms_00050.npz")
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.WaitCursor)
        try:
            traces, _ = {}, 0
            if os.path.exists(bundle):
                traces, _ = RS.traces_from_bundle(bundle, w0, w1)
                src = "bundle"
            else:                                       # cluster fallback: reduce the tifs live
                ext = os.path.join(REPO_DATA, "extracted.pkl")
                if not os.path.exists(ext):
                    raise FileNotFoundError(
                        f"no roi_waveforms_00050.npz in {DATA_DIR} and no extracted.pkl in {REPO_DATA}")
                roi_masks, bg_masks = RS.load_rois(ext)
                tifs = {"kriging": os.path.join(REPO_DATA, "recon_00050_kriging.tif"),
                        "idw":     os.path.join(REPO_DATA, "recon_00050_idw.tif"),
                        "nearest": os.path.join(REPO_DATA, "recon_00050_nearest.tif")}
                sp = glob.glob(os.path.join(REPO_DATA, "*00050_splatted_aligned.tif"))
                if sp:
                    tifs["splat"] = sp[0]
                for m, p in tifs.items():
                    if os.path.exists(p):
                        traces[m], _ = RS.precomputed_traces(p, roi_masks, bg_masks, w0, w1)
                src = "tifs"
            self._snr_traces = traces
            self._snr_bands = {m: np.array([RS.band_1d(tr[r]) for r in range(tr.shape[0])])
                               for m, tr in traces.items()}
            F = next(iter(traces.values())).shape[1] if traces else 0
            self._snr_x = np.arange(w0, w0 + F)
        except Exception as e:
            QtWidgets.QApplication.restoreOverrideCursor()
            QtWidgets.QMessageBox.critical(self, "load failed", f"{e}\n\n{traceback.format_exc()}"); return
        QtWidgets.QApplication.restoreOverrideCursor()
        if not self._snr_bands:
            QtWidgets.QMessageBox.warning(self, "no data", "no waveform data found."); return
        self.statusBar().showMessage(
            f"loaded {list(self._snr_bands)} ROI waveforms ({src}), frames {w0}-{w0+F}", 6000)
        self._snr_redraw_now()

    def _snr_redraw(self, *a):
        """Slider/checkbox handler — coalesce into one debounced redraw (see _snr_timer)."""
        self._snr_timer.start()

    def _snr_redraw_now(self, *a):
        try:
            self._snr_redraw_impl()
        except Exception as e:
            # a redraw must NEVER raise out of a Qt slot (PyQt6 turns that into a hard abort)
            self.snr_info.setText(f"redraw error: {type(e).__name__}: {e}")

    def _snr_redraw_impl(self):
        bands = getattr(self, "_snr_bands", None) or {}
        tuned = getattr(self, "_snr_tuned", None)
        if not bands and tuned is None:
            return
        R = int(self.snr_roi.value()); thr = float(self.snr_thr.value())
        self.snr_plot.clear()
        lines = [f"ROI {R}   threshold = {thr:.2f}×σ   "
                 f"(raise → fewer, taller spikes → higher SNR)", "",
                 f"  {'method':<9}{'σ':>8}{'thr':>9}{'amp':>9}{'SNR':>8}{'#spk':>7}"]
        for m, cb in self.snr_cbs.items():
            if m not in bands or not cb.isChecked():
                continue
            b = bands[m][R]
            met = RS.spike_metrics(b, thr)
            col = SNR_COL[m]
            self.snr_plot.plot(self._snr_x, b, pen=pg.mkPen(col, width=1), name=m)
            self.snr_plot.addLine(y=met["thr"], pen=pg.mkPen(col, width=0.8,
                                  style=QtCore.Qt.PenStyle.DashLine))
            if len(met["spikes"]):
                sx = self._snr_x[met["spikes"]]; sy = b[met["spikes"]]
                self.snr_plot.addItem(pg.ScatterPlotItem(sx, sy, pen=None,
                                      brush=pg.mkBrush(*col), size=10, symbol="t"))
            lines.append(f"  {m:<9}{met['sigma']:>8.2f}{met['thr']:>9.2f}"
                         f"{met['amp']:>9.2f}{met['snr']:>8.2f}{met['count']:>7d}")
        # tuned-config overlay (★) — the ROI reconstructed live from raw at Tab-1's params
        if tuned is not None:
            if tuned["roi"] == R:
                b = tuned["band"]; met = RS.spike_metrics(b, thr)
                col = (245, 245, 255)
                self.snr_plot.plot(tuned["x"][:len(b)], b, pen=pg.mkPen(col, width=2),
                                   name=tuned["label"])
                self.snr_plot.addLine(y=met["thr"], pen=pg.mkPen(col, width=1.0,
                                      style=QtCore.Qt.PenStyle.DashLine))
                if len(met["spikes"]):
                    sx = tuned["x"][met["spikes"]]; sy = b[met["spikes"]]
                    self.snr_plot.addItem(pg.ScatterPlotItem(sx, sy, pen=pg.mkPen(col, width=1),
                                          brush=pg.mkBrush(80, 40, 140), size=13, symbol="star"))
                lines += ["", f"  {tuned['label']}",
                          f"  {'★config':<9}{met['sigma']:>8.2f}{met['thr']:>9.2f}"
                          f"{met['amp']:>9.2f}{met['snr']:>8.2f}{met['count']:>7d}"]
            else:
                lines += ["", f"  (★ tuned trace is for ROI {tuned['roi']} — "
                          f"switch to it, or recompute for ROI {R})"]
        self.snr_info.setText("\n".join(lines))

    # ---- tuned-config path: reconstruct THIS ROI from raw with Tab-1's live params ----
    def _snr_compute_config(self):
        if self.cloud is None or not self.cloud.has_raw():
            QtWidgets.QMessageBox.information(self, "Need raw",
                "Load the raw old-FOV3 00050 .tif in Tab 1 (Browse…) first — the tuned-config "
                "SNR reconstructs the ROI pixels from the raw frames."); return
        if RS is None:
            QtWidgets.QMessageBox.warning(self, "unavailable", "roi_snr.py not importable."); return
        if getattr(self, "_roi_masks", None) is None:
            mp = os.path.join(DATA_DIR, "roi_masks_00050.npz")
            if not os.path.exists(mp):
                QtWidgets.QMessageBox.warning(self, "no masks",
                    f"roi_masks_00050.npz not found in {DATA_DIR}."); return
            self._roi_masks = RS.load_roi_masks(mp)
        roi_m, bg_m = self._roi_masks
        if (self.cloud.fy, self.cloud.fx) != roi_m.shape[1:]:
            QtWidgets.QMessageBox.warning(self, "grid mismatch",
                f"loaded recon grid {self.cloud.fy}×{self.cloud.fx} ≠ ROI-mask grid "
                f"{roi_m.shape[1]}×{roi_m.shape[2]}. The ROIs are defined for old-FOV3 00050 — "
                "load that acquisition's raw .tif to use tuned-config SNR."); return
        if getattr(self, "_snr_worker", None) is not None and self._snr_worker.isRunning():
            return
        R = int(self.snr_roi.value())
        if R >= roi_m.shape[0]:
            QtWidgets.QMessageBox.warning(self, "bad ROI", f"ROI {R} is out of range."); return
        q, rw, bw = RS.roi_query_pixels(roi_m[R], bg_m[R], self.cloud.up)
        which, kw, desc = self._method_kwargs()
        w0 = int(self.snr_w0.value()); w1 = w0 + int(self.snr_wlen.value())
        w1 = min(w1, 2200)
        self.snr_cfg_btn.setEnabled(False)
        self._snr_cfg_dlg = QtWidgets.QProgressDialog(
            f"Reconstructing ROI {R} ({len(q)} px) from raw over {w1-w0} frames…\n{desc}",
            None, 0, w1 - w0, self)
        self._snr_cfg_dlg.setWindowTitle("Tuned-config SNR")
        self._snr_cfg_dlg.setCancelButton(None)
        self._snr_cfg_dlg.setWindowModality(QtCore.Qt.WindowModality.ApplicationModal)
        self._snr_cfg_dlg.setMinimumDuration(0); self._snr_cfg_dlg.show()
        w = self._snr_worker = _RoiSeriesWorker(
            self.cloud, which, kw, q, rw, bw, w0, w1, R, f"★ {desc}", self)
        w.progress.connect(lambda i, n: self._snr_cfg_dlg.setValue(i))
        w.done.connect(self._snr_config_done)
        w.failed.connect(self._snr_config_failed)
        w.finished.connect(lambda: setattr(self, "_snr_worker", None))
        w.start()

    def _snr_config_done(self, band, x, label, roi):
        self._snr_cfg_dlg.close()
        self._snr_tuned = dict(band=band, x=x, label=label, roi=int(roi))
        self.snr_cfg_btn.setEnabled(True)
        self.snr_roi.setValue(int(roi))     # snap selector to the computed ROI so it shows
        self.statusBar().showMessage(f"tuned-config ROI {roi} recon done ({label})", 6000)
        self._snr_redraw_now()

    def _snr_config_failed(self, msg):
        self._snr_cfg_dlg.close()
        self.snr_cfg_btn.setEnabled(True)
        self.snr_info.setText(f"tuned-config compute failed: {msg}")
        self.statusBar().showMessage(f"tuned-config compute failed: {msg}", 8000)

    # ===================== Compare methods (MIP) tab ======================= #
    def _build_compare_tab(self):
        """The recon_deblur_mip figure, live: MEAN (structure) + spike-window MIP (the flash)
        for splat/kriging/idw/nearest side by side, magma + shared per-row contrast. Reads the
        images baked into the portable bundle, so it matches the offline figures exactly."""
        w = QtWidgets.QWidget(); V = QtWidgets.QVBoxLayout(w)
        top = QtWidgets.QHBoxLayout()
        self.cmp_load = QtWidgets.QPushButton("Load method comparison (mean + spike-MIP, acq 00050)")
        self.cmp_load.setStyleSheet("QPushButton{background:rgb(46,125,50);color:white;"
                                    "border-radius:6px;padding:6px;}")
        self.cmp_load.clicked.connect(self._compare_load)
        top.addWidget(self.cmp_load); top.addStretch(1)
        V.addLayout(top)
        self.cmp_glw = pg.GraphicsLayoutWidget()
        V.addWidget(self.cmp_glw, 1)
        self.cmp_info = QtWidgets.QLabel(
            "Click load. MEAN row = cell structure (kriging cleanest, splat shows the scan bars, "
            "nearest grainiest); spike-MIP row = the flash over the spike frames. Magma, shared "
            "contrast per row — same recipe as the offline recon_deblur_mip figure.")
        self.cmp_info.setWordWrap(True); V.addWidget(self.cmp_info)
        return w

    def _compare_load(self):
        if RS is None:
            QtWidgets.QMessageBox.warning(self, "unavailable", "roi_snr.py not importable."); return
        bundle = os.path.join(DATA_DIR, "roi_waveforms_00050.npz")
        if not os.path.exists(bundle):
            QtWidgets.QMessageBox.warning(self, "no bundle",
                f"roi_waveforms_00050.npz not found in {DATA_DIR}"); return
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.CursorShape.WaitCursor)
        try:
            imgs = RS.images_from_bundle(bundle)
            methods = list(imgs)
            means = [imgs[m][0] for m in methods]; mips = [imgs[m][1] for m in methods]
            allmean = np.concatenate([x.ravel() for x in means])
            allmip = np.concatenate([x.ravel() for x in mips])
            vlo, vhi = np.percentile(allmean, [2, 99.5])       # shared contrast per row
            slo, shi = np.percentile(allmip, [2, 99.7])
            self.cmp_glw.clear()
            vbs = []
            for j, m in enumerate(methods):
                for row, (img, lev, tag) in enumerate([(means[j], (vlo, vhi), "MEAN"),
                                                       (mips[j], (slo, shi), "spike-MIP")]):
                    vb = self.cmp_glw.addViewBox(row=2 * row, col=j, lockAspect=True)
                    vb.invertY(True)
                    it = SmoothImageItem(); apply_image(it, img.T, *lev); vb.addItem(it)
                    vbs.append(vb)
                    self.cmp_glw.addLabel(f"{m} — {tag}", row=2 * row + 1, col=j)
            # link ALL panels so zoom/pan is shared (all recons are on the same grid), then
            # autoRange the master ONCE so the group fits the full image (linking + per-vb
            # autoRange races to a tiny view — do it after linking, once).
            master = vbs[0]
            for vb in vbs[1:]:
                vb.setXLink(master); vb.setYLink(master)
            master.autoRange(padding=0.01)
        except Exception as e:
            QtWidgets.QApplication.restoreOverrideCursor()
            QtWidgets.QMessageBox.critical(self, "load failed", f"{e}\n\n{traceback.format_exc()}"); return
        QtWidgets.QApplication.restoreOverrideCursor()
        self.cmp_info.setText("MEAN row = structure · spike-MIP row = flash · magma, shared "
                              "contrast per row (2–99.5% / 2–99.7%). Zoom/pan is LINKED — all "
                              "8 panels move together to the same location.")


def main():
    app = QtWidgets.QApplication(sys.argv)
    pg.setConfigOptions(imageAxisOrder="col-major")
    win = KrigGui(); win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
