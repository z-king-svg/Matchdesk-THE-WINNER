import datetime as dt
from pathlib import Path
from tkinter import filedialog, messagebox
from settings import (
    ACCENT,
    BG,
    BORDER,
    CARD,
    CARD_ALT,
    GOLD,
    GREEN,
    LINE,
    MUTED,
    PANEL,
    TEXT,
)
from bracket_view import connector_segments


class TournamentExport:
    def export_certificate(self):
        champion = self.current_champion()
        if not champion:
            messagebox.showinfo("Диплом", "Сначала определите победителя турнира.")
            return
        safe_name = "".join(char if char.isalnum() else "_" for char in champion).strip("_") or "winner"
        path = filedialog.asksaveasfilename(
            title="PDF-диплом победителя",
            defaultextension=".pdf",
            initialfile=f"diplom_{safe_name}.pdf",
            filetypes=[("PDF", "*.pdf")],
        )
        if not path:
            return
        try:
            self.create_certificate(path, champion)
            self.status(f"Диплом сохранён: {Path(path).name}")
        except Exception as exc:
            messagebox.showerror("Ошибка диплома", str(exc))

    def create_certificate(self, path, champion, certificate_date=None):
        from reportlab.lib.colors import HexColor
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfgen import canvas

        font_paths = [
            Path("C:/Windows/Fonts/arial.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
            Path("/Library/Fonts/Arial.ttf")
        ]
        bold_paths = [
            Path("C:/Windows/Fonts/arialbd.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
            Path("/Library/Fonts/Arial Bold.ttf")
        ]
        regular = next((font for font in font_paths if font.is_file()), None)
        bold = next((font for font in bold_paths if font.is_file()), None)

        if regular is not None and bold is not None:
            try:
                pdfmetrics.registerFont(TTFont("TGRegular", str(regular)))
                pdfmetrics.registerFont(TTFont("TGBold", str(bold)))
                reg_name, bold_name = "TGRegular", "TGBold"
            except Exception:
                reg_name, bold_name = "Helvetica", "Helvetica-Bold"
        else:
            reg_name, bold_name = "Helvetica", "Helvetica-Bold"

        width, height = landscape(A4)
        pdf = canvas.Canvas(str(path), pagesize=(width, height))
        pdf.setTitle(f"Диплом победителя — {champion}")
        pdf.setFillColor(HexColor(BG))
        pdf.rect(0, 0, width, height, fill=1, stroke=0)
        pdf.setStrokeColor(HexColor(BORDER))
        pdf.setLineWidth(2)
        pdf.roundRect(28, 28, width - 56, height - 56, 10, fill=0, stroke=1)

        pdf.setFillColor(HexColor(ACCENT))
        pdf.setFont(bold_name, 14)
        pdf.drawCentredString(width / 2, height - 95, "CYBERSPORT.KING // TOURNAMENT")
        pdf.setFillColor(HexColor(TEXT))
        pdf.setFont(bold_name, 30)
        pdf.drawCentredString(width / 2, height - 150, "ДИПЛОМ ПОБЕДИТЕЛЯ")
        pdf.setFillColor(HexColor(MUTED))
        pdf.setFont(reg_name, 13)
        pdf.drawCentredString(width / 2, height - 190, "Вручается команде")

        team_color = self.team_meta.get(champion, {}).get("color", ACCENT)
        pdf.setFillColor(HexColor(team_color))
        pdf.roundRect(140, height - 310, width - 280, 70, 8, fill=1, stroke=0)
        pdf.setFillColor(HexColor(TEXT))
        pdf.setFont(bold_name, 26)
        pdf.drawCentredString(width / 2, height - 285, champion[:35])

        logo_path = self.team_meta.get(champion, {}).get("logo")
        if logo_path and Path(logo_path).is_file():
            try:
                pdf.drawImage(ImageReader(logo_path), 64, height - 330, width=80, height=80, preserveAspectRatio=True, mask="auto", anchor="c")
            except Exception:
                pass

        pdf.setFillColor(HexColor(TEXT))
        tournament = self.tournament_title[:70]
        pdf.setFont(reg_name, 16)
        pdf.drawCentredString(width / 2, height - 365, f"за победу в турнире «{tournament}»")
        day = certificate_date or dt.date.today()
        pdf.setFillColor(HexColor(MUTED))
        pdf.setFont(reg_name, 11)
        pdf.drawString(62, 58, day.strftime("%d.%m.%Y"))
        pdf.drawRightString(width - 62, 58, f"Формат: {self.mode_var.get()}  •  BO{self.default_bo}")
        pdf.save()

    def export_menu(self):
        if not (self.rounds or self.rr_matches):
            messagebox.showinfo("Нет турнира", "Сначала создайте сетку турнира.")
            return
        if messagebox.askyesno("Экспорт сетки", "Экспортировать в PNG?\n\n[Да] — Высокое разрешение PNG\n[Нет] — Векторный PDF документ"):
            self.export_png()
        else:
            self.export_pdf()

    def render_export(self):
        from PIL import Image, ImageDraw, ImageFont

        cardw, cardh, gap, base_step = 240, 72, 50, 92
        if self.mode == "round_robin":
            W = 1800
            H = max(1100, 240 + len(self.teams) * 32)
        else:
            sections = [self.rounds] + ([self.lower_rounds] if self.mode == "double" and self.lower_rounds else [])
            max_rounds = max(len(section) for section in sections)
            W = max(1800, 60 + max_rounds * (cardw + gap) + 340)
            H = max(1100, 140 + sum(90 + len(section[0]["matches"]) * base_step for section in sections) + 70)
        img = Image.new("RGB", (W, H), BG)
        draw = ImageDraw.Draw(img)
        regular_candidates = [
            Path("C:/Windows/Fonts/arial.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
            Path("/Library/Fonts/Arial.ttf")
        ]
        bold_candidates = [
            Path("C:/Windows/Fonts/arialbd.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
            Path("/Library/Fonts/Arial Bold.ttf")
        ]
        regular_path = next((path for path in regular_candidates if path.is_file()), None)
        bold_path = next((path for path in bold_candidates if path.is_file()), None)
        if regular_path and bold_path:
            title_font = ImageFont.truetype(str(bold_path), 32)
            head_font = ImageFont.truetype(str(bold_path), 16)
            normal_font = ImageFont.truetype(str(regular_path), 13)
        else:
            title_font = head_font = normal_font = ImageFont.load_default()

        def paste_logo(team, x, y):
            logo_path = self.team_meta.get(team, {}).get("logo") if team else None
            if not logo_path or not Path(logo_path).is_file():
                return 0
            try:
                with Image.open(logo_path) as source:
                    logo = source.convert("RGBA")
                logo.thumbnail((16, 16))
                img.paste(logo, (int(x), int(y)), logo)
                return 20
            except Exception:
                return 0

        draw.text((45, 28), self.title_var.get().strip() or "Турнирная сетка", fill=TEXT, font=title_font)
        draw.text((45, 70), self.mode_var.get() + f" • {len(self.teams)} команд", fill=MUTED, font=normal_font)
        draw.rounded_rectangle((35, 100, W - 35, H - 35), radius=8, fill=PANEL, outline=BORDER, width=1)

        if self.mode == "round_robin":
            ranked, table = self.rr_table()
            draw.text((60, 130), "ROUND ROBIN // СТАТИСТИКА", fill=ACCENT, font=head_font)
            y = 175
            for i, team in enumerate(ranked, 1):
                draw.rounded_rectangle((55, y - 8, 680, y + 18), radius=4, fill=CARD, outline=None)
                draw.text((70, y), f"{i:02d}", fill=GOLD if i == 1 else TEXT, font=normal_font)
                draw.text((120, y), team, fill=TEXT, font=normal_font)
                draw.text((470, y), f"W {table[team]['w']}", fill=TEXT, font=normal_font)
                draw.text((540, y), f"L {table[team]['l']}", fill=TEXT, font=normal_font)
                draw.text((610, y), f"PTS {table[team]['p']}", fill=ACCENT, font=normal_font)
                y += 30
        else:
            base_x = 60

            def draw_section(rounds, section_y, title):
                draw.text((base_x, section_y), title, fill=TEXT, font=head_font)
                top = section_y + 60
                first = len(rounds[0]["matches"])
                centers = []
                for round_data in rounds:
                    step = (first * base_step) / len(round_data["matches"])
                    centers.append([top + (index + 0.5) * step for index in range(len(round_data["matches"]))])

                for round_index in range(len(centers) - 1):
                    x1 = base_x + round_index * (cardw + gap) + cardw
                    x2 = base_x + (round_index + 1) * (cardw + gap)
                    for segment in connector_segments(centers[round_index], centers[round_index + 1], x1, x2):
                        draw.line(segment, fill=LINE, width=2)

                for round_index, round_data in enumerate(rounds):
                    x = base_x + round_index * (cardw + gap)
                    draw.text((x, top - 28), round_data["name"].upper(), fill=ACCENT, font=normal_font)
                    for match_index, match in enumerate(round_data["matches"]):
                        y = centers[round_index][match_index] - cardh / 2
                        draw.rounded_rectangle((x, y, x + cardw, y + cardh), radius=4, fill=CARD, outline=BORDER)
                        a_win = match.get("a") is not None and match.get("winner") == match.get("a")
                        b_win = match.get("b") is not None and match.get("winner") == match.get("b")
                        draw.rounded_rectangle((x + 6, y + 6, x + cardw - 6, y + 30), radius=3, fill="#1A2522" if a_win else CARD_ALT)
                        draw.rounded_rectangle((x + 6, y + 36, x + cardw - 6, y + 60), radius=3, fill="#1A2522" if b_win else CARD_ALT)
                        a_label = match.get("a") or ("BYE" if match.get("a_ready") else "Ожидание")
                        b_label = match.get("b") or ("BYE" if match.get("b_ready") else "Ожидание")
                        a_color = self.team_meta.get(match.get("a"), {}).get("color", ACCENT)
                        b_color = self.team_meta.get(match.get("b"), {}).get("color", ACCENT)
                        draw.rectangle((x + 10, y + 10, x + 13, y + 26), fill=a_color)
                        draw.rectangle((x + 10, y + 40, x + 13, y + 56), fill=b_color)
                        a_logo_width = paste_logo(match.get("a"), x + 18, y + 10)
                        b_logo_width = paste_logo(match.get("b"), x + 18, y + 40)
                        draw.text((x + 20 + a_logo_width, y + 11), self.fit_name(a_label, 17), fill=GREEN if a_win else TEXT, font=normal_font)
                        draw.text((x + 20 + b_logo_width, y + 41), self.fit_name(b_label, 17), fill=GREEN if b_win else TEXT, font=normal_font)
                        if match.get("score_a") is not None:
                            draw.text((x + cardw - 26, y + 11), str(match["score_a"]), fill=GREEN if a_win else TEXT, font=normal_font)
                        if match.get("score_b") is not None:
                            draw.text((x + cardw - 26, y + 41), str(match["score_b"]), fill=GREEN if b_win else TEXT, font=normal_font)
                return top + first * base_step + 24

            next_y = draw_section(self.rounds, 125, "ВЕРХНЯЯ СЕТКА" if self.mode == "double" else self.mode_var.get().upper())
            if self.mode == "double" and self.lower_rounds:
                draw_section(self.lower_rounds, next_y + 24, "НИЖНЯЯ СЕТКА")
            champion = self.current_champion() or "—"
            draw.rounded_rectangle((W - 310, 140, W - 60, 320), radius=6, fill=PANEL, outline=BORDER, width=1)
            draw.text((W - 240, 165), "ПОБЕДИТЕЛЬ", fill=GOLD, font=head_font)
            draw.text((W - 220, 225), champion, fill=TEXT, font=head_font)

        return img

    def export_png(self):
        path = filedialog.asksaveasfilename(title="Экспорт PNG", defaultextension=".png", filetypes=[("PNG", "*.png")])
        if not path:
            return
        try:
            self.render_export().save(path, "PNG")
            self.status(f"PNG экспортирован: {Path(path).name}")
        except ImportError:
            messagebox.showerror("Pillow не установлен", "Для экспорта в PNG требуется библиотека Pillow:\npip install pillow")
        except Exception as exc:
            messagebox.showerror("Ошибка экспорта", str(exc))

    def export_pdf(self):
        path = filedialog.asksaveasfilename(title="Экспорт PDF", defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if not path:
            return
        try:
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.pdfgen import canvas
            from reportlab.lib.utils import ImageReader

            img = self.render_export()
            pdf = canvas.Canvas(path, pagesize=landscape(A4))
            W, H = landscape(A4)
            pdf.drawImage(ImageReader(img), 0, 0, width=W, height=H, preserveAspectRatio=True, anchor="c")
            pdf.save()
            self.status(f"PDF экспортирован: {Path(path).name}")
        except ImportError:
            messagebox.showerror("reportlab не установлен", "Для экспорта в PDF требуется библиотека reportlab:\npip install reportlab")
        except Exception as exc:
            messagebox.showerror("Ошибка экспорта", str(exc))
