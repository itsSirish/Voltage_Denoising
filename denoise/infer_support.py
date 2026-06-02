"""SUPPORT inference with a (pretrained or trained) checkpoint. Denoises one tif movie."""
import argparse, sys, os
import numpy as np, torch, skimage.io as skio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "SUPPORT"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "SUPPORT", "src"))
from src.utils.dataset import DatasetSUPPORT_test_stitch
from model.SUPPORT import SUPPORT

ap = argparse.ArgumentParser()
ap.add_argument("--data_file", required=True)
ap.add_argument("--model_file", required=True)
ap.add_argument("--output_file", required=True)
ap.add_argument("--bs_size", type=int, default=1)
ap.add_argument("--batch_size", type=int, default=16)
ap.add_argument("--max_frames", type=int, default=0, help="0 = all")
ap.add_argument("--mid_channels", type=int, nargs="+", default=[16,32,64,128,256],
                help="pretrained=[16,32,64,128,256]; trained-on-our-data=[64,128,256,512,1024]")
opt = ap.parse_args()

dev = "cuda" if torch.cuda.is_available() else "cpu"
print(f"device={dev}  model={opt.model_file}  bs_size={opt.bs_size}  mid={opt.mid_channels}")

model = SUPPORT(in_channels=61, mid_channels=opt.mid_channels, depth=5,
                blind_conv_channels=64, one_by_one_channels=[32,16],
                last_layer_channels=[64,32,16], bs_size=opt.bs_size, bp=False).to(dev)
model.load_state_dict(torch.load(opt.model_file, map_location=dev))
model.eval()

# robust full-stack read: some stages (splatted) have pages NOT in a series, so
# skio/tifffile default read returns only the first frame -> read pages explicitly.
import tifffile as _tff
with _tff.TiffFile(opt.data_file) as _tf:
    _n = len(_tf.pages)
    img = (_tf.asarray(key=range(_n)) if _n > 1 else _tf.asarray()).astype(np.float32)
if opt.max_frames: img = img[:opt.max_frames]
print("input movie:", img.shape)
demo = torch.from_numpy(img).type(torch.FloatTensor)

testset = DatasetSUPPORT_test_stitch(demo, patch_size=[61,64,64], patch_interval=[1,32,32])
loader = torch.utils.data.DataLoader(testset, batch_size=opt.batch_size)

with torch.no_grad():
    out = np.zeros(testset.noisy_image.shape, dtype=np.float32)
    for noisy, _, sc in loader:
        noisy = noisy.to(dev); den = model(noisy); T = noisy.size(1)
        for bi in range(noisy.size(0)):
            ssw,sew = int(sc['stack_start_w'][bi]), int(sc['stack_end_w'][bi])
            psw,pew = int(sc['patch_start_w'][bi]), int(sc['patch_end_w'][bi])
            ssh,seh = int(sc['stack_start_h'][bi]), int(sc['stack_end_h'][bi])
            psh,peh = int(sc['patch_start_h'][bi]), int(sc['patch_end_h'][bi])
            sss = int(sc['init_s'][bi])
            out[sss+(T//2), ssh:seh, ssw:sew] = den[bi].squeeze()[psh:peh, psw:pew].cpu()
    out = out * testset.std_image.numpy() + testset.mean_image.numpy()

os.makedirs(os.path.dirname(opt.output_file), exist_ok=True)
m = (model.in_channels-1)//2
skio.imsave(opt.output_file, out[m:-m], metadata={'axes':'TYX'})
print("saved", opt.output_file, "shape", out[m:-m].shape)
