"""Called inside .venv after setup. A real short inference, not a mock."""
from pathlib import Path
import subprocess
import numpy as np
import soundfile as sf
import imageio_ffmpeg
import edge_tts
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parent

def main():
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-version'], check=True)
    model = Kokoro(str(ROOT / 'kokoro-v1.0.onnx'), str(ROOT / 'voices-v1.0.bin'))
    required = {'am_fenrir', 'am_michael', 'af_heart', 'af_bella'}
    missing = required - set(model.get_voices())
    if missing:
        raise RuntimeError(f'Missing voices: {missing}')
    samples, rate = model.create('Hello. Your English practice app is ready.', voice='am_fenrir', speed=1.0, lang='en-us')
    if rate <= 0 or len(samples) == 0 or not np.isfinite(samples).all():
        raise RuntimeError('Model returned invalid audio')
    out = ROOT / 'output'
    out.mkdir(exist_ok=True)
    sf.write(out / 'setup_test.wav', samples, rate)
    decoded, decoded_rate = sf.read(out / 'setup_test.wav')
    if len(decoded) != len(samples) or decoded_rate != rate:
        raise RuntimeError('Audio write/read check failed')
    print('Model and audio checks passed.')

if __name__ == '__main__':
    main()
