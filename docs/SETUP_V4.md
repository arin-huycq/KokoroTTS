# Windows V4 setup — current CLI

Use Windows x64 with Python 3.12. From the repository root, preview the setup
plan, install the CPU runtime, then verify it offline:

```powershell
py -3.12 scripts/setup_v4.py
py -3.12 scripts/setup_v4.py --install
py -3.12 scripts/setup_v4.py --verify
```

Open `Run_V4.bat` after verification. The launcher uses system `py -3.12` for Tkinter; the default CPU worker uses `.venv_v4_cpu\Scripts\python.exe`. Setup checks the isolated
interpreter, the CPU package pins, pip dependency consistency, FFmpeg, both
default voices at 24 kHz and CPU node placement. Repeating the install checks a
healthy environment again. A failed verification exits with code 1.

## Model and voices

Setup reuses the official `kokoro-v1.0.onnx` and `voices-v1.0.bin` in the
repository root or an existing V4-managed pair in `v4_data/models`. To reuse a
pair stored elsewhere, pass `--assets DIR` to setup, verification and the
launcher. Existing assets are read-only. For a fresh checkout without assets,
explicitly allow downloading missing files:

```powershell
py -3.12 scripts/setup_v4.py --install --download-assets
```

Each downloaded file is staged in the V4 models directory and published after
its size and SHA-256 match the official release. The CPU worker checks both
digests before creating the Kokoro session. A mismatch reports the affected
path. Supply a separate known-good pair with `--assets` to retain the original
files. Expected digests are pinned in the asset manifest in
`src/gym_listening/infrastructure/storage/assets.py`.
[Upstream release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1)

## Optional Edge TTS

`--install --with-edge` explicitly adds Edge TTS to the dedicated V4 CPU
environment with the CPU lock still in effect. `--verify --with-edge` checks
its package version and API offline. Sending speech text requires separate
confirmation in the desktop application. On the V4-009 test host only the CPU
installation and the optional Edge resolver plan were exercised.

## GPU profiles

Run `py -3.12 scripts/setup_v4.py --profile cuda --install` to create the dedicated CUDA 11 environment. Use `--verify` for offline verification. Open Run_V4.bat, choose Kokoro ONNX and cuda, then Generate. DirectML remains unavailable.

## Current limits and proposed installer
No Setup_V4.bat exists in the snapshot. To install both profiles run CPU install (with `--download-assets` when missing) and CUDA install separately. CUDA alone does not install CPU. Use `--profile cuda --verify` for CUDA verification; CUDA is a local CUDA 11 profile, not universal NVIDIA support. Auto runtime selection never installs packages. The proposed V4-011 task adds a single setup entry point; until implemented and verified use the commands above. Root README may still describe V3; follow this guide.
