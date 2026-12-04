"""Experimental local Kokoro dialogue renderer. No paid API. Run in Python 3.12 venv."""
import argparse
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter
import wave

ROOT = Path(__file__).resolve().parent
DEFAULT_LESSON = ROOT / 'W01-D01_Dialogue_SAMPLE.json'
RATE = 24000


def load_lesson(path):
    d = json.loads(path.read_text(encoding='utf-8-sig'))
    if d['schema_version'] != 1 or not re.fullmatch(r'W\d{2}-D\d{2}', d['lesson_id']):
        raise ValueError('Invalid schema or lesson ID')
    if not d['turns'] or not d['voices']:
        raise ValueError('Empty lesson')
    for t in d['turns']:
        if t['speaker'] not in d['voices'] or not all(isinstance(t[k],str) and t[k].strip() for k in ('scene','en','vi')):
            raise ValueError(f'Invalid turn: {t}')
        if not math.isfinite(t['speed']) or not 0.7 <= t['speed'] <= 1.3 or not math.isfinite(t['pause']) or not 0 <= t['pause'] <= 15:
            raise ValueError('Invalid speed or pause')
    return d


def stamp(frames):
    ms = round(frames * 1000 / RATE)
    h, ms = divmod(ms,3600000); m, ms = divmod(ms,60000); s, ms = divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def write_texts(folder, base, cues, voices):
    for lang in ('EN','VI','Bilingual'):
        blocks=[]
        for i,(start,end,t) in enumerate(cues,1):
            text = t['en'] if lang=='EN' else t['vi'] if lang=='VI' else t['en']+'\n'+t['vi']
            blocks.append(f'{i}\n{stamp(start)} --> {stamp(end)}\n{text}\n')
        (folder/f'{base}_{lang}.srt').write_text('\n'.join(blocks),encoding='utf-8')
    for lang,key in [('Transcript_EN','en'),('Translation_VI','vi')]:
        lines=[base,'Synthetic dialogue; fictional speakers and details.','']
        scene=None
        for start,end,t in cues:
            if scene!=t['scene']:
                scene=t['scene']; lines.extend(['',scene,''])
            lines.append(f'[{stamp(start)} - {stamp(end)}] {voices[t["speaker"]]}: {t[key]}')
        (folder/f'{base}_{lang}.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')


def render(data,output,ffmpeg,synth):
    import numpy as np
    base=data['lesson_id']+'_Kokoro_Dialogue_SAMPLE'
    cues=[]; cursor=0; started=perf_counter()
    with tempfile.TemporaryDirectory(prefix='kokoro_dialogue_') as tmp:
        work=Path(tmp); wav=work/f'{base}.wav'
        with wave.open(str(wav),'wb') as writer:
            writer.setparams((1,2,RATE,0,'NONE','not compressed'))
            for i,t in enumerate(data['turns'],1):
                voice=data['voices'][t['speaker']]
                samples,sr=synth(t['en'],voice,t['speed'])
                samples=np.asarray(samples,dtype=np.float32)
                if sr!=RATE or samples.ndim!=1 or not len(samples) or not np.isfinite(samples).all():
                    raise RuntimeError(f'Invalid audio: turn {i}, rate={sr}, shape={samples.shape}')
                # Fixed gain for both speakers; preserve speech dynamics and full word boundaries.
                pcm=(np.clip(samples,-1,1)*32767).astype('<i2')
                writer.writeframesraw(pcm.tobytes())
                end=cursor+len(pcm); cues.append((cursor,end,t))
                gap=round(t['pause']*RATE); writer.writeframesraw(bytes(gap*2)); cursor=end+gap
                print(f'[{i}/{len(data["turns"])}] {voice}: {len(pcm)/RATE:.2f}s',flush=True)
        duration=cursor/RATE
        with wave.open(str(wav),'rb') as w:
            if w.getnframes()!=cursor: raise RuntimeError('WAV frame mismatch')
        write_texts(work,base,cues,data['voices'])
        def ff(*args):
            subprocess.run([str(ffmpeg),'-nostdin','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)
        ff('-i',wav,'-c:a','libmp3lame','-b:a','96k',work/f'{base}.mp3')
        print('Encoding MP4 (3 selectable subtitle tracks)...',flush=True)
        ff('-f','lavfi','-i',f'color=c=0x101827:s=1280x720:r=10:d={duration:.6f}',
            '-i',wav,'-i',work/f'{base}_EN.srt','-i',work/f'{base}_VI.srt','-i',work/f'{base}_Bilingual.srt',
            '-map','0:v:0','-map','1:a:0','-map','2:s:0','-map','3:s:0','-map','4:s:0',
            '-c:v','libx264','-preset','ultrafast','-crf','24','-pix_fmt','yuv420p',
            '-c:a','aac','-b:a','128k','-c:s','mov_text',
            '-metadata:s:a:0','language=eng','-metadata:s:s:0','language=eng','-metadata:s:s:0','handler_name=English',
            '-metadata:s:s:1','language=vie','-metadata:s:s:1','handler_name=Vietnamese',
            '-metadata:s:s:2','language=und','-metadata:s:s:2','handler_name=English + Vietnamese',
            '-disposition:s:0','0','-disposition:s:1','0','-disposition:s:2','0','-movflags','+faststart',work/f'{base}.mp4')
        output.mkdir(parents=True,exist_ok=True)
        for file in work.iterdir(): shutil.copyfile(file,output/file.name)
    print(f'DONE: {len(cues)} turns, 8 files. Actual audio duration: {duration/60:.2f} min ({duration:.1f}s).')
    print(f'Total render time: {perf_counter()-started:.1f}s. Output: {output}')
    if not 180 <= duration <= 300: print('NOTE: sample duration is outside the 3-5 minute target.')
    return duration


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lesson',type=Path,default=DEFAULT_LESSON)
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--output-dir',type=Path)
    args=p.parse_args(); data=load_lesson(args.lesson)
    words=sum(len(t['en'].split()) for t in data['turns']); gaps=sum(t['pause'] for t in data['turns'])
    print(f'{data["lesson_id"]} | {len(data["turns"])} turns | {words} words | {gaps:.1f}s configured gaps')
    print(f'Estimated duration at 150-190 wpm: {(words/190*60+gaps)/60:.2f}-{(words/150*60+gaps)/60:.2f} min')
    if args.dry_run: return
    for path in (ROOT/'kokoro-v1.0.onnx',ROOT/'voices-v1.0.bin'):
        if not path.is_file(): p.exit(1,f'Missing {path}\nExtract the package directly into your KokoroTTS folder.\n')
    try:
        import imageio_ffmpeg
        from kokoro_onnx import Kokoro
    except ImportError as e:
        p.exit(1,f'{e}\nInstall in .venv: .venv\\Scripts\\python.exe -m pip install kokoro-onnx soundfile imageio-ffmpeg\n')
    print('Loading local Kokoro model...',flush=True)
    model=Kokoro(str(ROOT/'kokoro-v1.0.onnx'),str(ROOT/'voices-v1.0.bin'))
    missing=set(data['voices'].values())-set(model.get_voices())
    if missing: raise ValueError(f'Missing voices: {missing}')
    def synth(text,voice,speed): return model.create(text,voice=voice,speed=speed,lang='en-us')
    render(data,args.output_dir or ROOT/(data['lesson_id']+'_Kokoro_Dialogue_SAMPLE'),imageio_ffmpeg.get_ffmpeg_exe(),synth)

if __name__=='__main__': main()
