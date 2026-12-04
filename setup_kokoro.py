"""Windows setup helper. Launch with setup.bat; uses only stdlib before pip."""
from pathlib import Path
import os
import struct
import subprocess
import sys
import time
import traceback
import urllib.request

ROOT = Path(__file__).resolve().parent
BASE = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/'
ASSETS = ('kokoro-v1.0.onnx', 'voices-v1.0.bin')
MARKER = ROOT / '.setup_complete'
LOG = None

def say(message):
    print(message, flush=True)
    if LOG:
        LOG.write(message + '\n')
        LOG.flush()

def run(args):
    say('> ' + subprocess.list2cmdline([str(a) for a in args]))
    env = dict(os.environ, PYTHONUTF8='1', PYTHONUNBUFFERED='1')
    with subprocess.Popen([str(a) for a in args], cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding='utf-8', errors='replace') as proc:
        for line in proc.stdout:
            say(line.rstrip())
        if proc.wait():
            raise RuntimeError('Command failed. See the error above.')

def download(name):
    target = ROOT / name
    if target.exists() and target.stat().st_size > 0:
        say('Using existing ' + name + ' (checked in final smoke test).')
        return
    partial = ROOT / (name + '.part')
    for attempt in range(1, 4):
        try:
            say(f'Downloading {name}, attempt {attempt}/3 ...')
            req = urllib.request.Request(BASE + name, headers={'User-Agent': 'KokoroTTS-Setup/1.0'})
            with urllib.request.urlopen(req, timeout=60) as response, partial.open('wb') as out:
                expected = int(response.headers.get('Content-Length', 0))
                total, last = 0, -1
                while True:
                    block = response.read(1024 * 1024)
                    if not block:
                        break
                    out.write(block)
                    total += len(block)
                    if total // (10 * 1024 * 1024) != last:
                        say(f'  {total / 1024**2:.1f} MiB' + (f' / {expected / 1024**2:.1f} MiB' if expected else ''))
                        last = total // (10 * 1024 * 1024)
            if total == 0 or (expected and total != expected):
                raise RuntimeError('Incomplete download')
            partial.replace(target)
            return
        except Exception as exc:
            partial.unlink(missing_ok=True)
            say(str(exc))
            if attempt == 3:
                raise RuntimeError(f'Cannot download {name}. Check Internet and rerun setup.bat.') from exc
            time.sleep(2)

def main():
    global LOG
    if os.name != 'nt':
        raise RuntimeError('This setup is for Windows. Use setup.bat on your PC.')
    if not ((3, 10) <= sys.version_info[:2] <= (3, 12)) or struct.calcsize('P') != 8:
        raise RuntimeError('Requires Python 3.10-3.12, 64-bit. Recommended: 3.12.')
    (ROOT / 'logs').mkdir(exist_ok=True)
    with (ROOT / 'logs/setup.log').open('w', encoding='utf-8') as log:
        LOG = log
        try:
            MARKER.unlink(missing_ok=True)
            say('[1/5] Checking source and Python environment')
            for name in ('requirements_V3.txt', 'Gym_Listening_V3.py', 'lessons/W01-D01_SAMPLE.json'):
                if not (ROOT / name).is_file():
                    raise RuntimeError('Missing ' + name + '. Extract the whole ZIP first.')
            python = ROOT / '.venv/Scripts/python.exe'
            if not python.exists():
                run([sys.executable, '-m', 'venv', ROOT / '.venv'])
            run([python, '-c', 'import tkinter; r=tkinter.Tk(); r.withdraw(); r.update(); r.destroy()'])
            say('[2/5] Installing dependencies (Internet required)')
            run([python, '-m', 'pip', 'install', '-r', ROOT / 'requirements_V3.txt'])
            run([python, '-m', 'pip', 'check'])
            say('[3/5] Preparing model and voices')
            for name in ASSETS:
                download(name)
            say('[4/5] Testing model, voice, audio and FFmpeg')
            run([python, ROOT / 'verify_setup.py'])
            say('[5/5] Checking sample lesson')
            run([python, ROOT / 'Gym_Listening_V3.py', '--lesson', ROOT / 'lessons/W01-D01_SAMPLE.json', '--dry-run'])
            MARKER.write_text('Setup verified\n', encoding='utf-8')
            say('SUCCESS. Open run.bat. Sample audio: output/setup_test.wav')
        except Exception:
            say(traceback.format_exc())
            say('Setup did not finish. Fix the error and run setup.bat again.')
            say('If an existing model is corrupt, rename that file to .backup before retrying.')
            return 1
        finally:
            LOG = None
    return 0

if __name__ == '__main__':
    sys.exit(main())
