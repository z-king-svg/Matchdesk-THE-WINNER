import math
from settings import (
    ACCENT,
    BG,
    BG2,
    BORDER,
    BORDER_SOFT,
    CARD,
    CARD_ALT,
    GOLD,
    GREEN,
    LINE,
    MAX_TEAMS,
    MODES,
    MUTED,
    ORANGE_TINT,
    PANEL,
    PANEL_ALT,
    SURFACE,
    TEXT,
)


def connector_segments(source_centers, target_centers, x1, x2):
    if len(source_centers) == len(target_centers):
        return [(x1, y1, x2, y2) for y1, y2 in zip(source_centers, target_centers)]
    if len(source_centers) != len(target_centers) * 2:
        return []
    mid = (x1 + x2) / 2
    segments = []
    for index, target in enumerate(target_centers):
        y1, y2 = source_centers[index * 2 : index * 2 + 2]
        segments.extend([
            (x1, y1, mid, y1),
            (x1, y2, mid, y2),
            (mid, y1, mid, y2),
            (mid, target, x2, target),
        ])
    return segments


class BracketView:
    def draw_backdrop(self, width, height):
        self.canvas.create_rectangle(0, 0, width, height, fill=BG2, outline="")
        for x in range(0, width, 48):
            self.canvas.create_line(x, 0, x, height, fill="#121620", width=1)
        for y in range(0, height, 48):
            self.canvas.create_line(0, y, width, y, fill="#121620", width=1)

    def create_round_rect(self, x1, y1, x2, y2, radius=4, **kwargs):
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1,
        ]
        return self.canvas.create_polygon(points, smooth=True, splinesteps=18, **kwargs)

    def neon_line(self, x1, y1, x2, y2, color=LINE, width=1):
        self.canvas.create_line(x1, y1, x2, y2, fill=color, width=width)

    def glow_box(self, x1, y1, x2, y2, fill=CARD, outline=BORDER, radius=4, glow=None):
        self.create_round_rect(x1, y1, x2, y2, radius=radius, fill=fill, outline=outline, width=1)

    def fit_name(self, name, limit=21):
        if not name:
            return ""
        return name if len(name) <= limit else name[: limit - 1] + "…"

    def draw_header_pills(self, width):
        teams_txt = f"{len(self.teams)} УЧАСТНИКОВ"
        mode_txt = self.mode_var.get().upper()
        self.canvas.create_rectangle(26, 18, 26 + 230, 44, fill=PANEL, outline=BORDER_SOFT)
        self.canvas.create_text(38, 31, anchor="w", text=teams_txt, fill=ACCENT, font=("Segoe UI Semibold", 8))
        self.canvas.create_text(138, 31, anchor="w", text=mode_txt, fill=TEXT, font=("Segoe UI Semibold", 8))

        self.canvas.create_rectangle(width - 240, 18, width - 26, 44, fill=PANEL, outline=BORDER_SOFT)
        self.canvas.create_text(width - 228, 31, anchor="w", text="ЛКМ: ПАНОРАМА • КЛИК: СЧЁТ", fill=MUTED, font=("Segoe UI", 8))

    def pan_start(self, event):
        current = self.canvas.find_withtag("current")
        if current and "clickable" in self.canvas.gettags(current[0]):
            return
        self._panning = True
        self.canvas.scan_mark(event.x, event.y)
        self.canvas.config(cursor="fleur")

    def pan_move(self, event):
        if self._panning:
            self.canvas.scan_dragto(event.x, event.y, gain=1)

    def pan_end(self, event):
        if self._panning:
            self._panning = False
            self.canvas.config(cursor="")

    def pan_wheel(self, event):
        step = int(-1 * (event.delta / 120))
        self.canvas.yview_scroll(step, "units")

    def pan_wheel_horizontal(self, event):
        step = int(-1 * (event.delta / 120))
        self.canvas.xview_scroll(step, "units")

    def zoom_wheel(self, event):
        self.set_zoom(self.zoom * (1.12 if event.delta > 0 else 1 / 1.12))
        return "break"

    def set_zoom(self, value):
        self.zoom = max(0.3, min(2.0, float(value)))
        self.draw()
        self.status(f"Масштаб: {self.zoom:.0%}")

    def fit_bracket(self):
        width, height = self.last_bracket_bounds
        if not width or not height:
            return
        available_width = max(1, self.canvas.winfo_width() - 20)
        available_height = max(1, self.canvas.winfo_height() - 20)
        self.set_zoom(min(1.5, available_width / width, available_height / height))
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def _finish_canvas(self, width, height):
        self.last_bracket_bounds = (width, height)
        if self.zoom != 1.0:
            self.canvas.scale("all", 0, 0, self.zoom, self.zoom)
        self.canvas.configure(scrollregion=(0, 0, width * self.zoom, height * self.zoom))

    def show_welcome(self):
        self.canvas.delete("all")
        self.zoom = 1.0

        self.root.update_idletasks()
        w = max(self.canvas.winfo_width(), 1060)
        h = max(self.canvas.winfo_height(), 660)
        self.draw_backdrop(w, h)

        cx = w / 2
        cy = h / 2

        self.canvas.create_text(
            cx - 430, cy - 250,
            text="● БЕСПЛАТНЫЙ ИНСТРУМЕНТ",
            anchor="w",
            fill=ACCENT,
            font=("Segoe UI", 9, "bold"),
        )
        self.canvas.create_text(
            cx - 430, cy - 220,
            text="Генератор турнирных сеток",
            anchor="w",
            fill=TEXT,
            font=("Segoe UI", 22, "bold"),
        )
        self.canvas.create_text(
            cx - 430, cy - 188,
            text="Single и Double Elimination, Round Robin — до 64 участников. Управление результатами, сетка и экспорт.",
            anchor="w",
            fill=MUTED,
            font=("Segoe UI", 10),
        )

        box_w = 900
        box_h = 420
        box_x1 = cx - box_w / 2
        box_x2 = cx + box_w / 2
        box_y1 = cy - 160
        box_y2 = box_y1 + box_h

        self.glow_box(box_x1, box_y1, box_x2, box_y2, fill=PANEL, outline=BORDER, radius=8)

        divider_x = box_x1 + 440
        self.canvas.create_line(divider_x, box_y1 + 20, divider_x, box_y2 - 70, fill=BORDER_SOFT, width=1)

        # LEFT COLUMN: Configurations
        lx = box_x1 + 24

        self.canvas.create_text(lx, box_y1 + 25, anchor="w", text="Название сетки", fill=MUTED, font=("Segoe UI Semibold", 9))
        self.glow_box(lx, box_y1 + 42, lx + 390, box_y1 + 78, fill=CARD, outline=BORDER, radius=6)

        title_display = self.title_var.get().strip() or "Например: Пятничный микс #4"
        self.canvas.create_text(
            lx + 14, box_y1 + 60,
            anchor="w",
            text=title_display,
            fill=TEXT,
            font=("Segoe UI", 10),
            tags=("welcome_title_display", "clickable")
        )
        self.canvas.tag_bind("welcome_title_display", "<Button-1>", lambda e: self.title_entry.focus_set())

        self.canvas.create_text(lx, box_y1 + 102, anchor="w", text="Формат турнира", fill=MUTED, font=("Segoe UI Semibold", 9))

        format_cards = [
            ("Single Elimination", "Классический олимпийский плей-офф\nпроиграл — вылетел", "single"),
            ("Double Elimination", "Верхняя и нижняя сетка: право на одну\nошибку", "double"),
            ("Round Robin", "Круговая система: каждый с каждым", "round_robin"),
        ]

        curr_mode = self.mode
        for idx, (title, desc, key) in enumerate(format_cards):
            fy1 = box_y1 + 122 + idx * 64
            fy2 = fy1 + 54
            is_active = (curr_mode == key)
            f_fill = ORANGE_TINT if is_active else CARD
            f_border = ACCENT if is_active else BORDER_SOFT

            card_tag = f"fmt_card_{key}"
            self.create_round_rect(lx, fy1, lx + 390, fy2, radius=6, fill=f_fill, outline=f_border, width=1.5 if is_active else 1, tags=("clickable", card_tag))
            self.canvas.create_text(lx + 14, fy1 + 16, anchor="w", text=("🔥 " if is_active else "") + title, fill=ACCENT if is_active else TEXT, font=("Segoe UI Semibold", 10), tags=("clickable", card_tag))
            self.canvas.create_text(lx + 14, fy1 + 36, anchor="w", text=desc, fill=MUTED, font=("Segoe UI", 8), tags=("clickable", card_tag))

            mode_name = next(k for k, v in MODES.items() if v == key)
            self.canvas.tag_bind(card_tag, "<Button-1>", lambda e, m=mode_name: self.set_mode(m))
            self.canvas.tag_bind(card_tag, "<Enter>", lambda e: self.canvas.config(cursor="hand2"))
            self.canvas.tag_bind(card_tag, "<Leave>", lambda e: self.canvas.config(cursor=""))

        # RIGHT COLUMN: Roster Preview
        rx = divider_x + 24
        self.canvas.create_text(rx, box_y1 + 25, anchor="w", text="Участники — по одному на строку", fill=MUTED, font=("Segoe UI Semibold", 9))
        self.canvas.create_text(box_x2 - 24, box_y1 + 25, anchor="e", text=f"{len(self.teams)} / {MAX_TEAMS}", fill=MUTED, font=("Consolas", 9), tags=("welcome_team_count",))

        self.glow_box(rx, box_y1 + 42, box_x2 - 24, box_y2 - 70, fill=SURFACE, outline=BORDER, radius=6)

        if not self.teams:
            self.canvas.create_text(
                (rx + box_x2 - 24) / 2,
                (box_y1 + 42 + box_y2 - 70) / 2 - 10,
                text="Ростер участников пуст",
                fill=BORDER,
                font=("Segoe UI Semibold", 11),
                tags=("welcome_roster_box", "clickable")
            )
            self.canvas.create_text(
                (rx + box_x2 - 24) / 2,
                (box_y1 + 42 + box_y2 - 70) / 2 + 15,
                text="Добавьте команды через панель слева\nили выберите готовый пресет",
                fill=MUTED,
                font=("Segoe UI", 9),
                tags=("welcome_roster_box", "clickable")
            )
        else:
            show_teams = self.teams[:9]
            for t_idx, t_name in enumerate(show_teams):
                ty = box_y1 + 60 + t_idx * 26
                self.canvas.create_text(rx + 16, ty, anchor="w", text=f"{t_idx+1:02d}.  {t_name}", fill=TEXT, font=("Consolas", 9), tags=("welcome_roster_box", "clickable"))
            if len(self.teams) > 9:
                self.canvas.create_text(rx + 16, box_y1 + 60 + 9 * 26, anchor="w", text=f"... ещё {len(self.teams) - 9} участников", fill=MUTED, font=("Segoe UI", 8), tags=("welcome_roster_box", "clickable"))

        self.canvas.tag_bind("welcome_roster_box", "<Button-1>", lambda e: self.entry.focus_set())

        # BOTTOM: Orange Action Button
        btn_y1 = box_y2 - 54
        btn_y2 = box_y2 - 14
        btn_tag = "btn_generate_main"

        self.create_round_rect(box_x1 + 24, btn_y1, box_x2 - 24, btn_y2, radius=6, fill=ACCENT, outline="", tags=("clickable", btn_tag))
        self.canvas.create_text(
            cx, (btn_y1 + btn_y2) / 2,
            text="⚡ СОЗДАТЬ ТУРНИРНУЮ СЕТКУ (Ctrl+Enter)",
            fill="#FFFFFF",
            font=("Segoe UI Semibold", 11),
            tags=("clickable", btn_tag)
        )
        self.canvas.tag_bind(btn_tag, "<Button-1>", lambda e: self.request_generate())
        self.canvas.tag_bind(btn_tag, "<Enter>", lambda e: self.canvas.config(cursor="hand2"))
        self.canvas.tag_bind(btn_tag, "<Leave>", lambda e: self.canvas.config(cursor=""))

        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self._finish_canvas(w, h)

    def draw(self):
        self.canvas.delete("all")
        if self.mode == "round_robin":
            self.draw_rr()
            self.update_progress_hud()
            return
        if not self.rounds:
            self.show_welcome()
            self.update_progress_hud()
            return

        upper_width, upper_height = self.estimate_bracket_size(self.rounds)
        lower_width = 0
        lower_height = 0
        if self.mode == "double" and self.lower_rounds:
            lower_width, lower_height = self.estimate_bracket_size(self.lower_rounds)
        total_width = max(self.canvas.winfo_width(), upper_width + 340, lower_width + 340)
        total_height = max(self.canvas.winfo_height(), upper_height + lower_height + 220)
        self.draw_backdrop(total_width, total_height)
        self.draw_header_pills(total_width)

        self.draw_bracket(self.rounds, 0, offset_y=80, total_width=total_width)
        if self.mode == "double" and self.lower_rounds:
            self.draw_bracket(self.lower_rounds, 1, offset_y=max(upper_height + 110, 500), total_width=total_width)

        champion = self.current_champion()
        champ_x1 = total_width - 270
        champ_x2 = total_width - 40
        champ_y1 = 100
        champ_y2 = 280
        self.glow_box(champ_x1, champ_y1, champ_x2, champ_y2, fill=PANEL, outline=BORDER, radius=6)
        self.canvas.create_text((champ_x1 + champ_x2) / 2, champ_y1 + 24, text="ЧЕМПИОН ТУРНИРА", fill=GOLD, font=("Segoe UI Semibold", 10))
        self.canvas.create_text((champ_x1 + champ_x2) / 2, champ_y1 + 80, text="WINNER", fill=MUTED, font=("Consolas", 18, "bold"))
        self.canvas.create_text((champ_x1 + champ_x2) / 2, champ_y1 + 125, text=self.fit_name(champion) if champion else "—", fill=TEXT, font=("Segoe UI Semibold", 14))
        sub = "Матчи завершены" if champion else "Ожидание гранд-финала"
        self.canvas.create_text((champ_x1 + champ_x2) / 2, champ_y1 + 152, text=sub, fill=MUTED, font=("Segoe UI", 9))

        self.canvas.create_rectangle(340, total_height - 54, total_width - 340, total_height - 26, fill=PANEL, outline=BORDER_SOFT)
        self.canvas.create_text(total_width / 2, total_height - 40, text="Зажмите левую кнопку мыши для свободного перемещения по сетке", fill=MUTED, font=("Segoe UI", 9))

        self._finish_canvas(total_width, total_height)
        self.update_progress_hud()

    def estimate_bracket_size(self, rounds):
        if not rounds:
            return 1200, 700
        card_w = 240
        card_h = 76
        gap = 70
        base = card_h + 24
        first = len(rounds[0]["matches"])
        width = 36 + len(rounds) * (card_w + gap) + 100
        height = 120 + max(480, first * base + 80)
        return width, height

    def draw_bracket(self, rounds, section=0, offset_y=0, total_width=1600):
        card_w = 240
        card_h = 76
        gap = 70
        left = 38
        top = offset_y + 85
        first = len(rounds[0]["matches"])
        base = card_h + 24

        centers = []
        for rnd in rounds:
            step = (first * base) / len(rnd["matches"])
            centers.append([top + (i + 0.5) * step for i in range(len(rnd["matches"]))])

        title = (
            "ВЕРХНЯЯ СЕТКА" if section == 0 and self.mode == "double" else
            "НИЖНЯЯ СЕТКА" if section else
            self.mode_var.get().upper()
        )
        self.canvas.create_text(left, offset_y + 30, anchor="w", text=title, fill=TEXT, font=("Segoe UI Semibold", 13))

        for r in range(len(centers) - 1):
            x1 = left + r * (card_w + gap) + card_w
            x2 = left + (r + 1) * (card_w + gap)
            for segment in connector_segments(centers[r], centers[r + 1], x1, x2):
                self.neon_line(*segment)

        for r, rnd in enumerate(rounds):
            x = left + r * (card_w + gap)
            self.canvas.create_text(x, top - 40, anchor="w", text=rnd["name"].upper(), fill=ACCENT, font=("Segoe UI Semibold", 10))
            self.canvas.create_text(x, top - 22, anchor="w", text="Клик — ввести счёт", fill=MUTED, font=("Segoe UI", 8))
            step = (first * base) / len(rnd["matches"])
            for m, match in enumerate(rnd["matches"]):
                y = top + (m + 0.5) * step - card_h / 2
                self.draw_match(x, y, card_w, card_h, r, m, match, section=section)

    def draw_match(self, x, y, w, h, r, m, match, section=0):
        self.glow_box(x, y, x + w, y + h, fill=CARD, outline=BORDER, radius=4)
        best_of = match.get("best_of", self.default_bo)
        self.canvas.create_text(x + 8, y - 10, anchor="w", text=f"MATCH {m + 1:02d}  •  BO{best_of}", fill=MUTED, font=("Consolas", 8))
        self.draw_team_row(x, y + 2, w, h / 2 - 2, match.get("a"), match.get("winner"), r, m, seed=m * 2 + 1, ready=bool(match.get("a_ready")), section=section, score=match.get("score_a"))
        self.draw_team_row(x, y + h / 2, w, h / 2 - 2, match.get("b"), match.get("winner"), r, m, seed=m * 2 + 2, ready=bool(match.get("b_ready")), section=section, score=match.get("score_b"))

    def draw_team_row(self, x, y, w, h, team, winner, r, m, seed=None, ready=True, section=0, score=None):
        label = team if team is not None else "BYE" if ready else "Ожидание"
        is_win = team is not None and team == winner
        row_fill = "#1A2522" if is_win else CARD_ALT
        row_outline = GREEN if is_win else BORDER_SOFT
        tag_bg = self.create_round_rect(x + 4, y + 1, x + w - 4, y + h - 1, radius=3, fill=row_fill, outline=row_outline, width=1, tags=("clickable",))

        seed_fill = BORDER if not is_win else "#1A3E39"
        self.create_round_rect(x + 8, y + 5, x + 32, y + h - 5, radius=2, fill=seed_fill, outline="", tags=("clickable",))
        self.canvas.create_text(x + 20, y + h / 2, text=f"{seed:02d}" if seed else "", fill=TEXT, font=("Consolas", 8), tags=("clickable",))

        meta = self.team_meta.get(team, {}) if team else {}
        team_color = meta.get("color", ACCENT)
        self.canvas.create_rectangle(x + 36, y + 6, x + 39, y + h - 6, fill=team_color, outline="", tags=("clickable",))

        logo = self._get_team_logo(team)
        if logo is not None:
            self.canvas.create_image(x + 51, y + h / 2, image=logo, tags=("clickable",))
        name_x = x + 66 if logo is not None else x + 46
        self.canvas.create_text(
            name_x,
            y + h / 2,
            anchor="w",
            text=("✓ " if is_win else "") + self.fit_name(label, 17),
            fill=GREEN if is_win else (MUTED if team is None else TEXT),
            font=("Segoe UI Semibold" if is_win else "Segoe UI", 9),
            tags=("clickable",),
        )

        badge_text = str(score) if score is not None else "BYE" if team is None and ready else "—"
        badge_fill = GREEN if is_win else (BORDER if score is not None else SURFACE)
        self.create_round_rect(x + w - 38, y + 5, x + w - 8, y + h - 5, radius=2, fill=badge_fill, outline="", tags=("clickable",))
        self.canvas.create_text(x + w - 23, y + h / 2, text=badge_text, fill=BG if is_win else TEXT, font=("Consolas", 8, "bold"), tags=("clickable",))

        if team:
            self.canvas.tag_bind(tag_bg, "<Button-1>", lambda e: self.open_score_dialog(section, r, m))
            self.canvas.tag_bind(tag_bg, "<Button-3>", lambda e, t=team: self.show_team_card(t))
            self.canvas.tag_bind(tag_bg, "<Enter>", lambda e, i=tag_bg: self.canvas.itemconfig(i, outline=ACCENT, width=1))
            self.canvas.tag_bind(tag_bg, "<Leave>", lambda e, i=tag_bg, o=row_outline: self.canvas.itemconfig(i, outline=o, width=1))

        overlapping = self.canvas.find_enclosed(x + 4, y + 1, x + w - 4, y + h - 1)
        for item in overlapping:
            if team:
                self.canvas.tag_bind(item, "<Button-1>", lambda e: self.open_score_dialog(section, r, m))
                self.canvas.tag_bind(item, "<Button-3>", lambda e, t=team: self.show_team_card(t))
            self.canvas.addtag_withtag("clickable", item)

    def draw_rr(self):
        width = max(self.canvas.winfo_width(), 1320)
        height = max(self.canvas.winfo_height(), 760)
        self.draw_backdrop(width, height)
        self.draw_header_pills(width)

        ranked, table = self.rr_table()

        self.canvas.create_text(34, 76, anchor="w", text="ROUND ROBIN // ТАБЛИЦА ЛИГИ", fill=TEXT, font=("Segoe UI Semibold", 14))
        self.canvas.create_text(width - 34, 76, anchor="e", text=f"Всего матчей: {len(self.rr_matches)}", fill=MUTED, font=("Segoe UI", 9))

        self.glow_box(34, 100, 480, 100 + 40 + 34 * max(6, len(ranked)), fill=PANEL, outline=BORDER, radius=6)
        self.canvas.create_text(52, 122, anchor="w", text="ПОЛОЖЕНИЕ В ТАБЛИЦЕ", fill=ACCENT, font=("Segoe UI Semibold", 10))
        heads = ["#", "Команда", "W", "L", "PTS"]
        cols = [52, 90, 310, 360, 420]
        for col, head in zip(cols, heads):
            self.canvas.create_text(col, 150, anchor="w", text=head, fill=MUTED, font=("Consolas", 9, "bold"))
        row_y = 175
        for i, team in enumerate(ranked, 1):
            fill = CARD if i % 2 else PANEL_ALT
            self.create_round_rect(44, row_y - 12, 470, row_y + 14, radius=3, fill=fill, outline="")
            values = [f"{i:02d}", self.fit_name(team, 20), str(table[team]["w"]), str(table[team]["l"]), str(table[team]["p"])]
            for idx, val in enumerate(values):
                color = GOLD if idx == 0 and i == 1 else (TEXT if idx != 4 else ACCENT)
                font = ("Consolas", 9, "bold") if idx in (0, 4) else ("Segoe UI", 9)
                self.canvas.create_text(cols[idx], row_y, anchor="w", text=val, fill=color, font=font)
            row_y += 30

        card_x = 510
        card_y = 100
        cols = 2
        card_w = 370
        card_h = 76
        total_rows = math.ceil(len(self.rr_matches) / cols)
        panel_h = max(520, 60 + total_rows * (card_h + 10))
        self.glow_box(card_x, card_y, width - 34, card_y + panel_h, fill=PANEL, outline=BORDER, radius=6)
        self.canvas.create_text(card_x + 18, card_y + 20, anchor="w", text="МАТЧИ ТУРА", fill=ACCENT, font=("Segoe UI Semibold", 10))
        self.canvas.create_text(width - 50, card_y + 20, anchor="e", text="Кликните на победителя", fill=MUTED, font=("Segoe UI", 8))

        start_y = card_y + 46
        for i, match in enumerate(self.rr_matches):
            col = i % cols
            row = i // cols
            x = card_x + 16 + col * (card_w + 14)
            y = start_y + row * (card_h + 10)
            self.draw_rr_match(x, y, card_w, card_h, i, match)

        total_height = max(height, card_y + panel_h + 40)
        self._finish_canvas(width, total_height)
        if self.rr_matches and all(m["winner"] for m in self.rr_matches):
            self.status(f"Лидер по очкам: {ranked[0]}")

    def draw_rr_match(self, x, y, w, h, index, match):
        self.glow_box(x, y, x + w, y + h, fill=CARD, outline=BORDER_SOFT, radius=4)
        self.canvas.create_text(x + 10, y + 12, anchor="w", text=f"MATCH {index + 1:02d}  •  BO{match.get('best_of', self.default_bo)}", fill=MUTED, font=("Consolas", 8))
        teams = (match["a"], match["b"])
        for k, team in enumerate(teams):
            win = team == match["winner"]
            yy = y + 24 + k * 22
            row_fill = "#1A2522" if win else CARD_ALT
            row_outline = GREEN if win else BORDER_SOFT
            row = self.create_round_rect(x + 8, yy, x + w - 8, yy + 18, radius=2, fill=row_fill, outline=row_outline, width=1, tags=("clickable",))
            self.canvas.create_text(x + 14, yy + 9, anchor="w", text=("✓ " if win else "") + self.fit_name(team, 24), fill=GREEN if win else TEXT, font=("Segoe UI", 8), tags=("clickable",))
            score = match.get("score_a" if k == 0 else "score_b")
            self.canvas.create_text(x + w - 16, yy + 9, anchor="e", text=str(score) if score is not None else "—", fill=GREEN if win else MUTED, font=("Consolas", 8), tags=("clickable",))
            self.canvas.tag_bind(row, "<Button-1>", lambda e: self.open_rr_score_dialog(index))
            self.canvas.tag_bind(row, "<Button-3>", lambda e, t=team: self.show_team_card(t))
            for item in self.canvas.find_enclosed(x + 8, yy, x + w - 8, yy + 18):
                self.canvas.addtag_withtag("clickable", item)
                self.canvas.tag_bind(item, "<Button-1>", lambda e: self.open_rr_score_dialog(index))
                self.canvas.tag_bind(item, "<Button-3>", lambda e, t=team: self.show_team_card(t))
