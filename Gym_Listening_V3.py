"""Gym Listening V3: local renderer and Windows desktop UI."""
import argparse, asyncio, hashlib, json, math, os, queue, re, subprocess, tempfile, threading, time, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RATE = 24000
DEFAULT = dict(engine='Kokoro ONNX', speaker1='am_fenrir', speaker2='am_michael', speed=1.0, pause=0.45, subtitle='Off', formats=['mp3','mp4','srt','txt'])
VOICES = {'Kokoro ONNX':['am_fenrir','am_michael','af_heart','af_bella'], 'Edge TTS':['en-US-GuyNeural','en-US-ChristopherNeural','en-US-JennyNeural','en-US-AriaNeural']}
class Cancelled(Exception): pass

def load_lesson(path):
    d=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if d.get('schema_version')!=1 or not re.fullmatch(r'W\d{2}-D\d{2}',d.get('lesson_id','')): raise ValueError('Invalid schema_version or lesson_id')
    if not isinstance(d.get('voices'),dict) or not d['voices'] or not isinstance(d.get('turns'),list) or not d['turns']: raise ValueError('Missing voices or turns')
    if not all(isinstance(k,str) and isinstance(v,str) for k,v in d['voices'].items()): raise ValueError('Invalid voices')
    target=d.get('target_minutes')
    if target is not None and (not isinstance(target,list) or len(target)!=2 or not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>=0 for v in target) or target[0]>target[1]): raise ValueError('Invalid target_minutes')
    for i,t in enumerate(d['turns'],1):
        if not isinstance(t,dict): raise ValueError(f'Invalid turn {i}')
        if t.get('speaker') not in d['voices'] or not all(isinstance(t.get(k),str) and t[k].strip() for k in ('scene','en','vi')): raise ValueError(f'Invalid turn {i}')
        for k,lo,hi in [('speed',.7,1.3),('pause',0,15)]:
            v=t.get(k,1 if k=='speed' else .45)
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi: raise ValueError(f'Invalid {k} at turn {i}')
    return d

def stamp(frames):
    ms=round(frames*1000/RATE); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def write_texts(folder,base,cues,voices):
    for lang in ('EN','VI','Bilingual'):
        blocks=[]
        for i,(start,end,t) in enumerate(cues,1):
            en=' '.join(t['en'].split()); vi=' '.join(t['vi'].split()); text=en if lang=='EN' else vi if lang=='VI' else en+'\n'+vi
            blocks.append(f'{i}\n{stamp(start)} --> {stamp(end)}\n{text}\n')
        (folder/f'{base}_{lang}.srt').write_text('\n'.join(blocks),encoding='utf-8')
    for lang,key in [('Transcript_EN','en'),('Translation_VI','vi')]:
        lines=[base,'Synthetic speech; fictional dialogue.','']; scene=None
        for start,end,t in cues:
            if scene!=t['scene']: scene=t['scene']; lines.extend(['',scene,''])
            lines.append(f'[{stamp(start)} - {stamp(end)}] {voices[t["speaker"]]}: {t[key]}')
        (folder/f'{base}_{lang}.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')

def check(cancel):
    if cancel.is_set(): raise Cancelled('Cancelled')

def ff_run(exe,args,cancel):
    check(cancel)
    with tempfile.TemporaryFile() as err:
        p=subprocess.Popen([str(exe),'-nostdin','-hide_banner','-loglevel','error','-y',*map(str,args)],stdout=subprocess.DEVNULL,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            while p.poll() is None:
                if cancel.wait(.15): raise Cancelled('Cancelled')
            if p.returncode: err.seek(0); raise RuntimeError(err.read().decode(errors='replace')[-3000:])
        finally:
            if p.poll() is None: p.kill(); p.wait()

def ffmpeg_path():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

class Provider:
    def __init__(self,engine,cancel):
        self.engine=engine; self.cancel=cancel
        if engine=='Kokoro ONNX':
            from kokoro_onnx import Kokoro
            paths=[ROOT/'kokoro-v1.0.onnx',ROOT/'voices-v1.0.bin']
            for p in paths:
                if not p.is_file(): raise FileNotFoundError(p)
            self.model=Kokoro(*map(str,paths))
            from importlib.metadata import version
            self.identity=[engine,version('kokoro-onnx'),[(str(p),p.stat().st_size,p.stat().st_mtime_ns) for p in paths]]
        elif engine=='Edge TTS':
            import edge_tts
            self.edge=edge_tts
            from importlib.metadata import version
            self.identity=[engine,version('edge-tts')]
        else: raise ValueError('Unknown engine')
    def synth(self,text,voice,speed):
        check(self.cancel)
        if self.engine=='Kokoro ONNX': return self.model.create(text,voice=voice,speed=speed,lang='en-us')
        import soundfile as sf
        with tempfile.TemporaryDirectory() as tmp:
            mp3=Path(tmp)/'speech.mp3'; wav=Path(tmp)/'speech.wav'
            async def run():
                task=asyncio.create_task(self.edge.Communicate(text,voice,rate=f'{round((speed-1)*100):+d}%').save(str(mp3)))
                try:
                    while not task.done():
                        check(self.cancel); await asyncio.sleep(.1)
                    await task
                finally:
                    if not task.done(): task.cancel(); await asyncio.gather(task,return_exceptions=True)
            asyncio.run(run()); ff_run(ffmpeg_path(),['-i',mp3,'-ac','1','-ar',RATE,wav],self.cancel)
            return sf.read(wav,dtype='float32')

def clean_text(text):
    # Conservative: keep wording and punctuation; normalize whitespace only.
    return ' '.join(text.split())

def resolve_voices(data,cfg):
    roles=list(data['voices']); return {r:cfg['speaker1'] if i==0 else cfg['speaker2'] if i==1 else (data['voices'][r] if data['voices'][r] in VOICES[cfg['engine']] else cfg['speaker2']) for i,r in enumerate(roles)}

def render(data,cfg,output,cancel,progress,provider_factory=Provider,ffmpeg=None):
    import numpy as np
    formats=set(cfg['formats']); voices=resolve_voices(data,cfg)
    if not formats or not formats<=set(['mp3','mp4','wav','srt','txt']): raise ValueError('Select valid output formats')
    progress(0,'Loading model...'); provider=provider_factory(cfg['engine'],cancel)
    cache=ROOT/'cache'; cache.mkdir(exist_ok=True)
    mode='SAMPLE' if 'sample' in str(data.get('mode','')).lower() else 'FULL'
    base=data['lesson_id']+'_Gym_'+mode; cues=[]; cursor=0; count=len(data['turns']); start_time=time.monotonic()
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    # Render into a staging directory, publish only after all encodes succeed.
    with tempfile.TemporaryDirectory(prefix='.render_',dir=output) as tmp:
        work=Path(tmp); wav=work/f'{base}.wav'
        with wave.open(str(wav),'wb') as writer:
            writer.setparams((1,2,RATE,0,'NONE','not compressed'))
            for i,t in enumerate(data['turns'],1):
                check(cancel); text=clean_text(t['en']); voice=voices[t['speaker']]; speed=round(max(.7,min(1.3,t.get('speed',1)*cfg['speed'])),3)
                key=hashlib.sha256(json.dumps([provider.identity,text,voice,speed,RATE],ensure_ascii=False).encode()).hexdigest(); cp=cache/(key+'.npy')
                pcm=None; hit=False
                if cp.exists():
                    try:
                        pcm=np.load(cp,allow_pickle=False)
                        if pcm.ndim!=1 or pcm.dtype!=np.dtype('<i2') or not len(pcm): pcm=None
                        else: hit=True
                    except Exception: pcm=None
                if pcm is None:
                    samples,sr=provider.synth(text,voice,speed); samples=np.asarray(samples,dtype=np.float32)
                    if sr!=RATE or samples.ndim!=1 or not len(samples) or not np.isfinite(samples).all(): raise RuntimeError(f'Invalid audio at turn {i}: {sr}')
                    pcm=(np.clip(samples,-1,1)*32767).astype('<i2')
                    with tempfile.NamedTemporaryFile(dir=cache,suffix='.npy',delete=False) as f:
                        temp=Path(f.name); np.save(f,pcm,allow_pickle=False)
                    try: os.replace(temp,cp)
                    finally: temp.unlink(missing_ok=True)
                writer.writeframesraw(pcm.tobytes()); end=cursor+len(pcm); cues.append((cursor,end,t))
                gap=round(t.get('pause',cfg['pause'])*RATE); writer.writeframesraw(bytes(gap*2)); cursor=end+gap
                progress(i/count*85,f'{i}/{count} {voice} — {len(pcm)/RATE:.2f}s'+(' [cache]' if hit else ''))
        duration=cursor/RATE; write_texts(work,base,cues,voices)
        if formats & {'mp3','mp4'}: ffmpeg=ffmpeg or ffmpeg_path()
        if 'mp3' in formats:
            progress(87,'Encoding MP3...'); ff_run(ffmpeg,['-i',wav,'-c:a','libmp3lame','-b:a','96k',work/f'{base}.mp3'],cancel)
        if 'mp4' in formats:
            progress(90,'Encoding MP4 with 3 subtitle tracks...')
            args=['-f','lavfi','-i',f'color=c=0x101827:s=1280x720:r=10:d={duration:.6f}','-i',wav]
            for lang in ['EN','VI','Bilingual']: args+=['-i',work/f'{base}_{lang}.srt']
            args+=['-map','0:v:0','-map','1:a:0','-map','2:s:0','-map','3:s:0','-map','4:s:0','-c:v','libx264','-preset','ultrafast','-crf','24','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-c:s','mov_text']
            for i,(lang,caption,choice) in enumerate([('eng','English','EN'),('vie','Vietnamese','VI'),('und','English + Vietnamese','Bilingual')]): args+= [f'-metadata:s:s:{i}',f'language={lang}',f'-metadata:s:s:{i}',f'handler_name={caption}',f'-disposition:s:{i}','default' if cfg['subtitle']==choice else '0']
            ff_run(ffmpeg,args+['-movflags','+faststart',work/f'{base}.mp4'],cancel)
        check(cancel)
        # Unique output directory prevents overwriting earlier renders.
        dest=output/(time.strftime('%Y%m%d_%H%M%S')+'_'+mode); n=1
        while dest.exists(): dest=output/(time.strftime('%Y%m%d_%H%M%S')+'_'+mode+f'_{n}'); n+=1
        dest.mkdir()
        for f in work.iterdir():
            if f.suffix[1:] in formats: os.replace(f,dest/f.name)
    target=data.get('target_minutes'); note=''
    if isinstance(target,list) and len(target)==2 and not target[0]<=duration/60<=target[1]: note=f' (outside target {target} min)'
    progress(100,f'Done: {duration/60:.2f} min{note}; elapsed {time.monotonic()-start_time:.1f}s'); return dest,duration


def settings():
    try:
        d=json.loads((ROOT/'config.json').read_text(encoding='utf-8-sig')); c={**DEFAULT,**d}
        if c['engine'] not in VOICES or c['subtitle'] not in ['Off','EN','VI','Bilingual'] or not isinstance(c['formats'],list): return DEFAULT.copy()
        return c
    except (OSError,ValueError,TypeError): return DEFAULT.copy()

def gui():
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    root=tk.Tk(); root.title('Gym Listening Generator V3'); root.geometry('760x730'); root.minsize(680,650)
    cfg=settings(); q=queue.Queue(); cancel=threading.Event(); busy=False; last_output=None
    lessons=ROOT/'lessons'; lessons.mkdir(exist_ok=True)
    frame=ttk.Frame(root,padding=18); frame.pack(fill='both',expand=True); frame.columnconfigure(1,weight=1)
    ttk.Label(frame,text='Gym Listening Generator V3',font=('Segoe UI',20,'bold')).grid(row=0,column=0,columnspan=3,sticky='w')
    ttk.Label(frame,text='Local Kokoro • JSON lessons • MP3 / MP4 / subtitles').grid(row=1,column=0,columnspan=3,sticky='w',pady=(0,14))
    lesson=tk.StringVar(); paths={}
    def refresh():
        paths.clear(); paths.update({p.name:p for p in sorted(lessons.glob('*.json'))}); combo.configure(values=list(paths))
        if not lesson.get() and paths: lesson.set(next(iter(paths)))
    def browse():
        f=filedialog.askopenfilename(filetypes=[('JSON lesson','*.json')],initialdir=lessons)
        if f: lesson.set(f)
    def selected(): return paths.get(lesson.get(),Path(lesson.get()))
    ttk.Label(frame,text='Lesson JSON').grid(row=2,column=0,sticky='w'); combo=ttk.Combobox(frame,textvariable=lesson); combo.grid(row=2,column=1,sticky='ew',padx=8); ttk.Button(frame,text='Browse…',command=browse).grid(row=2,column=2,sticky='ew')
    ttk.Button(frame,text='Refresh lessons',command=refresh).grid(row=3,column=2,sticky='ew',pady=4); refresh()
    engine=tk.StringVar(value=cfg['engine']); s1=tk.StringVar(value=cfg['speaker1']); s2=tk.StringVar(value=cfg['speaker2']); speed=tk.StringVar(value=str(cfg['speed'])); pause=tk.StringVar(value=str(cfg['pause'])); sub=tk.StringVar(value=cfg['subtitle'])
    fields=[]
    def choice(row,label,var,values):
        ttk.Label(frame,text=label).grid(row=row,column=0,sticky='w',pady=5); w=ttk.Combobox(frame,textvariable=var,values=values,state='readonly'); w.grid(row=row,column=1,columnspan=2,sticky='ew',padx=8); fields.append(w); return w
    eng=choice(4,'Engine',engine,list(VOICES)); a=choice(5,'Speaker 1 (first JSON role)',s1,VOICES.get(engine.get(),VOICES['Kokoro ONNX'])); b=choice(6,'Speaker 2 (second JSON role)',s2,VOICES.get(engine.get(),VOICES['Kokoro ONNX']))
    def voices_changed(*_):
        vs=VOICES[engine.get()]; a.configure(values=vs); b.configure(values=vs)
        if s1.get() not in vs: s1.set(vs[0])
        if s2.get() not in vs: s2.set(vs[1])
    eng.bind('<<ComboboxSelected>>',voices_changed); voices_changed()
    for row,label,var in [(7,'Speed multiplier (0.8–1.2)',speed),(8,'Fallback pause seconds (0–15)',pause)]:
        ttk.Label(frame,text=label).grid(row=row,column=0,sticky='w',pady=5); w=ttk.Entry(frame,textvariable=var); w.grid(row=row,column=1,columnspan=2,sticky='ew',padx=8); fields.append(w)
    choice(9,'Default subtitle in MP4',sub,['Off','EN','VI','Bilingual'])
    ttk.Label(frame,text='Output formats').grid(row=10,column=0,sticky='w',pady=5); frow=ttk.Frame(frame); frow.grid(row=10,column=1,columnspan=2,sticky='w'); fmt={}
    for name in ['mp3','mp4','wav','srt','txt']:
        fmt[name]=tk.BooleanVar(value=name in cfg['formats']); ttk.Checkbutton(frow,text=name.upper(),variable=fmt[name]).pack(side='left')
    ttk.Label(frame,text='Explicit JSON pauses are preserved. MP4 always embeds all 3 subtitle tracks.',wraplength=680).grid(row=11,column=0,columnspan=3,sticky='w',pady=8)
    def collect():
        c=dict(engine=engine.get(),speaker1=s1.get(),speaker2=s2.get(),speed=float(speed.get()),pause=float(pause.get()),subtitle=sub.get(),formats=[k for k,v in fmt.items() if v.get()])
        if not .8<=c['speed']<=1.2 or not 0<=c['pause']<=15: raise ValueError('Speed or pause outside range')
        if not c['formats']: raise ValueError('Choose at least one output format')
        return c
    def save():
        try: (ROOT/'config.json').write_text(json.dumps(collect(),indent=2),encoding='utf-8'); status.set('Settings saved')
        except Exception as e: messagebox.showerror('Settings',str(e))
    status=tk.StringVar(value='Ready'); bar=ttk.Progressbar(frame,maximum=100); bar.grid(row=13,column=0,columnspan=3,sticky='ew',pady=8); ttk.Label(frame,textvariable=status,wraplength=680).grid(row=14,column=0,columnspan=3,sticky='w')
    log=tk.Text(frame,height=10,wrap='word',state='disabled'); log.grid(row=15,column=0,columnspan=3,sticky='nsew',pady=8); frame.rowconfigure(15,weight=1)
    def report(p,msg): q.put(('progress',p,msg))
    def worker(c,d=None,preview=None):
        try:
            if preview:
                import soundfile as sf
                provider=Provider(c['engine'],cancel); samples,sr=provider.synth('Hey, got a minute? I just wanted to check how things are going with the new feature.',preview,c['speed']); check(cancel)
                path=ROOT/'cache'; path.mkdir(exist_ok=True); wav=path/'voice_preview.wav'; sf.write(wav,samples,sr)
                q.put(('preview',wav))
            else:
                result=render(d,c,ROOT/'output'/d['lesson_id'],cancel,report); q.put(('done',result[0]))
        except Cancelled: q.put(('cancelled',))
        except Exception as e: q.put(('error',str(e)))
    def start(preview=None):
        nonlocal busy
        if busy:return
        try:
            c=collect(); d=None if preview else load_lesson(selected())
        except Exception as e: messagebox.showerror('Input error',str(e)); return
        cancel.clear(); busy=True; bar['value']=0; status.set('Working…'); generate.configure(state='disabled'); pv1.configure(state='disabled'); pv2.configure(state='disabled'); stop.configure(state='normal'); threading.Thread(target=worker,args=(c,d,preview),daemon=True).start()
    def finish():
        nonlocal busy
        busy=False; generate.configure(state='normal'); pv1.configure(state='normal'); pv2.configure(state='normal'); stop.configure(state='disabled')
    def poll():
        nonlocal last_output
        while True:
            try: m=q.get_nowait()
            except queue.Empty: break
            if m[0]=='progress':
                bar['value']=m[1]; status.set(m[2]); log.configure(state='normal'); log.insert('end',m[2]+'\n'); log.see('end'); log.configure(state='disabled')
            else:
                finish()
                if m[0]=='done': last_output=m[1]; status.set('Done — '+str(last_output)); open_btn.configure(state='normal')
                elif m[0]=='preview':
                    try:
                        import winsound
                        winsound.PlaySound(str(m[1]),winsound.SND_FILENAME|winsound.SND_ASYNC); status.set('Playing preview')
                    except ImportError: status.set('Preview saved: '+str(m[1]))
                elif m[0]=='cancelled': status.set('Cancelled; no new output published')
                else: status.set('Error: '+m[1]); messagebox.showerror('Render error',m[1])
        root.after(100,poll)
    buttons=ttk.Frame(frame); buttons.grid(row=12,column=0,columnspan=3,sticky='ew',pady=6)
    generate=ttk.Button(buttons,text='Generate',command=start); generate.pack(side='left',padx=2)
    stop=ttk.Button(buttons,text='Cancel',command=lambda:(cancel.set(),status.set('Stopping after current synthesis…')),state='disabled'); stop.pack(side='left',padx=2)
    pv1=ttk.Button(buttons,text='Preview 1',command=lambda:start(s1.get())); pv1.pack(side='left',padx=2)
    pv2=ttk.Button(buttons,text='Preview 2',command=lambda:start(s2.get())); pv2.pack(side='left',padx=2)
    ttk.Button(buttons,text='Save settings',command=save).pack(side='left',padx=2)
    open_btn=ttk.Button(buttons,text='Open output',command=lambda:os.startfile(str(last_output)),state='disabled'); open_btn.pack(side='left',padx=2)
    def close():
        if busy: messagebox.showinfo('Busy','Cancel the current job and wait before closing.'); return
        root.destroy()
    root.protocol('WM_DELETE_WINDOW',close); root.after(100,poll); root.mainloop()

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--lesson',type=Path); p.add_argument('--dry-run',action='store_true'); p.add_argument('--output-dir',type=Path); args=p.parse_args()
    if args.lesson is None:
        if args.dry_run: p.error('--dry-run requires --lesson')
        gui(); return
    d=load_lesson(args.lesson); print(f'{d["lesson_id"]}: {len(d["turns"])} turns; {sum(len(t["en"].split()) for t in d["turns"])} words')
    if not args.dry_run: render(d,settings(),args.output_dir or ROOT/'output'/d['lesson_id'],threading.Event(),lambda p,s:print(s,flush=True))
if __name__=='__main__': main()
