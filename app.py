import csv
import io
import json
import os
import socket
import subprocess
import threading
import time
import tkinter as tk
import winsound
try:
    import pystray
    from PIL import Image, ImageDraw
except ImportError:
    pystray = None
from tkinter import filedialog, messagebox, ttk


def all_selected_apps_closed(selected_pids, running_pids, armed):
    return armed and bool(selected_pids) and selected_pids.isdisjoint(running_pids)


def newly_closed_apps(selected_pids, running_pids, already_reported):
    return (selected_pids - running_pids) - already_reported


def filter_processes(processes, search):
    search = search.strip().casefold()
    return [item for item in processes if not search or search in item[0].casefold()]


def inactivity_reached(idle_seconds, limit=600):
    return idle_seconds >= limit


def internet_failure_reached(failures, limit=3):
    return failures >= limit


def running_processes():
    result = subprocess.run(
        ["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True,
        encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW,
    )
    rows = []
    for row in csv.reader(io.StringIO(result.stdout)):
        if len(row) >= 2 and row[1].isdigit():
            rows.append((row[0], int(row[1])))
    return sorted(rows, key=lambda item: (item[0].lower(), item[1]))


def has_internet():
    try:
        with socket.create_connection(("1.1.1.1", 53), timeout=2):
            return True
    except OSError:
        return False


class ShutdownTimer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Timer de desligamento")
        self.geometry("700x640")
        self.minsize(620, 520)
        self.monitoring = False
        self.deadline = None
        self.selected_pids = set()
        self.reported_closed_pids = set()
        self.warning_left = None
        self.internet_failures = 0
        self.internet_checking = False
        self.internet_was_online = True
        self.activity_idle_since = None
        self.activity_last_cpu = None
        self.activity_last_check = 0
        self.process_rows = []
        self.all_process_rows = []
        self.status = tk.StringVar(value="Pronto")
        self.search = tk.StringVar()
        self.timer_minutes = tk.IntVar(value=60)
        self.warning_seconds = tk.IntVar(value=30)
        self.watch_internet = tk.BooleanVar()
        self.watch_internet_immediate = tk.BooleanVar()
        self.sound_internet = tk.BooleanVar()
        self.watch_apps = tk.BooleanVar()
        self.watch_activity = tk.BooleanVar()
        self.activity_minutes = tk.IntVar(value=10)
        self.use_timer = tk.BooleanVar(value=False)
        self.tray = None
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        self._build()
        self.refresh_processes()
        self.after(1000, self.tick)

    def _build(self):
        pad = {"padx": 12, "pady": 6}
        timer = ttk.LabelFrame(self, text="Desligamento programado")
        timer.pack(fill="x", **pad)
        ttk.Checkbutton(timer, text="Ativar desligamento automático", variable=self.use_timer).grid(row=0, column=0, padx=8, pady=8)
        ttk.Label(timer, text="Minutos:").grid(row=0, column=1, padx=4)
        ttk.Spinbox(timer, from_=1, to=10080, textvariable=self.timer_minutes, width=8).grid(row=0, column=2)
        ttk.Label(timer, text="Aviso antes de desligar (segundos):").grid(row=0, column=3, padx=8)
        ttk.Spinbox(timer, from_=5, to=600, textvariable=self.warning_seconds, width=8).grid(row=0, column=4)

        rules = ttk.LabelFrame(self, text="Gatilhos")
        rules.pack(fill="x", **pad)
        ttk.Checkbutton(rules, text="Desligar se perder a conexão com a internet (3 tentativas)", variable=self.watch_internet).pack(anchor="w", padx=8, pady=4)
        ttk.Checkbutton(rules, text="Desligar na primeira perda de conexão (mesmo momentânea)", variable=self.watch_internet_immediate).pack(anchor="w", padx=8, pady=4)
        ttk.Checkbutton(rules, text="Somente avisar se houver qualquer falha momentânea da internet", variable=self.sound_internet).pack(anchor="w", padx=8, pady=4)
        ttk.Checkbutton(rules, text="Monitorar aplicativos: avisar quando um fechar e desligar só quando todos fecharem", variable=self.watch_apps).pack(anchor="w", padx=8, pady=4)
        activity = ttk.Frame(rules)
        activity.pack(fill="x", padx=8, pady=4)
        ttk.Checkbutton(activity, text="Desligar quando Claude Code/Codex ficar inativo por", variable=self.watch_activity).pack(side="left")
        ttk.Spinbox(activity, from_=1, to=240, textvariable=self.activity_minutes, width=5).pack(side="left", padx=5)
        ttk.Label(activity, text="minutos").pack(side="left")

        apps = ttk.LabelFrame(self, text="Aplicativos abertos (Ctrl/Shift para selecionar vários)")
        apps.pack(fill="both", expand=True, **pad)
        search_frame = ttk.Frame(apps)
        search_frame.pack(fill="x", padx=8, pady=(6, 0))
        ttk.Label(search_frame, text="Buscar por nome:").pack(side="left")
        search_entry = ttk.Entry(search_frame, textvariable=self.search)
        search_entry.pack(side="left", fill="x", expand=True, padx=6)
        self.search.trace_add("write", lambda *_: self.apply_filter())
        frame = ttk.Frame(apps)
        frame.pack(fill="both", expand=True, padx=8, pady=6)
        self.listbox = tk.Listbox(frame, selectmode="extended", exportselection=False)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        buttons = ttk.Frame(apps)
        buttons.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(buttons, text="Atualizar lista", command=self.refresh_processes).pack(side="left")
        ttk.Button(buttons, text="Abrir aplicativo...", command=self.open_app).pack(side="left", padx=6)
        ttk.Button(buttons, text="Fechar selecionados", command=self.close_apps).pack(side="left")

        actions = ttk.Frame(self)
        actions.pack(fill="x", **pad)
        ttk.Button(actions, text="Iniciar monitoramento", command=self.start_monitoring).pack(side="left")
        ttk.Button(actions, text="Cancelar", command=self.cancel).pack(side="left", padx=8)
        ttk.Label(actions, textvariable=self.status, font=("Segoe UI", 10, "bold")).pack(side="right")

    def refresh_processes(self):
        chosen = {self.process_rows[i][1] for i in self.listbox.curselection()} if self.process_rows else set()
        try:
            self.all_process_rows = running_processes()
        except OSError as exc:
            messagebox.showerror("Erro", f"Não foi possível listar os aplicativos:\n{exc}")
            return
        self.render_processes(chosen)

    def apply_filter(self):
        chosen = {self.process_rows[i][1] for i in self.listbox.curselection()} if self.process_rows else set()
        self.render_processes(chosen)

    def render_processes(self, chosen=None):
        chosen = chosen or set()
        self.process_rows = filter_processes(self.all_process_rows, self.search.get())
        self.listbox.delete(0, "end")
        for index, (name, pid) in enumerate(self.process_rows):
            self.listbox.insert("end", f"{name}   (PID {pid})")
            if pid in chosen:
                self.listbox.selection_set(index)

    def selected_now(self):
        return {self.process_rows[i][1] for i in self.listbox.curselection()}

    def start_monitoring(self):
        if pystray is None:
            messagebox.showerror("Dependência ausente", "Instale a bandeja do Windows com:\npython -m pip install pystray")
            return
        try:
            minutes = self.timer_minutes.get()
            warning = self.warning_seconds.get()
            activity_minutes = self.activity_minutes.get()
            if (self.use_timer.get() and minutes < 1) or warning < 5 or (self.watch_activity.get() and activity_minutes < 1):
                raise ValueError
        except (tk.TclError, ValueError):
            messagebox.showwarning("Valor inválido", "Use ao menos 1 minuto e 5 segundos de aviso.")
            return
        selected = self.selected_now()
        if self.watch_apps.get() and not selected:
            messagebox.showwarning("Seleção necessária", "Selecione ao menos um aplicativo para monitorar.")
            return
        if not any((self.use_timer.get(), self.watch_internet.get(), self.watch_internet_immediate.get(), self.sound_internet.get(), self.watch_apps.get(), self.watch_activity.get())):
            messagebox.showwarning("Opção necessária", "Ative ao menos uma opção de monitoramento.")
            return
        self.selected_pids = selected
        self.reported_closed_pids = set()
        self.deadline = time.monotonic() + minutes * 60 if self.use_timer.get() else None
        self.internet_failures = 0
        self.internet_was_online = True
        self.activity_idle_since = None
        self.activity_last_cpu = None
        self.activity_last_check = 0
        self.warning_left = None
        self.monitoring = True
        self.status.set(f"Ativo — timer de {minutes} min" if self.deadline else "Monitoramento ativo")
        self.hide_to_tray()

    def tray_image(self):
        image = Image.new("RGB", (64, 64), "#1769aa")
        draw = ImageDraw.Draw(image)
        draw.ellipse((12, 12, 52, 52), fill="#ffffff")
        draw.rectangle((29, 20, 35, 44), fill="#1769aa")
        return image

    def hide_to_tray(self):
        if pystray is None:
            self.withdraw()
            return
        self.withdraw()
        if self.tray is None:
            menu = pystray.Menu(
                pystray.MenuItem("Abrir", lambda icon, item: self.after(0, self.show_from_tray)),
                pystray.MenuItem("Cancelar monitoramento", lambda icon, item: self.after(0, self.cancel)),
                pystray.MenuItem("Sair de verdade", lambda icon, item: self.after(0, self.exit_app)),
            )
            self.tray = pystray.Icon("timer_desligamento", self.tray_image(), "Timer de desligamento", menu)
            threading.Thread(target=self.tray.run, daemon=True).start()

    def show_from_tray(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def exit_app(self):
        self.monitoring = False
        if self.tray:
            self.tray.stop()
            self.tray = None
        self.destroy()

    def cancel(self):
        self.monitoring = False
        self.deadline = None
        self.warning_left = None
        subprocess.run(["shutdown", "/a"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        self.status.set("Cancelado")

    def start_warning(self, reason):
        if self.warning_left is not None:
            return
        self.warning_left = max(5, self.warning_seconds.get())
        self.status.set(f"{reason} — desligando em {self.warning_left}s")
        self.sound_alert()

    def sound_alert(self):
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)

    def tick(self):
        if self.monitoring:
            if self.warning_left is not None:
                self.warning_left -= 1
                if self.warning_left <= 0:
                    self.status.set("Desligando...")
                    subprocess.Popen(["shutdown", "/s", "/t", "0"], creationflags=subprocess.CREATE_NO_WINDOW)
                    self.monitoring = False
                else:
                    self.status.set(f"AVISO: desligando em {self.warning_left}s — clique Cancelar para impedir")
            else:
                self.check_rules()
        self.after(1000, self.tick)

    def check_rules(self):
        if self.deadline and time.monotonic() >= self.deadline:
            self.start_warning("Tempo programado encerrado")
            return
        if self.watch_apps.get():
            running = {pid for _, pid in running_processes()}
            closed_now = newly_closed_apps(self.selected_pids, running, self.reported_closed_pids)
            if closed_now:
                self.reported_closed_pids.update(closed_now)
                self.sound_alert()
                self.status.set(f"Aviso: {len(closed_now)} aplicativo(s) monitorado(s) fecharam")
            if all_selected_apps_closed(self.selected_pids, running, armed=True):
                self.start_warning("Todos os aplicativos monitorados foram fechados")
                return
        if (self.watch_internet.get() or self.watch_internet_immediate.get() or self.sound_internet.get()) and not self.internet_checking:
            self.internet_checking = True
            threading.Thread(target=self._check_internet_thread, daemon=True).start()
        if self.watch_activity.get() and time.monotonic() - self.activity_last_check >= 10:
            self.activity_last_check = time.monotonic()
            self.check_activity()
        remaining = max(0, int(self.deadline - time.monotonic())) if self.deadline else 0
        self.status.set(f"Ativo — {remaining // 60:02d}:{remaining % 60:02d} restantes")

    def _check_internet_thread(self):
        online = has_internet()
        self.after(0, self._internet_result, online)

    def _internet_result(self, online):
        self.internet_checking = False
        self.internet_failures = 0 if online else self.internet_failures + 1
        if self.monitoring and self.sound_internet.get() and not online and self.internet_was_online:
            self.sound_alert()
            self.status.set("Aviso: falha momentânea da internet")
        self.internet_was_online = online
        if self.monitoring and self.watch_internet_immediate.get() and not online:
            self.start_warning("Conexão com a internet perdida")
            return
        if self.monitoring and internet_failure_reached(self.internet_failures):
            if self.watch_internet.get():
                self.start_warning("Conexão com a internet perdida")

    def check_activity(self):
        try:
            command = "Get-Process | Where-Object {$_.ProcessName -match '^(claude|codex)'} | Select-Object ProcessName,Id,CPU | ConvertTo-Json -Compress"
            result = subprocess.run(["powershell", "-NoProfile", "-Command", command], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
            data = result.stdout.strip()
            snapshot = {} if not data else json.loads(data)
            if isinstance(snapshot, dict):
                snapshot = [snapshot]
            current = {int(item["Id"]): float(item.get("CPU") or 0) for item in snapshot if item.get("Id") is not None}
        except (OSError, ValueError, TypeError, KeyError):
            return
        if not current:
            self.activity_idle_since = None
            self.activity_last_cpu = None
            return
        now = time.monotonic()
        if self.activity_last_cpu is None or current != self.activity_last_cpu:
            self.activity_idle_since = now
            self.activity_last_cpu = current
            return
        if self.activity_idle_since is not None and inactivity_reached(now - self.activity_idle_since, self.activity_minutes.get() * 60):
            self.start_warning("Claude Code/Codex está inativo")

    def open_app(self):
        path = filedialog.askopenfilename(title="Escolha o aplicativo", filetypes=[("Aplicativos", "*.exe *.bat *.cmd"), ("Todos", "*.*")])
        if path:
            try:
                os.startfile(path)
                self.after(1200, self.refresh_processes)
            except OSError as exc:
                messagebox.showerror("Erro", f"Não foi possível abrir:\n{exc}")

    def close_apps(self):
        pids = self.selected_now()
        if not pids:
            messagebox.showinfo("Seleção", "Selecione ao menos um aplicativo.")
            return
        names = [name for name, pid in self.process_rows if pid in pids]
        if not messagebox.askyesno("Confirmar", "Fechar: " + ", ".join(names) + "?"):
            return
        for pid in pids:
            subprocess.run(["taskkill", "/pid", str(pid), "/t"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        self.after(800, self.refresh_processes)


if __name__ == "__main__":
    ShutdownTimer().mainloop()
