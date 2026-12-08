from brackets import next_power_of_two, make_match, build_upper_rounds, build_lower_rounds, parse_score_entry, sync_brackets
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, simpledialog
from settings import (
    ACCENT,
    MAX_TEAMS,
    MIN_TEAMS,
    MODES,
    MUTED,
    PANEL,
    TEXT,
)


class TournamentActions:
    def change_mode(self, event=None):
        selected_mode_name = self.mode_var.get()
        if selected_mode_name not in MODES:
            return

        mode = MODES[selected_mode_name]
        changed = mode != self.mode

        if changed and (self.rounds or self.rr_matches):
            if not messagebox.askyesno("Смена формата", "Смена формата очистит текущие результаты турнира. Продолжить?"):
                previous = next(name for name, value in MODES.items() if value == self.mode)
                self.mode_var.set(previous)
                self.update_mode_buttons()
                return
            self._remember()

        self.mode = mode
        hints = {
            "single": "Классический олимпийский плей-офф: проиграл — вылетел.",
            "double": "Верхняя и нижняя сетка: право на одну ошибку.",
            "round_robin": "Круговая система: каждый играет с каждым, таблица очков.",
        }
        self.mode_hint.config(text=hints[mode])
        self.update_mode_buttons()

        if changed and (self.rounds or self.rr_matches):
            self.rounds = []
            self.rr_matches = []
            self.lower_rounds = []
            self.generated_size = 0
            self.bye_count = 0
            self.bye_label.config(text="BYE: —")
            self.show_welcome()
        elif not self.rounds and not self.rr_matches:
            self.show_welcome()

        self.status(f"Выбран формат: {self.mode_var.get()}")
        if changed:
            self.autosave()

    def normalize(self, raw):
        raw = raw.replace("\r\n", "\n").replace("\r", "\n")
        out = []
        for line in raw.split("\n"):
            out += [x.strip() for x in line.split(";") if x.strip()]
        return out

    def _add_names(self, names):
        previous = self._snapshot()
        added = dups = skipped = 0
        existing = {x.casefold() for x in self.teams}
        for name in names:
            if len(self.teams) >= MAX_TEAMS:
                skipped += 1
                continue
            if len(name) > 40:
                skipped += 1
                continue
            if name.casefold() in existing:
                dups += 1
                continue
            self.teams.append(name)
            existing.add(name.casefold())
            added += 1
        if added and (self.rounds or self.rr_matches):
            self._invalidate_generated()
        if added:
            self.history.append(previous)
            del self.history[:-50]
            self.redo_stack.clear()
            self.autosave()
        self.refresh_list()
        return added, dups, skipped

    def add_team(self):
        raw = self.entry.get().strip()
        self.entry.delete(0, "end")
        if raw:
            self._add_names(self.normalize(raw))
            self.status(f"Участников в ростере: {len(self.teams)}")

    def handle_paste(self, event=None):
        try:
            raw = self.root.clipboard_get()
        except tk.TclError:
            return
        if "\n" in raw or ";" in raw:
            a, d, s = self._add_names(self.normalize(raw))
            messagebox.showinfo("Импорт команд", f"Добавлено: {a}\nДубликатов: {d}\nПропущено: {s}")
            return "break"

    def remove_team(self):
        sel = self.listbox.curselection()
        if sel and 0 <= sel[0] < len(self.teams):
            self._remember()
            removed = self.teams.pop(sel[0])
            self.team_meta.pop(removed, None)
            self._invalidate_generated()
            self.refresh_list()
            self.status("Команда удалена из ростера.")
            self.autosave()

    def _invalidate_generated(self):
        self.rounds = []
        self.rr_matches = []
        self.lower_rounds = []
        self.generated_size = 0
        self.bye_count = 0
        self.bye_label.config(text="BYE: —")
        self.progress_pill.config(text="ПРОГРЕСС: 0%")
        self.lbl_hud_status.config(text="● ТУРНИР ОЖИДАЕТ ГЕНЕРАЦИИ СЕТКИ")
        self.show_welcome()

    def clear_teams(self):
        if self.teams:
            self._remember()
        self.teams = []
        self.team_meta = {}
        self._invalidate_generated()
        self.refresh_list()
        self.bracket_title.config(text="ТУРНИРНАЯ СЕТКА")
        self.autosave()

    def _selected_team(self):
        selected = self.listbox.curselection()
        if not selected or selected[0] >= len(self.teams):
            messagebox.showinfo("Команда", "Выберите команду в списке.")
            return None
        return self.teams[selected[0]]

    def customize_selected_team(self):
        team = self._selected_team()
        if team is None:
            return
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Оформление — {team}")
        dialog.geometry("430x250")
        dialog.resizable(False, False)
        dialog.configure(bg=PANEL)
        dialog.transient(self.root)
        dialog.grab_set()
        tk.Label(dialog, text=team, bg=PANEL, fg=TEXT, font=("Segoe UI Semibold", 16)).pack(pady=(20, 6))
        meta_label = tk.Label(dialog, bg=PANEL, fg=MUTED, font=("Segoe UI", 9), wraplength=370)
        meta_label.pack(pady=(0, 14))

        def refresh_meta():
            meta = self.team_meta.get(team, {})
            logo_name = Path(meta["logo"]).name if meta.get("logo") else "не выбран"
            meta_label.config(text=f"Цвет: {meta.get('color', ACCENT)}   •   Логотип: {logo_name}")

        def choose_color():
            initial = self.team_meta.get(team, {}).get("color", ACCENT)
            _, color = colorchooser.askcolor(initialcolor=initial, parent=dialog, title="Цвет команды")
            if color:
                self._remember()
                self.team_meta.setdefault(team, {})["color"] = color
                refresh_meta()
                self.draw()
                self.autosave()

        def choose_logo():
            path = filedialog.askopenfilename(
                parent=dialog,
                title="Логотип команды",
                filetypes=[("Изображения", "*.png *.jpg *.jpeg")],
            )
            if not path:
                return
            if Path(path).stat().st_size > 2 * 1024 * 1024:
                messagebox.showerror("Логотип", "Файл должен быть не больше 2 МБ.", parent=dialog)
                return
            try:
                from PIL import Image
                with Image.open(path) as image:
                    image.verify()
            except Exception as exc:
                messagebox.showerror("Логотип", f"Не удалось прочитать изображение:\n{exc}", parent=dialog)
                return
            self._remember()
            self.team_meta.setdefault(team, {})["logo"] = str(Path(path).resolve())
            self._logo_images.pop(team, None)
            refresh_meta()
            self.draw()
            self.autosave()

        buttons = tk.Frame(dialog, bg=PANEL)
        buttons.pack(fill="x", padx=24)
        self.make_button(buttons, "Цвет", choose_color).pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.make_button(buttons, "Логотип", choose_logo).pack(side="left", fill="x", expand=True, padx=5)

        def clear_logo():
            if self.team_meta.get(team, {}).get("logo"):
                self._remember()
                self.team_meta[team].pop("logo", None)
                self._logo_images.pop(team, None)
                refresh_meta()
                self.draw()
                self.autosave()

        self.make_button(buttons, "Убрать", clear_logo).pack(side="left", fill="x", expand=True, padx=(5, 0))
        refresh_meta()

    def _get_team_logo(self, team):
        if not team:
            return None
        path = self.team_meta.get(team, {}).get("logo")
        if not path or not Path(path).is_file():
            return None
        cached = self._logo_images.get(team)
        if cached and cached[0] == path:
            return cached[1]
        try:
            from PIL import Image, ImageTk
            with Image.open(path) as source:
                image = source.convert("RGBA")
            image.thumbnail((20, 20))
            photo = ImageTk.PhotoImage(image)
            self._logo_images[team] = (path, photo)
            return photo
        except Exception:
            return None

    def team_statistics(self, team):
        stats = {"played": 0, "wins": 0, "losses": 0, "matches": []}
        sources = []
        if self.mode == "round_robin":
            sources.append(("Round Robin", [{"name": "Лига", "matches": self.rr_matches}]))
        else:
            sources.append(("Верхняя сетка", self.rounds))
            if self.mode == "double":
                sources.append(("Нижняя сетка", self.lower_rounds))
        for bracket_name, rounds in sources:
            for round_data in rounds:
                for match in round_data.get("matches", []):
                    if not match.get("resolved") or team not in (match.get("a"), match.get("b")):
                        continue
                    opponent = match.get("b") if team == match.get("a") else match.get("a")
                    if opponent is None:
                        continue
                    won = match.get("winner") == team
                    stats["played"] += 1
                    stats["wins" if won else "losses"] += 1
                    score = f"{match.get('score_a')}:{match.get('score_b')}" if match.get("score_a") is not None else "-"
                    stats["matches"].append((bracket_name, round_data.get("name", ""), opponent, score, "Победа" if won else "Поражение"))
        return stats

    def change_default_bo(self, event=None):
        self._remember()
        self.default_bo = int(self.default_bo_var.get().removeprefix("BO"))
        for rounds in (self.rounds, self.lower_rounds):
            for round_data in rounds:
                for match in round_data.get("matches", []):
                    if not match.get("resolved"):
                        match["best_of"] = self.default_bo
        for match in self.rr_matches:
            if not match.get("resolved"):
                match["best_of"] = self.default_bo
        self.draw()
        self.autosave()
        self.status(f"Новые матчи переведены в формат: BO{self.default_bo}")

    def request_generate(self, event=None):
        if len(self.teams) >= MIN_TEAMS and (self.rounds or self.rr_matches):
            confirmed = messagebox.askyesno(
                "Создать сетку заново?",
                "Будет проведена новая жеребьёвка, а текущие результаты "
                "матчей сбросятся.\n\nПродолжить?",
                parent=self.root,
            )
            if not confirmed:
                return "break"
        self.generate()
        return "break"

    def generate(self):
        if len(self.teams) < 2:
            messagebox.showwarning("Недостаточно команд", "Добавьте минимум 2 команды.")
            return
        self._remember()
        self.tournament_title = (self.title_var.get().strip() or "Пятничный микс #4")[:80]
        self.title_var.set(self.tournament_title)
        self.mode = MODES[self.mode_var.get()]
        self.rounds = []
        self.rr_matches = []
        self.lower_rounds = []
        if self.mode == "round_robin":
            self.generate_rr()
        elif self.mode == "double":
            self.generate_double()
        else:
            self.generate_single()
        self.bracket_title.config(text=self.tournament_title.upper())
        self.draw()
        self.autosave()

    def generate_single(self):
        size = next_power_of_two(len(self.teams))
        self.generated_size = size
        self.bye_count = size - len(self.teams)
        self.rounds = build_upper_rounds(self.teams, best_of=self.default_bo)
        self.sync_progression()
        self.bye_label.config(text=f"BYE: {self.bye_count}")
        self.status(f"Single Elimination • {size} слотов • BYE: {self.bye_count}")

    def generate_double(self):
        size = next_power_of_two(len(self.teams))
        self.generated_size = size
        self.bye_count = size - len(self.teams)
        self.rounds = build_upper_rounds(self.teams, prefix="Верхняя: ", best_of=self.default_bo)
        self.lower_rounds = build_lower_rounds(self.rounds, best_of=self.default_bo)
        self.sync_progression()
        self.bye_label.config(text=f"BYE: {self.bye_count}")
        self.status(f"Double Elimination • сетка на {size} слотов • 2 поражения до вылета")

    def generate_rr(self):
        self.generated_size = len(self.teams)
        self.bye_count = 0
        self.rr_matches = []
        for i in range(len(self.teams)):
            for j in range(i + 1, len(self.teams)):
                self.rr_matches.append(
                    make_match(self.teams[i], self.teams[j], a_ready=True, b_ready=True, best_of=self.default_bo)
                )
        self.bye_label.config(text="BYE: —")
        self.status(f"Round Robin • {len(self.teams)} участников • {len(self.rr_matches)} матчей")

    def sync_progression(self):
        sync_brackets(self.rounds, self.lower_rounds)
        self._sync_double_reset()

    def _sync_double_reset(self):
        if self.mode != "double" or not self.lower_rounds:
            return
        if self.lower_rounds[-1]["matches"][0].get("name") == "reset":
            reset_round = self.lower_rounds[-1]
            grand_final = self.lower_rounds[-2]["matches"][0]
        else:
            reset_round = None
            grand_final = self.lower_rounds[-1]["matches"][0]

        reset_needed = (
            grand_final.get("resolved")
            and grand_final.get("a") is not None
            and grand_final.get("b") is not None
            and grand_final.get("winner") == grand_final.get("b")
        )
        if reset_needed and reset_round is None:
            reset = make_match(
                grand_final["a"],
                grand_final["b"],
                a_ready=True,
                b_ready=True,
                best_of=grand_final.get("best_of", self.default_bo),
            )
            reset["name"] = "reset"
            self.lower_rounds.append({"name": "Решающий финал", "matches": [reset]})
        elif not reset_needed and reset_round is not None:
            self.lower_rounds.pop()

    def open_score_dialog(self, section, round_index, match_index):
        rounds = self.lower_rounds if section else self.rounds
        match = rounds[round_index]["matches"][match_index]
        if not self._can_choose(match, match.get("a")):
            messagebox.showinfo("Матч не готов", "Сначала дождитесь распределения обоих участников.")
            return
        current = ""
        if match.get("score_a") is not None and match.get("score_b") is not None:
            current = f"{match['score_a']}:{match['score_b']}"
        best_of = match.get("best_of", self.default_bo)
        raw = simpledialog.askstring(
            f"Счёт матча — BO{best_of}",
            f"{match['a']}  —  {match['b']}\n\nВведите счёт (например 2:1).\nДля смены формата напишите: BO5 3:1.",
            initialvalue=current,
            parent=self.root,
        )
        if raw is not None:
            self.set_match_score("lower" if section else "upper", round_index, match_index, raw)

    def open_rr_score_dialog(self, index):
        match = self.rr_matches[index]
        current = ""
        if match.get("score_a") is not None and match.get("score_b") is not None:
            current = f"{match['score_a']}:{match['score_b']}"
        best_of = match.get("best_of", self.default_bo)
        raw = simpledialog.askstring(
            f"Счёт матча — BO{best_of}",
            f"{match['a']}  —  {match['b']}\n\nВведите счёт или BO5 3:1.",
            initialvalue=current,
            parent=self.root,
        )
        if raw is not None:
            self.set_match_score("round_robin", 0, index, raw)

    def set_match_score(self, bracket, round_index, match_index, raw):
        if bracket == "round_robin":
            match = self.rr_matches[match_index]
        else:
            rounds = self.lower_rounds if bracket == "lower" else self.rounds
            match = rounds[round_index]["matches"][match_index]
        if not self._can_choose(match, match.get("a")):
            return False
        try:
            best_of, score_a, score_b = parse_score_entry(raw, match.get("best_of", self.default_bo))
        except ValueError as exc:
            messagebox.showerror("Неверный счёт", str(exc))
            return False
        self._remember()
        match["best_of"] = best_of
        match["score_a"], match["score_b"] = score_a, score_b
        match["winner"] = match["a"] if score_a > score_b else match["b"]
        match["resolved"] = True
        if bracket != "round_robin":
            self.sync_progression()
        winner = match["winner"]
        self.status(f"Результат BO{best_of}: {score_a}:{score_b} • Победитель: {winner}")
        self.draw()
        self.autosave()
        return True

    @staticmethod
    def _can_choose(match, team):
        return (
            match.get("a_ready")
            and match.get("b_ready")
            and match.get("a") is not None
            and match.get("b") is not None
            and team in (match["a"], match["b"])
        )

    def rr_table(self):
        table = {t: {"w": 0, "l": 0, "p": 0} for t in self.teams}
        for m in self.rr_matches:
            if not m["winner"]:
                continue
            winner = m["winner"]
            loser = m["b"] if winner == m["a"] else m["a"]
            table[winner]["w"] += 1
            table[winner]["p"] += 3
            table[loser]["l"] += 1
        return sorted(self.teams, key=lambda t: (-table[t]["p"], -table[t]["w"], t.casefold())), table

    def current_champion(self):
        if self.mode == "round_robin":
            if self.rr_matches and all(m["winner"] for m in self.rr_matches):
                ranked, _ = self.rr_table()
                return ranked[0]
            return None
        if self.mode == "double" and self.lower_rounds:
            grand_final = self.lower_rounds[-1]["matches"][0]
            if grand_final.get("name") == "reset":
                return grand_final.get("winner")
            if grand_final.get("resolved") and grand_final.get("winner") == grand_final.get("a"):
                return grand_final.get("winner")
            return None
        if self.rounds and self.rounds[-1]["matches"]:
            return self.rounds[-1]["matches"][0].get("winner")
        return None
