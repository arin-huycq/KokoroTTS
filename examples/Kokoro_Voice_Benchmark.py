"""Local Kokoro voice comparison. Run in the KokoroTTS Python 3.12 venv."""
from pathlib import Path
from time import perf_counter

import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / 'kokoro-v1.0.onnx'
VOICES_FILE = ROOT / 'voices-v1.0.bin'
OUTPUT = ROOT / 'voice_benchmark'
VOICES = ('af_heart', 'af_bella', 'am_michael', 'am_fenrir')
TEXT = (
    "Hey, good morning! I'm working on the login feature today. "
    "I found a small bug, but I think I know what's wrong. "
    "I'll run a few tests and let you know how it goes. "
    "By the way, are you free for a quick call later?"
)


def main():
    for path in (MODEL, VOICES_FILE):
        if not path.is_file():
            raise FileNotFoundError(f'Missing model file: {path}')
    OUTPUT.mkdir(exist_ok=True)
    print('Loading Kokoro model...')
    kokoro = Kokoro(str(MODEL), str(VOICES_FILE))
    available = set(kokoro.get_voices())
    errors = []
    for voice in VOICES:
        try:
            if voice not in available:
                raise ValueError(f'Voice not in local voice file: {voice}')
            print(f'Generating {voice}...', flush=True)
            start = perf_counter()
            samples, sr = kokoro.create(TEXT, voice=voice, speed=1.0, lang='en-us')
            if len(samples) == 0 or sr <= 0:
                raise RuntimeError('Empty or invalid audio')
            path = OUTPUT / f'{voice}.wav'
            sf.write(str(path), samples, sr, subtype='PCM_16')
            print(f'  {path.name}: {len(samples)/sr:.2f}s audio, {perf_counter()-start:.2f}s elapsed')
        except Exception as exc:
            errors.append(voice)
            print(f'  ERROR {voice}: {exc}')
    print(f'Output: {OUTPUT}')
    if errors:
        raise SystemExit('Failed voices: ' + ', '.join(errors))
    print('DONE: 4 WAV files generated.')


if __name__ == '__main__':
    main()
