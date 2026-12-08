import datetime as dt
import os
from build import build_exe
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from settings import (
    ACCENT,
    ACCENT_2,
    ACCENT_HOVER,
    APP_NAME,
    APP_VERSION,
    BG,
    BG2,
    BORDER,
    BORDER_SOFT,
    CARD,
    CARD_ALT,
    CYAN,
    GOLD,
    GREEN,
    MAX_TEAMS,
    MODES,
    MUTED,
    ORANGE_TINT,
    PANEL,
    PANEL_ALT,
    PINK,
    PRESETS,
    RED,
    SURFACE,
    TEXT,
    get_app_storage_dir,
)
from storage import TournamentStorage
from exports import TournamentExport
from bracket_view import BracketView
from tournament import TournamentActions


class MatchDeskStudioApp(TournamentStorage, TournamentExport, BracketView, TournamentActions):
    def __init__(self, root, *, demo_mode=False):
        self.root = root
        self.demo_mode = demo_mode
        self.root.title(f"{APP_NAME} v{APP_VERSION}" + (" — [Демо]" if demo_mode else ""))
        self.root.geometry("1440x880")
        self.root.minsize(1120, 720)
        self.root.configure(bg=BG)

        self.teams = []
        self.rounds = []
        self.rr_matches = []
        self.generated_size = 0
        self.bye_count = 0
        self.mode = "single"
        self.tournament_title = "Пятничный микс #4"
        self.lower_rounds = []
        self.team_meta = {}
        self.default_bo = 3

        self._panning = False
        self._fullscreen = False
        self._restoring_history = False
        self.mode_buttons = {}
        self.last_bracket_bounds = (0, 0)
        self.zoom = 1.0
        self.history = []
        self.redo_stack = []
        self._logo_images = {}

        self.app_dir = get_app_storage_dir()
        self.autosave_path = self.app_dir / "autosave.json"

        self.setup_style()
        self.build_ui()
        self.change_mode()
        self.show_welcome()

        self.root.bind_all("<Control-z>", self.undo)
        self.root.bind_all("<Control-y>", self.redo)
        self.root.bind("<Control-Return>", self.request_generate)
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.exit_fullscreen)

        if demo_mode:
            self.root.after(100, self.load_demo_tournament)
        else:
            self.root.after(250, self.offer_autosave_restore)

    def setup_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("PanelAlt.TFrame", background=PANEL_ALT)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Muted.Panel.TLabel", background=PANEL, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Section.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI Semibold", 10))

        style.configure(
            "TG.TCombobox",
            fieldbackground=SURFACE,
            background=SURFACE,
            foreground=TEXT,
            arrowcolor=TEXT,
            bordercolor=BORDER,
            darkcolor=SURFACE,
            lightcolor=SURFACE,
            insertcolor=TEXT,
            padding=5,
        )
        style.map("TG.TCombobox", fieldbackground=[("readonly", SURFACE)], foreground=[("readonly", TEXT)])

        style.configure(
            "TG.TEntry",
            fieldbackground=SURFACE,
            foreground=TEXT,
            insertcolor=TEXT,
            bordercolor=BORDER,
            lightcolor=SURFACE,
            darkcolor=SURFACE,
            padding=7,
        )

    def build_ui(self):
        self.build_header()
        self.build_main()
        self.build_footer()

    def build_header(self):
        header = tk.Frame(self.root, bg=BG, padx=20, pady=14)
        header.pack(fill="x")
        header.grid_columnconfigure(1, weight=1)

        brand_box = tk.Frame(header, bg=BG)
        brand_box.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 16))

        tk.Label(
            brand_box,
            text="🔥 CYBERSPORT",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 14, "bold"),
            bd=0,
            padx=0,
            pady=0,
        ).pack(side="left")
        tk.Label(
            brand_box,
            text=".KING",
            bg=BG,
            fg=ACCENT,
            font=("Segoe UI", 14, "bold"),
            bd=0,
            padx=0,
            pady=0,
        ).pack(side="left")

        title_wrap = tk.Frame(header, bg=BG)
        title_wrap.grid(row=0, column=1, sticky="w")
        tk.Label(
            title_wrap,
            text="ТУРНИРНЫЙ МЕНЕДЖЕР",
            bg=BG,
            fg=MUTED,
            font=("Segoe UI Semibold", 9),
        ).pack(side="left")

        self.lbl_hud_status = tk.Label(
            header,
            text="● БЕСПЛАТНЫЙ ИНСТРУМЕНТ // КИБЕРСПОРТИВНЫЕ СЕТКИ",
            bg=BG,
            fg=ACCENT_2,
            font=("Segoe UI", 8, "bold"),
        )
        self.lbl_hud_status.grid(row=1, column=1, sticky="w", pady=(2, 0))

        right = tk.Frame(header, bg=BG)
        right.grid(row=0, column=2, rowspan=2, sticky="e")
        btns = tk.Frame(right, bg=BG)
        btns.pack(anchor="e")
        for txt, cmd in [
            ("Новый", self.new_tournament),
            ("Сохранить", self.save_tournament),
            ("Загрузить", self.load_tournament),
            ("Экспорт", self.export_menu),
            ("Демо", self.open_demo_mode),
        ]:
            self.make_button(btns, txt, cmd, small=True).pack(side="left", padx=3)

    def build_main(self):
        main = tk.Frame(self.root, bg=BG, padx=16, pady=0)
        main.pack(fill="both", expand=True)
        main.grid_columnconfigure(1, weight=1)
        main.grid_rowconfigure(0, weight=1)

        self.sidebar = tk.Frame(main, bg=PANEL, highlightthickness=1, highlightbackground=BORDER, width=336)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.sidebar.grid_propagate(False)

        self.build_sidebar_actions()
        scroll_area = tk.Frame(self.sidebar, bg=PANEL)
        scroll_area.pack(fill="both", expand=True)
        side_canvas = tk.Canvas(scroll_area, bg=PANEL, highlightthickness=0)
        self.sidebar_canvas = side_canvas
        side_scroll = ttk.Scrollbar(scroll_area, orient="vertical", command=side_canvas.yview)
        side_canvas.configure(yscrollcommand=side_scroll.set)
        side_scroll.pack(side="right", fill="y")
        side_canvas.pack(side="left", fill="both", expand=True)
        self.sidebar_inner = tk.Frame(side_canvas, bg=PANEL)
        self.sidebar_window = side_canvas.create_window((0, 0), window=self.sidebar_inner, anchor="nw")
        self.sidebar_inner.bind("<Configure>", lambda e: self._sync_sidebar_scroll(side_canvas))
        side_canvas.bind("<Configure>", lambda e: side_canvas.itemconfig(self.sidebar_window, width=e.width))

        self.build_sidebar_content()

        self.main_panel = tk.Frame(main, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        self.main_panel.grid(row=0, column=1, sticky="nsew")
        self.main_panel.grid_rowconfigure(1, weight=1)
        self.main_panel.grid_columnconfigure(0, weight=1)

        self.build_bracket_panel()

    def build_sidebar_actions(self):
        self.sidebar_actions = tk.Frame(self.sidebar, bg=PANEL_ALT)
        self.sidebar_actions.pack(side="bottom", fill="x")
        tk.Frame(self.sidebar_actions, bg=BORDER, height=1).pack(fill="x")
        self.generate_button = self.make_button(
            self.sidebar_actions,
            "⚡ СОЗДАТЬ СЕТКУ",
            self.request_generate,
            accent=True,
            big=True,
        )
        self.generate_button.configure(
            takefocus=True,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
        )
        self.generate_button.pack(fill="x", padx=10, pady=(8, 3))
        tk.Label(
            self.sidebar_actions,
            text="Ctrl+Enter  •  от 2 до 64 команд",
            bg=PANEL_ALT,
            fg=MUTED,
            font=("Segoe UI", 8),
        ).pack(pady=(0, 6))

    def build_footer(self):
        footer_wrap = tk.Frame(self.root, bg=BG, padx=20, pady=6)
        footer_wrap.pack(fill="x")

        self.footer = tk.Label(
            footer_wrap,
            text="Готово к проведению матчей",
            bg=BG,
            fg=MUTED,
            anchor="w",
            font=("Segoe UI", 9),
        )
        self.footer.pack(side="left")

        self.lbl_clock = tk.Label(
            footer_wrap,
            text="",
            bg=BG,
            fg=MUTED,
            anchor="e",
            font=("Consolas", 9),
        )
        self.lbl_clock.pack(side="right")
        self._update_clock()

    def _update_clock(self):
        now = dt.datetime.now().strftime("%H:%M:%S")
        self.lbl_clock.config(text=f"SYS TIME: {now}")
        self.root.after(1000, self._update_clock)

    def _sync_sidebar_scroll(self, canvas):
        canvas.configure(scrollregion=canvas.bbox("all"))

    def build_sidebar_content(self):
        self.sidebar_inner.columnconfigure(0, weight=1)

        top_card = self.make_card(self.sidebar_inner)
        top_card.pack(fill="x", padx=10, pady=(10, 6))
        tk.Label(top_card, text="ТУРНИРНЫЙ ПУЛЬТ", bg=PANEL_ALT, fg=TEXT, font=("Segoe UI Semibold", 11)).pack(anchor="w")
        tk.Label(top_card, text="Управление ростером, правилами и пресетами.", bg=PANEL_ALT, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))

        self.build_presets_section()
        self.build_mode_section()
        self.build_teams_section()
        self.build_settings_section()
        self.build_tools_section()
        self.build_help_section()

    def build_presets_section(self):
        sec = self.make_card(self.sidebar_inner)
        sec.pack(fill="x", padx=10, pady=6)
        self.section_title(sec, "КИБЕРСПОРТИВНЫЕ ПРЕСЕТЫ")

        btn_box = tk.Frame(sec, bg=PANEL_ALT)
        btn_box.pack(fill="x", pady=(6, 0))
        btn_box.columnconfigure((0, 1), weight=1)

        b1 = self.make_button(btn_box, "CS2 Major (16)", lambda: self.load_preset("CS2 Major (16)"), small=True)
        b1.grid(row=0, column=0, sticky="ew", padx=(0, 3), pady=2)
        b2 = self.make_button(btn_box, "Valorant (8)", lambda: self.load_preset("Valorant Masters (8)"), small=True)
        b2.grid(row=0, column=1, sticky="ew", padx=(3, 0), pady=2)
        b3 = self.make_button(btn_box, "FGC Local (8)", lambda: self.load_preset("FGC Local (8)"), small=True)
        b3.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 0))

    def load_preset(self, preset_name):
        teams = PRESETS.get(preset_name, [])
        if not teams:
            return
        if self.teams and not messagebox.askyesno("Смена ростера", f"Заменить текущий ростер на пресет «{preset_name}»?"):
            return
        self._remember()
        self.teams = list(teams)
        self.tournament_title = preset_name
        self.title_var.set(self.tournament_title)
        self.team_meta.clear()
        self._invalidate_generated()
        self.refresh_list()
        self.status(f"Загружен пресет «{preset_name}» ({len(self.teams)} участников)")

    def build_mode_section(self):
        sec = self.make_card(self.sidebar_inner)
        sec.pack(fill="x", padx=10, pady=6)
        self.section_title(sec, "1. ФОРМАТ СЕТКИ")

        modes_row = tk.Frame(sec, bg=PANEL_ALT)
        modes_row.pack(fill="x", pady=(8, 0))
        modes_row.grid_columnconfigure((0, 1, 2), weight=1)

        labels = {
            "Single Elimination": "Single\nElim",
            "Double Elimination": "Double\nElim",
            "Round Robin": "Round\nRobin",
        }
        for col, name in enumerate(MODES):
            btn = tk.Button(
                modes_row,
                text=labels[name],
                command=lambda n=name: self.set_mode(n),
                bg=CARD,
                fg=TEXT,
                activebackground=CARD_ALT,
                activeforeground=TEXT,
                relief="flat",
                bd=0,
                font=("Segoe UI", 9),
                justify="center",
                padx=4,
                pady=8,
                cursor="hand2",
            )
            btn.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 3, 0 if col == 2 else 3))
            self.mode_buttons[name] = btn

        self.mode_var = tk.StringVar(value="Single Elimination")
        self.mode_hint = tk.Label(
            sec,
            text="Классический олимпийский плей-офф: проиграл — вылетел.",
            bg=PANEL_ALT,
            fg=MUTED,
            wraplength=260,
            justify="left",
            font=("Segoe UI", 8),
        )
        self.mode_hint.pack(anchor="w", pady=(8, 0))

    def build_teams_section(self):
        sec = self.make_card(self.sidebar_inner)
        sec.pack(fill="x", padx=10, pady=6)
        self.section_title(sec, "2. УЧАСТНИКИ")

        tk.Label(sec, text="Название сетки", bg=PANEL_ALT, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(8, 2))
        self.title_var = tk.StringVar(value=self.tournament_title)
        self.title_entry = ttk.Entry(sec, textvariable=self.title_var, style="TG.TEntry")
        self.title_entry.pack(fill="x")
        self.title_var.trace_add("write", self._on_title_change)

        tk.Label(sec, text="Добавить команду", bg=PANEL_ALT, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(8, 2))
        row = tk.Frame(sec, bg=PANEL_ALT)
        row.pack(fill="x")
        self.entry = ttk.Entry(row, style="TG.TEntry")
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.add_team())
        self.entry.bind("<Control-Return>", self.request_generate)
        self.entry.bind("<<Paste>>", self.handle_paste)
        self.make_button(row, "+", self.add_team, width=3, accent=True).pack(side="left", padx=(5, 0))

        bulk_row = tk.Frame(sec, bg=PANEL_ALT)
        bulk_row.pack(fill="x", pady=(6, 0))
        self.make_button(bulk_row, "Импорт TXT", self.import_roster_txt, small=True).pack(side="left", fill="x", expand=True, padx=(0, 2))
        self.make_button(bulk_row, "Экспорт TXT", self.export_roster_txt, small=True).pack(side="left", fill="x", expand=True, padx=(2, 0))

        list_wrap = tk.Frame(sec, bg=PANEL_ALT, highlightthickness=1, highlightbackground=BORDER_SOFT)
        list_wrap.pack(fill="both", expand=True, pady=(6, 0))
        self.listbox = tk.Listbox(
            list_wrap,
            height=8,
            bg=SURFACE,
            fg=TEXT,
            relief="flat",
            highlightthickness=0,
            selectbackground=BORDER,
            selectforeground=TEXT,
            activestyle="none",
            font=("Consolas", 9),
        )
        self.listbox.pack(side="left", fill="both", expand=True)
        lb_scroll = ttk.Scrollbar(list_wrap, orient="vertical", command=self.listbox.yview)
        lb_scroll.pack(side="right", fill="y")
        self.listbox.configure(yscrollcommand=lb_scroll.set)
        self.listbox.bind("<Delete>", lambda e: self.remove_team())
        self.listbox.bind("<Double-Button-1>", lambda e: self.show_team_card())

        btn_row = tk.Frame(sec, bg=PANEL_ALT)
        btn_row.pack(fill="x", pady=(6, 0))
        self.make_button(btn_row, "Удалить", self.remove_team).pack(side="left", fill="x", expand=True, padx=(0, 3))
        self.make_button(btn_row, "Очистить", self.clear_teams).pack(side="left", fill="x", expand=True, padx=(3, 0))

        team_tools = tk.Frame(sec, bg=PANEL_ALT)
        team_tools.pack(fill="x", pady=(6, 0))
        self.make_button(team_tools, "Оформление", self.customize_selected_team).pack(side="left", fill="x", expand=True, padx=(0, 3))
        self.make_button(team_tools, "Карточка", self.show_team_card).pack(side="left", fill="x", expand=True, padx=(3, 0))

        stats_row = tk.Frame(sec, bg=PANEL_ALT)
        stats_row.pack(fill="x", pady=(6, 0))
        self.count_label = self.make_info_pill(stats_row, "0 / 64 команд")
        self.count_label.pack(side="left", fill="x", expand=True, padx=(0, 3))
        self.bye_label = self.make_info_pill(stats_row, "BYE: —")
        self.bye_label.pack(side="left", fill="x", expand=True, padx=(3, 0))

        self.stats = tk.Label(
            sec,
            text="● ДОБАВЬТЕ КОМАНДЫ",
            bg=CARD,
            fg=ACCENT,
            anchor="w",
            padx=8,
            pady=6,
            font=("Segoe UI Semibold", 8),
            highlightthickness=1,
            highlightbackground=BORDER_SOFT,
        )
        self.stats.pack(fill="x", pady=(6, 0))

    def _on_title_change(self, *args):
        self.tournament_title = self.title_var.get()
        if not self.rounds and not self.rr_matches:
            val = self.title_var.get().strip() or "Например: Пятничный микс #4"
            if self.canvas.find_withtag("welcome_title_display"):
                self.canvas.itemconfigure("welcome_title_display", text=val)

    def import_roster_txt(self):
        path = filedialog.askopenfilename(title="Импорт участников", filetypes=[("Текстовые файлы", "*.txt;*.csv")])
        if not path:
            return
        try:
            content = Path(path).read_text(encoding="utf-8")
            a, d, s = self._add_names(self.normalize(content))
            messagebox.showinfo("Импорт ростера", f"Успешно добавлено: {a}\nДубликатов: {d}\nПропущено: {s}")
        except Exception as exc:
            messagebox.showerror("Ошибка импорта", str(exc))

    def export_roster_txt(self):
        if not self.teams:
            messagebox.showinfo("Ростер пуст", "Добавьте участников для экспорта.")
            return
        path = filedialog.asksaveasfilename(title="Экспорт участников", defaultextension=".txt", filetypes=[("Текстовый файл", "*.txt")])
        if not path:
            return
        try:
            Path(path).write_text("\n".join(self.teams), encoding="utf-8")
            self.status(f"Ростер сохранён: {Path(path).name}")
        except Exception as exc:
            messagebox.showerror("Ошибка сохранения", str(exc))

    def build_settings_section(self):
        sec = self.make_card(self.sidebar_inner)
        sec.pack(fill="x", padx=10, pady=6)
        self.section_title(sec, "3. ПРАВИЛА МАТЧЕЙ")

        tk.Label(sec, text="Формат турнира", bg=PANEL_ALT, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(8, 2))
        self.mode_combo = ttk.Combobox(sec, textvariable=self.mode_var, values=list(MODES), state="readonly", style="TG.TCombobox")
        self.mode_combo.pack(fill="x")
        self.mode_combo.bind("<<ComboboxSelected>>", self.change_mode)

        tk.Label(sec, text="Формат серий", bg=PANEL_ALT, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(8, 2))
        self.default_bo_var = tk.StringVar(value="BO3")
        bo_combo = ttk.Combobox(
            sec,
            textvariable=self.default_bo_var,
            values=("BO1", "BO3", "BO5"),
            state="readonly",
            style="TG.TCombobox",
        )
        bo_combo.pack(fill="x")
        bo_combo.bind("<<ComboboxSelected>>", self.change_default_bo)

        tk.Label(sec, text="Хранилище данных", bg=PANEL_ALT, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(8, 2))
        self.theme_preview = self.make_info_pill(sec, "%APPDATA% / Synced")
        self.theme_preview.pack(fill="x")

    def build_tools_section(self):
        sec = self.make_card(self.sidebar_inner)
        sec.pack(fill="x", padx=10, pady=6)
        self.section_title(sec, "ИНСТРУМЕНТЫ И СБОРКА")
        self.make_button(sec, "Открыть демо-турнир", self.open_demo_mode).pack(fill="x", pady=(6, 3))
        self.make_button(sec, "Экспорт диплома (PDF)", self.export_certificate).pack(fill="x", pady=2)
        self.make_button(sec, "⚡ Собрать в автономный EXE", self.compile_to_exe, accent=True).pack(fill="x", pady=(6, 2))

    def compile_to_exe(self):
        if not messagebox.askyesno(
            "Сборка EXE",
            "Запустить автоматическую сборку MatchDesk Studio в автономный EXE файл?\n\n"
            "Сборка будет выполнена в изолированном безопасном каталоге AppData.",
            parent=self.root
        ):
            return

        build_win = tk.Toplevel(self.root)
        build_win.title("Сборщик MatchDesk Studio EXE")
        build_win.geometry("680x440")
        build_win.configure(bg=PANEL)
        build_win.transient(self.root)
        build_win.grab_set()

        lbl_head = tk.Label(
            build_win,
            text="КОМПИЛЯЦИЯ АВТОНОМНОГО ПРИЛОЖЕНИЯ",
            bg=PANEL,
            fg=TEXT,
            font=("Segoe UI Semibold", 12),
        )
        lbl_head.pack(anchor="w", padx=16, pady=(16, 4))

        status_lbl = tk.Label(
            build_win,
            text="Инициализация безопасного каталога...",
            bg=PANEL,
            fg=ACCENT,
            font=("Segoe UI", 9),
        )
        status_lbl.pack(anchor="w", padx=16, pady=(0, 8))

        log_box = tk.Text(
            build_win,
            bg=SURFACE,
            fg=TEXT,
            font=("Consolas", 8),
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER_SOFT,
        )
        log_box.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        btn_row = tk.Frame(build_win, bg=PANEL)
        btn_row.pack(fill="x", padx=16, pady=(0, 16))

        open_btn = self.make_button(btn_row, "Открыть папку с EXE", lambda: None, accent=True)
        open_btn.config(state="disabled")
        open_btn.pack(side="left", padx=(0, 6))

        close_btn = self.make_button(btn_row, "Закрыть", build_win.destroy)
        close_btn.pack(side="right")

        def append_log_safe(text):
            if build_win.winfo_exists():
                build_win.after(0, lambda: (log_box.insert("end", text), log_box.see("end")))

        def set_status_safe(text, color=ACCENT):
            if build_win.winfo_exists():
                build_win.after(0, lambda: status_lbl.config(text=text, fg=color))

        def build_worker():
            try:
                final_exe = build_exe(lambda line: append_log_safe(line + "\n"))
                final_exe_dir = final_exe.parent
                if not final_exe.is_file():
                    raise FileNotFoundError(final_exe)

                append_log_safe(f"\n[УСПЕХ] Приложение успешно скомпилировано!\nИсполняемый файл: {final_exe}\n")
                set_status_safe("Сборка успешно завершена!", GREEN)

                def open_folder():
                    if sys.platform == "win32":
                        os.startfile(final_exe_dir)
                    else:
                        subprocess.run(["xdg-open", str(final_exe_dir)])

                if build_win.winfo_exists():
                    build_win.after(0, lambda: open_btn.config(state="normal", command=open_folder))
                self.root.after(0, lambda: self.status("Сборка EXE завершена успешно!"))

            except Exception as ex:
                append_log_safe(f"\n[ОШИБКА] {ex}\n")
                set_status_safe("Ошибка во время сборки.", RED)
                self.root.after(0, lambda: self.status("Ошибка сборки EXE"))

        threading.Thread(target=build_worker, daemon=True).start()

    def build_help_section(self):
        sec = self.make_card(self.sidebar_inner)
        sec.pack(fill="x", padx=10, pady=(6, 10))
        self.section_title(sec, "УПРАВЛЕНИЕ ХОЛСТОМ")
        text = (
            "• Ctrl+Enter — создать сетку.\n"
            "• ЛКМ по слоту — ввести счёт матча.\n"
            "• ПКМ по слоту — карточка статистики.\n"
            "• Зажатие ЛКМ — свободная панорама.\n"
            "• Ctrl + колесо — зум, F11 — полный экран."
        )
        tk.Label(sec, text=text, bg=PANEL_ALT, fg=MUTED, justify="left", font=("Segoe UI", 8), wraplength=265).pack(anchor="w", pady=(8, 0))

    def build_bracket_panel(self):
        top = tk.Frame(self.main_panel, bg=PANEL, padx=14, pady=10)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)

        title_wrap = tk.Frame(top, bg=PANEL)
        title_wrap.grid(row=0, column=0, sticky="w")
        self.bracket_title = tk.Label(title_wrap, text="ТУРНИРНАЯ СЕТКА", bg=PANEL, fg=TEXT, font=("Segoe UI Semibold", 13))
        self.bracket_title.pack(side="left")

        self.progress_pill = self.make_info_pill(top, "ПРОГРЕСС: 0%")
        self.progress_pill.grid(row=0, column=1, padx=6)

        self.status_label = tk.Label(
            top,
            text="Требуется минимум 2 команды",
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 8),
            padx=8,
            pady=4,
            highlightthickness=1,
            highlightbackground=BORDER_SOFT,
        )
        self.status_label.grid(row=0, column=2, sticky="e")

        controls = tk.Frame(top, bg=PANEL)
        controls.grid(row=1, column=0, columnspan=3, sticky="e", pady=(6, 0))
        for text, command in [
            ("−", lambda: self.set_zoom(self.zoom / 1.15)),
            ("+", lambda: self.set_zoom(self.zoom * 1.15)),
            ("По центру", self.fit_bracket),
            ("Полный экран", self.toggle_fullscreen),
            ("Отмена", self.undo),
            ("Повтор", self.redo),
        ]:
            self.make_button(controls, text, command, small=True).pack(side="left", padx=2)

        wrap = tk.Frame(self.main_panel, bg=PANEL)
        wrap.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        wrap.grid_rowconfigure(0, weight=1)
        wrap.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(wrap, bg=BG2, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")

        vs = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        hs = ttk.Scrollbar(wrap, orient="horizontal", command=self.canvas.xview)
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        self.canvas.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)

        self.canvas.bind("<ButtonPress-1>", self.pan_start, add="+")
        self.canvas.bind("<B1-Motion>", self.pan_move, add="+")
        self.canvas.bind("<ButtonRelease-1>", self.pan_end, add="+")
        self.canvas.bind("<MouseWheel>", self.pan_wheel)
        self.canvas.bind("<Shift-MouseWheel>", self.pan_wheel_horizontal)
        self.canvas.bind("<Control-MouseWheel>", self.zoom_wheel)
        self.canvas.bind("<Configure>", self._on_canvas_resize)

    def _on_canvas_resize(self, event=None):
        if not self.rounds and not self.rr_matches:
            self.show_welcome()

    def make_card(self, parent):
        return tk.Frame(parent, bg=PANEL_ALT, padx=10, pady=10, highlightthickness=1, highlightbackground=BORDER_SOFT)

    def section_title(self, parent, text):
        tk.Label(parent, text=text, bg=PANEL_ALT, fg=TEXT, font=("Segoe UI Semibold", 10)).pack(anchor="w")

    def make_button(self, parent, text, command, small=False, accent=False, big=False, width=None):
        bg = ACCENT if accent else CARD
        active = ACCENT_HOVER if accent else "#222735"
        font = ("Segoe UI Semibold" if accent or big else "Segoe UI", 8 if small else 10 if big else 9)
        pady = 4 if small else 8 if big else 6
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg="#FFFFFF" if accent else TEXT,
            activebackground=active,
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=8 if small else 12,
            pady=pady,
            cursor="hand2",
            font=font,
            width=width,
            highlightthickness=0 if accent else 1,
            highlightbackground=BORDER_SOFT,
        )
        return btn

    def make_info_pill(self, parent, text):
        return tk.Label(
            parent,
            text=text,
            bg=SURFACE,
            fg=TEXT,
            padx=8,
            pady=5,
            font=("Segoe UI", 8),
            anchor="center",
            highlightthickness=1,
            highlightbackground=BORDER_SOFT,
        )

    def set_mode(self, mode_name):
        if mode_name not in MODES:
            return
        self.mode_var.set(mode_name)
        self.change_mode()

    def update_mode_buttons(self):
        for name, btn in self.mode_buttons.items():
            selected = name == self.mode_var.get()
            btn.configure(
                bg=ORANGE_TINT if selected else CARD,
                fg=ACCENT if selected else TEXT,
                highlightthickness=1,
                highlightbackground=ACCENT if selected else BORDER_SOFT,
            )

    def set_fullscreen(self, enabled):
        self.root.attributes("-fullscreen", enabled)
        self._fullscreen = enabled

    def toggle_fullscreen(self, event=None):
        self.set_fullscreen(not self._fullscreen)
        return "break"

    def exit_fullscreen(self, event=None):
        if self._fullscreen:
            self.set_fullscreen(False)
        return "break"

    def show_team_card(self, team=None):
        team = team or self._selected_team()
        if team is None:
            return
        stats = self.team_statistics(team)
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Карточка команды — {team}")
        dialog.geometry("760x440")
        dialog.configure(bg=PANEL)
        tk.Label(dialog, text=team, bg=PANEL, fg=TEXT, font=("Segoe UI Semibold", 20)).pack(anchor="w", padx=20, pady=(16, 4))
        tk.Label(dialog, text=f"Матчи: {stats['played']}    Победы: {stats['wins']}    Поражения: {stats['losses']}", bg=PANEL, fg=ACCENT, font=("Segoe UI Semibold", 10)).pack(anchor="w", padx=20, pady=(0, 12))
        tree = ttk.Treeview(dialog, columns=("bracket", "round", "opponent", "score", "result"), show="headings")
        for column, title, width in (("bracket", "Сетка", 140), ("round", "Раунд", 170), ("opponent", "Соперник", 150), ("score", "Счёт", 70), ("result", "Итог", 110)):
            tree.heading(column, text=title)
            tree.column(column, width=width, anchor="w")
        for row in stats["matches"]:
            tree.insert("", "end", values=row)
        tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def open_demo_mode(self):
        window = tk.Toplevel(self.root)
        MatchDeskStudioApp(window, demo_mode=True)

    def load_demo_tournament(self):
        self.teams = ["Альфа", "Бета", "Гамма", "Дельта", "Импульс", "Квант", "Орбита", "Спектр"]
        colors = [ACCENT, PINK, GOLD, GREEN, CYAN, RED, "#5DE2A5", "#FF8F5C"]
        self.team_meta = {team: {"color": colors[index]} for index, team in enumerate(self.teams)}
        self.tournament_title = "Учебный Double Elimination"
        self.title_var.set(self.tournament_title)
        self.mode_var.set("Double Elimination")
        self.mode = "double"
        self.default_bo = 3
        self.default_bo_var.set("BO3")
        self.refresh_list()
        self.generate()
        self.history.clear()
        self.redo_stack.clear()
        self.status("Демо-режим: сетка сформирована, доступен пошаговый ввод счёта")

    def refresh_list(self):
        self.listbox.delete(0, "end")
        for i, team in enumerate(self.teams, 1):
            self.listbox.insert("end", f"{i:02d}   {team}")
        self.count_label.config(text=f"{len(self.teams)} / {MAX_TEAMS} команд")
        self.stats.config(text=f"● ГОТОВ К СТАРТУ  |  {len(self.teams)}" if len(self.teams) >= 2 else f"● ДОБАВЬТЕ КОМАНДЫ  |  {len(self.teams)}")

        if not self.rounds and not self.rr_matches:
            self.show_welcome()

    def new_tournament(self):
        if self.rounds or self.rr_matches:
            if not messagebox.askyesno("Новый турнир", "Начать новый турнир и очистить текущие результаты?"):
                return
        self.clear_teams()
        self.title_var.set("Пятничный микс #4")
        self.mode_var.set("Single Elimination")
        self.change_mode()
        self.autosave()

    def status(self, text):
        self.status_label.config(text=text)
        self.footer.config(text=text)

    def update_progress_hud(self):
        total_matches = 0
        resolved_matches = 0

        if self.mode == "round_robin":
            total_matches = len(self.rr_matches)
            resolved_matches = sum(1 for m in self.rr_matches if m.get("resolved"))
        else:
            all_rounds = self.rounds + (self.lower_rounds if self.mode == "double" else [])
            for rnd in all_rounds:
                for m in rnd.get("matches", []):
                    if m.get("a") is not None and m.get("b") is not None:
                        total_matches += 1
                        if m.get("resolved"):
                            resolved_matches += 1

        percent = int((resolved_matches / total_matches) * 100) if total_matches > 0 else 0
        self.progress_pill.config(text=f"СЫГРАНО: {resolved_matches}/{total_matches} ({percent}%)")

        champion = self.current_champion()
        if champion:
            self.lbl_hud_status.config(text=f"🏆 ТУРНИР ЗАВЕРШЕН // ЧЕМПИОН: {champion}")
        elif total_matches > 0:
            self.lbl_hud_status.config(text=f"Матчи в процессе ({resolved_matches}/{total_matches}) • Кликните на слот для ввода счёта")
