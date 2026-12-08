import copy
import json
from pathlib import Path
from tkinter import filedialog, messagebox
from settings import (
    MODES,
)


class TournamentStorage:
    def serialize_state(self):
        return {
            "version": 6,
            "title": (self.title_var.get().strip() or "Пятничный микс #4")[:80],
            "mode": self.mode,
            "teams": self.teams,
            "team_meta": self.team_meta,
            "default_bo": self.default_bo,
            "generated_size": self.generated_size,
            "bye_count": self.bye_count,
            "rounds": self.rounds,
            "rr_matches": self.rr_matches,
            "lower_rounds": self.lower_rounds,
        }

    def _snapshot(self):
        return copy.deepcopy(self.serialize_state())

    def _remember(self):
        if self._restoring_history:
            return
        self.history.append(self._snapshot())
        del self.history[:-50]
        self.redo_stack.clear()

    def _restore_snapshot(self, state):
        mode = state.get("mode", "single")
        default_bo = int(state.get("default_bo", 3))
        teams = state.get("teams", [])
        if mode not in MODES.values() or default_bo not in (1, 3, 5) or not isinstance(teams, list):
            raise ValueError("Некорректное состояние турнира.")
        self._restoring_history = True
        try:
            self.teams = copy.deepcopy(teams)
            self.team_meta = copy.deepcopy(state.get("team_meta", {}))
            self.tournament_title = str(state.get("title", "Пятничный микс #4"))[:80]
            self.mode = mode
            self.default_bo = default_bo
            self.generated_size = int(state.get("generated_size", 0))
            self.bye_count = int(state.get("bye_count", 0))
            self.rounds = copy.deepcopy(state.get("rounds", []))
            self.rr_matches = copy.deepcopy(state.get("rr_matches", []))
            self.lower_rounds = copy.deepcopy(state.get("lower_rounds", []))
            self._ensure_match_fields()
            self.title_var.set(self.tournament_title)
            self.mode_var.set(next(name for name, value in MODES.items() if value == self.mode))
            self.default_bo_var.set(f"BO{self.default_bo}")
            self.refresh_list()
            self.update_mode_buttons()
            self.bye_label.config(text=f"BYE: {self.bye_count}" if self.mode != "round_robin" else "BYE: —")
            self.bracket_title.config(text=self.tournament_title.upper() if self.rounds or self.rr_matches else "ТУРНИРНАЯ СЕТКА")
            self.draw()
        finally:
            self._restoring_history = False

    def _ensure_match_fields(self):
        for rounds in (self.rounds, self.lower_rounds):
            for round_data in rounds:
                for match in round_data.get("matches", []):
                    match.setdefault("best_of", self.default_bo)
                    match.setdefault("score_a", None)
                    match.setdefault("score_b", None)
        for match in self.rr_matches:
            match.setdefault("best_of", self.default_bo)
            match.setdefault("score_a", None)
            match.setdefault("score_b", None)
            match.setdefault("a_ready", True)
            match.setdefault("b_ready", True)
            match.setdefault("resolved", match.get("winner") is not None)

    def undo(self, event=None):
        if not self.history:
            self.status("Нечего отменять")
            return "break"
        self.redo_stack.append(self._snapshot())
        self._restore_snapshot(self.history.pop())
        self.autosave()
        self.status("Последнее действие отменено")
        return "break"

    def redo(self, event=None):
        if not self.redo_stack:
            self.status("Нечего повторять")
            return "break"
        self.history.append(self._snapshot())
        self._restore_snapshot(self.redo_stack.pop())
        self.autosave()
        self.status("Действие повторено")
        return "break"

    def autosave(self):
        if self.demo_mode:
            return
        try:
            temp_path = self.autosave_path.with_suffix(".tmp")
            temp_path.write_text(json.dumps(self.serialize_state(), ensure_ascii=False, indent=2), encoding="utf-8")
            temp_path.replace(self.autosave_path)
        except OSError as exc:
            self.status(f"Автосохранение недоступно: {exc}")

    def offer_autosave_restore(self):
        if not self.autosave_path.exists():
            return
        try:
            state = json.loads(self.autosave_path.read_text(encoding="utf-8"))
            if not isinstance(state, dict) or len(state.get("teams", [])) < 2:
                return
            if messagebox.askyesno("Восстановление сессии", "Найдено автосохранение последнего турнира. Восстановить?"):
                self._restore_snapshot(state)
                self.status("Сессия восстановлена из системного хранилища")
        except Exception:
            return

    def save_tournament(self):
        data = self.serialize_state()
        path = filedialog.asksaveasfilename(
            title="Сохранить турнир",
            defaultextension=".json",
            filetypes=[("Tournament JSON", "*.json")],
        )
        if not path:
            return
        try:
            self.tournament_title = data["title"]
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.status(f"Турнир сохранён: {Path(path).name}")
        except OSError as exc:
            messagebox.showerror("Ошибка сохранения", str(exc))

    def load_tournament(self):
        path = filedialog.askopenfilename(title="Загрузить турнир", filetypes=[("Tournament JSON", "*.json")])
        if not path:
            return
        previous_snapshot = self._snapshot()
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            self._restore_snapshot(data)
            self.history.append(previous_snapshot)
            del self.history[:-50]
            self.redo_stack.clear()
            self.autosave()
            self.status(f"Загружен турнир: {Path(path).name}")
        except Exception as exc:
            messagebox.showerror("Ошибка загрузки", f"Не удалось прочитать файл:\n{exc}")
