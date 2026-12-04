"""Tk desktop controls. Worker readers only publish events into the queue."""

import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from gym_listening.domain.resources import CpuResources
from gym_listening.domain.settings import VOICES, Settings
from gym_listening.infrastructure.hardware.selection import PROFILES
from gym_listening.infrastructure.storage.preferences import Preferences


class Desktop:
    def __init__(self, window, lessons, store, make_selection, validate_lesson,
                 *, runtime=None, resources=None, choose_python=None, loaded=None):
        self.window = window
        self.lessons = lessons
        self.store = store
        self.make_selection = make_selection
        self.validate_lesson = validate_lesson
        prefs, notice = store.load() if loaded is None else loaded
        settings = prefs.settings
        limits = resources or prefs.resources
        self.events = queue.Queue()
        self.active = None
        self.closing = False
        self.last_output = None
        self.preview_file = None
        self.fields = []
        self.values = {}
        window.title("Gym Listening Generator V4")
        panel = ttk.Frame(window, padding=14)
        panel.pack(fill="both", expand=True)
        panel.columnconfigure(1, weight=1)
        panel.rowconfigure(9, weight=1)
        window.columnconfigure(0, weight=1)

        def field(parent, row, col, label, name, value, options=None):
            ttk.Label(parent, text=label).grid(row=row, column=col, sticky="w", padx=4, pady=3)
            var = tk.StringVar(window, value=value)
            self.values[name] = var
            if options is None:
                widget = ttk.Entry(parent, textvariable=var, width=14)
            else:
                widget = ttk.Combobox(parent, textvariable=var, values=options, width=18, state="readonly")
            widget.grid(row=row, column=col + 1, sticky="ew", padx=4, pady=3)
            self.fields.append((widget, "normal" if options is None else "readonly"))
            return widget

        def button(parent, label, command):
            widget = ttk.Button(parent, text=label, command=command)
            widget.pack(side="left", padx=3, pady=2)
            self.fields.append((widget, "normal"))
            return widget

        self.lesson_box = field(panel, 0, 0, "Lesson JSON", "lesson", "", ())
        actions = ttk.Frame(panel)
        actions.grid(row=0, column=2, sticky="e")
        button(actions, "Browse…", self.browse)
        button(actions, "Refresh", self.refresh)

        audio = ttk.LabelFrame(panel, text="Speech and output", padding=7)
        audio.grid(row=1, column=0, columnspan=3, sticky="ew", pady=5)
        for col in (1, 3):
            audio.columnconfigure(col, weight=1)
        engine = field(audio, 0, 0, "Engine", "engine", settings.engine, tuple(VOICES))
        self.voices = [field(audio, 1, col, f"Speaker {i}", f"speaker{i}",
                             getattr(settings, f"speaker{i}"), VOICES[settings.engine])
                       for i, col in enumerate((0, 2), 1)]
        engine.bind("<<ComboboxSelected>>", self.change_engine)
        field(audio, 0, 2, "MP4 subtitles", "subtitle", settings.subtitle, ("Off", "EN", "VI", "Bilingual"))
        field(audio, 2, 0, "Speed (0.8–1.2)", "speed", settings.speed)
        field(audio, 2, 2, "Pause (0–15 s)", "pause", settings.pause)
        formats = ttk.Frame(audio)
        formats.grid(row=3, column=0, columnspan=4, sticky="w")
        self.formats = {}
        for name in ("mp3", "mp4", "wav", "srt", "txt"):
            var = tk.BooleanVar(window, value=name in settings.formats)
            self.formats[name] = var
            widget = ttk.Checkbutton(formats, text=name.upper(), variable=var)
            widget.pack(side="left", padx=4)
            self.fields.append((widget, "normal"))

        system = ttk.LabelFrame(panel, text="Runtime", padding=7)
        system.grid(row=2, column=0, columnspan=3, sticky="ew", pady=5)
        for col in (1, 3):
            system.columnconfigure(col, weight=1)
        field(system, 0, 0, "Profile", "runtime", runtime or prefs.runtime, PROFILES)
        self.priority = tk.BooleanVar(window, value=limits.below_normal)
        priority = ttk.Checkbutton(system, text="Below-normal worker priority", variable=self.priority)
        priority.grid(row=0, column=2, columnspan=2, sticky="w")
        self.fields.append((priority, "normal"))
        field(system, 1, 0, "Inference threads", "inference", limits.inference_threads)
        field(system, 1, 2, "FFmpeg threads", "ffmpeg", limits.ffmpeg_threads)

        controls = ttk.Frame(panel)
        controls.grid(row=3, column=0, columnspan=3, sticky="w")
        self.generate = button(controls, "Generate", lambda: self.start("generate"))
        button(controls, "Preview 1", lambda: self.start("preview1"))
        button(controls, "Preview 2", lambda: self.start("preview2"))
        button(controls, "Check runtime", lambda: self.start("probe"))
        self.stop = ttk.Button(controls, text="Cancel", command=self.cancel, state="disabled")
        self.stop.pack(side="left", padx=3)
        files = ttk.Frame(panel)
        files.grid(row=4, column=0, columnspan=3, sticky="w")
        button(files, "Save settings", self.save)
        if choose_python is not None:
            def select_interpreter():
                exe = filedialog.askopenfilename(parent=window, title="Select a trusted CPU worker Python",
                                                 filetypes=[("Python interpreter", "python.exe")])
                if exe:
                    choose_python(Path(exe))
                    self.note(f"Worker Python for this session: {exe}")
            button(files, "Worker Python…", select_interpreter)
        self.open_button = ttk.Button(files, text="Open output", state="disabled", command=self.open_output)
        self.open_button.pack(side="left", padx=3)
        self.status = tk.StringVar(window, value=notice)
        ttk.Label(panel, textvariable=self.status, wraplength=640).grid(row=6, column=0, columnspan=3, sticky="w")
        self.progress = ttk.Progressbar(panel, maximum=100)
        self.progress.grid(row=7, column=0, columnspan=3, sticky="ew", pady=5)
        self.log = tk.Text(panel, height=8, width=74, state="disabled", wrap="word")
        self.log.grid(row=9, column=0, columnspan=3, sticky="nsew")
        self.refresh()
        self.note(notice)
        window.protocol("WM_DELETE_WINDOW", self.close)
        self.timer = window.after(60, self.poll)

    def note(self, message):
        self.status.set(message)
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def refresh(self):
        paths = sorted(self.lessons.glob("*.json"))
        current = self.values["lesson"].get()
        self.lesson_box.configure(values=[p.name for p in paths])
        if not current or not self.lesson_path().is_file():
            self.values["lesson"].set(paths[0].name if paths else "")

    def browse(self):
        path = filedialog.askopenfilename(parent=self.window, initialdir=self.lessons,
                                          filetypes=[("Lesson JSON", "*.json")])
        if path:
            self.values["lesson"].set(path)

    def lesson_path(self):
        return self.lessons / self.values["lesson"].get()

    def change_engine(self, _event=None):
        voices = VOICES[self.values["engine"].get()]
        for index, widget in enumerate(self.voices):
            widget.configure(values=voices)
            value = self.values[f"speaker{index + 1}"]
            if value.get() not in voices:
                value.set(voices[index])

    def collect(self):
        values = {k: v.get() for k, v in self.values.items()}
        settings = Settings(engine=values["engine"], speaker1=values["speaker1"], speaker2=values["speaker2"],
                            speed=float(values["speed"]), pause=float(values["pause"]), subtitle=values["subtitle"],
                            formats=tuple(k for k, v in self.formats.items() if v.get()))
        limits = CpuResources(int(values["inference"]), int(values["ffmpeg"]), self.priority.get())
        return Preferences(settings, limits, values["runtime"])

    def save(self):
        try:
            self.store.save(self.collect())
            self.note("V4 settings saved")
        except (ValueError, OSError) as exc:
            self.note(str(exc))

    def busy(self, enabled):
        for widget, state in self.fields:
            widget.configure(state="disabled" if enabled else state)
        self.stop.configure(state="normal" if enabled else "disabled")

    def start(self, action):
        if self.active is not None:
            return
        try:
            prefs = self.collect()
        except ValueError as exc:
            self.note(str(exc))
            return
        lesson = self.lesson_path() if action == "generate" else None
        preview = {"preview1": prefs.settings.speaker1, "preview2": prefs.settings.speaker2}.get(action)
        online = prefs.settings.engine == "Edge TTS" and action != "probe"
        if online and not messagebox.askyesno("Edge TTS online", "Send English text to the Edge TTS service?",
                                              parent=self.window):
            return
        self.stop_playback()
        selection = self.make_selection()
        self.active = selection
        self.busy(True)
        self.progress["value"] = 0
        self.note("Checking input…")

        def read():
            try:
                if lesson is not None:
                    self.validate_lesson(lesson)
                settings = Settings() if action == "probe" else prefs.settings
                for event in selection.events(prefs.runtime, lesson=lesson, settings=settings,
                                              resources=prefs.resources, preview_voice=preview, online=online):
                    self.events.put(event)
            except Exception as exc:
                self.events.put(dict(type="failed", message=str(exc)))

        threading.Thread(target=read, daemon=True).start()

    def cancel(self):
        if self.active is not None:
            self.active.cancel()
            self.stop.configure(state="disabled")
            self.note("Cancelling; waiting for the worker…")

    def stop_playback(self):
        if self.preview_file is not None:
            import winsound
            winsound.PlaySound(None, 0)
            self.preview_file.unlink(missing_ok=True)
            self.preview_file = None

    def open_output(self):
        try:
            os.startfile(self.last_output)
        except OSError as exc:
            self.note(str(exc))

    def close(self):
        if self.active is not None:
            self.closing = True
            self.cancel()
        else:
            self.stop_playback()
            self.window.after_cancel(self.timer)
            self.window.destroy()

    def poll(self):
        while not self.events.empty():
            event = self.events.get_nowait()
            kind = event["type"]
            if "percent" in event:
                self.progress["value"] = event["percent"]
            message = event.get("message") or event.get("reason") or kind.replace("_", " ").capitalize()
            if kind == "runtime_selected":
                message = f"Verified {event['selected_runtime']}: {event.get('providers', [])}"
            elif kind == "started":
                message = f"Worker: {event['priority']}, FFmpeg threads: {event['ffmpeg_threads']}"
            elif kind == "session":
                message = f"Session: {event['providers']}; intra/inter threads: {event['intra_threads']}/{event['inter_threads']}"
            if kind in ("completed", "cancelled", "failed"):
                self.active = None
                self.busy(False)
                if "directory" in event:
                    self.last_output = Path(event["directory"])
                    self.open_button.configure(state="normal")
                    message = f"Done: {self.last_output}"
                if "preview" in event:
                    import winsound
                    self.preview_file = Path(event["preview"])
                    if not self.closing:
                        try:
                            winsound.PlaySound(str(self.preview_file), winsound.SND_FILENAME | winsound.SND_ASYNC)
                            message = "Playing voice preview"
                        except (OSError, RuntimeError) as exc:
                            message = f"Preview saved at {self.preview_file}. Playback failed: {exc}"
                if self.closing:
                    self.close()
                    return
            self.note(message)
        self.timer = self.window.after(60, self.poll)

