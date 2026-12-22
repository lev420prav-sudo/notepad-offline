import json
import os
import re
from datetime import datetime
from pathlib import Path
import flet as ft


def parse_amount(raw: str) -> float:
    cleaned = raw.strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
    if not re.match(r"^[+-]?\d+(?:\.\d+)?$", cleaned):
        return 0.0
    return float(cleaned)


def fmt_amount(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return f"{int(round(val)):,}".replace(",", " ")
    return f"{val:,.2f}".replace(",", " ").replace(".", ",")


def fmt_signed(val: float) -> str:
    return f"{'+' if val > 0 else ''}{fmt_amount(val)}"


def amount_color(val: float) -> str:
    if val > 0:
        return "#4ade80"
    if val < 0:
        return "#f87171"
    return "#9aa3b2"


class LocalStorage:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.notes_file = self.base_dir / "notes.json"
        self.finance_file = self.base_dir / "finance.json"
        self.debts_file = self.base_dir / "debts.json"

    def _read_list(self, path: Path, default: list) -> list:
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return data
            except Exception:
                pass
        return list(default)

    def _write_list(self, path: Path, data: list) -> None:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def load_notes(self) -> list:
        default = [{"id": 1, "title": "Заметка 1", "body": ""}]
        data = self._read_list(self.notes_file, default)
        if not data:
            return list(default)
        for i, item in enumerate(data, start=1):
            if not isinstance(item, dict):
                data[i - 1] = {"id": i, "title": f"Заметка {i}", "body": ""}
            else:
                item.setdefault("id", i)
                item.setdefault("title", f"Заметка {i}")
                item.setdefault("body", "")
        return data

    def save_notes(self, data: list) -> None:
        self._write_list(self.notes_file, data)

    def load_finance(self) -> list:
        return self._read_list(self.finance_file, [])

    def save_finance(self, data: list) -> None:
        self._write_list(self.finance_file, data)

    def load_debts(self) -> list:
        return self._read_list(self.debts_file, [])

    def save_debts(self, data: list) -> None:
        self._write_list(self.debts_file, data)


def resolve_storage_dir() -> Path:
    for env_key in ("FLET_APP_STORAGE_DATA", "FLET_APP_STORAGE_TEMP"):
        val = os.environ.get(env_key)
        if val:
            return Path(val) / "offline_notepad_data"
    return Path(__file__).resolve().parent / "data"


def main(page: ft.Page):
    page.title = "Блокнот Офлайн"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#121418"
    page.padding = 12
    page.theme = ft.Theme(
        color_scheme_seed="#3b82f6",
        use_material3=True,
    )

    storage = LocalStorage(resolve_storage_dir())
    notes = storage.load_notes()
    finance = storage.load_finance()
    debts = storage.load_debts()
    current_note_idx = 0

    def close_dialog(dlg: ft.AlertDialog):
        dlg.open = False
        page.update()

    def open_dialog(dlg: ft.AlertDialog):
        if hasattr(page, "show_dialog"):
            page.show_dialog(dlg)
        else:
            if dlg not in page.overlay:
                page.overlay.append(dlg)
            page.dialog = dlg
            dlg.open = True
        page.update()

    # =========================================================
    # 1. ВКЛАДКА «ЗАМЕТКИ» (с поиском и списком заметок)
    # =========================================================
    search_field = ft.TextField(
        hint_text="Поиск по заметкам...",
        prefix_icon=ft.Icons.SEARCH,
        bgcolor="#191c22",
        border_color="#2a2f3a",
        height=44,
        content_padding=ft.Padding.symmetric(horizontal=12, vertical=8),
    )
    notes_chips_row = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=6)
    note_title = ft.TextField(
        label="Название",
        value=notes[current_note_idx].get("title", ""),
        bgcolor="#191c22",
        border_color="#2a2f3a",
        height=46,
    )
    note_area = ft.TextField(
        value=notes[current_note_idx].get("body", ""),
        multiline=True,
        min_lines=14,
        max_lines=28,
        border_color="#2a2f3a",
        focused_border_color="#3b82f6",
        bgcolor="#191c22",
        color="#e6edf7",
        hint_text="Текст заметки...",
    )

    def save_current_note(_e=None):
        notes[current_note_idx]["title"] = (note_title.value or "").strip() or f"Заметка {current_note_idx + 1}"
        notes[current_note_idx]["body"] = note_area.value or ""
        storage.save_notes(notes)
        render_notes_list()

    def select_note(idx: int):
        nonlocal current_note_idx
        save_current_note()
        current_note_idx = idx
        note_title.value = notes[current_note_idx].get("title", "")
        note_area.value = notes[current_note_idx].get("body", "")
        render_notes_list()
        page.update()

    def add_note():
        nonlocal current_note_idx
        save_current_note()
        new_id = max((n.get("id", 0) for n in notes), default=0) + 1
        notes.insert(0, {"id": new_id, "title": f"Заметка {new_id}", "body": ""})
        current_note_idx = 0
        storage.save_notes(notes)
        note_title.value = notes[0]["title"]
        note_area.value = ""
        render_notes_list()
        page.update()

    def delete_current_note():
        nonlocal current_note_idx
        if len(notes) <= 1:
            notes[0] = {"id": 1, "title": "Заметка 1", "body": ""}
            current_note_idx = 0
        else:
            notes.pop(current_note_idx)
            current_note_idx = min(current_note_idx, len(notes) - 1)
        storage.save_notes(notes)
        note_title.value = notes[current_note_idx].get("title", "")
        note_area.value = notes[current_note_idx].get("body", "")
        render_notes_list()
        page.update()

    def render_notes_list(_e=None):
        q = (search_field.value or "").strip().lower()
        notes_chips_row.controls.clear()
        for idx, n in enumerate(notes):
            title = (n.get("title") or "").strip() or f"Заметка {idx + 1}"
            body = n.get("body") or ""
            if q and q not in title.lower() and q not in body.lower():
                continue
            active = idx == current_note_idx
            notes_chips_row.controls.append(
                ft.Container(
                    bgcolor="#2563eb" if active else "#1e232d",
                    border_radius=8,
                    padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    on_click=lambda _e, i=idx: select_note(i),
                    content=ft.Text(title, color="#ffffff" if active else "#cbd5e1", max_lines=1),
                )
            )
        if not notes_chips_row.controls:
            notes_chips_row.controls.append(ft.Text("Ничего не найдено", color="#8b95a5", size=13))
        page.update()

    search_field.on_change = render_notes_list
    note_title.on_change = save_current_note
    note_area.on_change = save_current_note

    notes_tab = ft.Column(
        [
            ft.Row(
                [
                    ft.Text("Заметки", size=20, weight=ft.FontWeight.BOLD),
                    ft.Row(
                        [
                            ft.IconButton(icon=ft.Icons.ADD, tooltip="Новая заметка", on_click=lambda _e: add_note()),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color="#f87171",
                                tooltip="Удалить заметку",
                                on_click=lambda _e: delete_current_note(),
                            ),
                        ],
                        spacing=0,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            search_field,
            notes_chips_row,
            note_title,
            note_area,
        ],
        expand=True,
        spacing=8,
    )

    # =========================================================
    # 2. ВКЛАДКА «ФИНАНСЫ» (добавление, правка по тапу, итог)
    # =========================================================
    fin_amount = ft.TextField(label="Сумма", width=120, bgcolor="#191c22", border_color="#2a2f3a")
    fin_desc = ft.TextField(label="Описание", expand=True, bgcolor="#191c22", border_color="#2a2f3a")
    fin_list = ft.ListView(expand=True, spacing=6)
    fin_total = ft.Text("Итого: 0", size=18, weight=ft.FontWeight.BOLD)

    def edit_finance_dialog(idx: int):
        row = finance[idx]
        e_date = ft.TextField(label="Дата", value=str(row.get("date", "")), bgcolor="#191c22")
        e_amount = ft.TextField(label="Сумма", value=str(row.get("amount", "")), bgcolor="#191c22")
        e_desc = ft.TextField(label="Описание", value=str(row.get("desc", "")), bgcolor="#191c22")

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Редактировать запись"),
            content=ft.Column([e_date, e_amount, e_desc], tight=True, spacing=8),
            actions=[
                ft.TextButton("Отмена", on_click=lambda _e: close_dialog(dlg)),
                ft.FilledButton(
                    "Сохранить",
                    on_click=lambda _e: (
                        finance.__setitem__(
                            idx,
                            {
                                "date": (e_date.value or "").strip() or datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "amount": (e_amount.value or "0").strip(),
                                "desc": (e_desc.value or "").strip(),
                            },
                        ),
                        storage.save_finance(finance),
                        close_dialog(dlg),
                        render_finance(),
                    ),
                ),
            ],
        )
        open_dialog(dlg)

    def render_finance():
        fin_list.controls.clear()
        total = 0.0
        for idx, row in enumerate(finance):
            val = parse_amount(str(row.get("amount", "0")))
            total += val
            fin_list.controls.append(
                ft.Container(
                    bgcolor="#191c22",
                    border_radius=10,
                    padding=10,
                    on_click=lambda _e, i=idx: edit_finance_dialog(i),
                    content=ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(row.get("desc") or "Без описания", color="#e6edf7", weight=ft.FontWeight.W_500),
                                    ft.Text(row.get("date", ""), size=12, color="#8b95a5"),
                                ],
                                expand=True,
                                spacing=2,
                            ),
                            ft.Text(fmt_signed(val), color=amount_color(val), weight=ft.FontWeight.BOLD, size=15),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color="#f87171",
                                on_click=lambda _e, i=idx: del_finance(i),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )
        fin_total.value = f"Итого: {fmt_signed(total)}"
        fin_total.color = amount_color(total)
        page.update()

    def add_finance(_e=None):
        if not (fin_amount.value or "").strip():
            return
        finance.append(
            {
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "amount": fin_amount.value.strip(),
                "desc": (fin_desc.value or "").strip(),
            }
        )
        storage.save_finance(finance)
        fin_amount.value = ""
        fin_desc.value = ""
        render_finance()

    def del_finance(idx: int):
        if 0 <= idx < len(finance):
            finance.pop(idx)
            storage.save_finance(finance)
            render_finance()

    finance_tab = ft.Column(
        [
            ft.Text("Финансы", size=20, weight=ft.FontWeight.BOLD),
            ft.Row([fin_amount, fin_desc, ft.FilledButton("+", on_click=add_finance)]),
            fin_list,
            ft.Container(bgcolor="#1d222b", border_radius=10, padding=12, content=fin_total),
        ],
        expand=True,
        spacing=10,
    )

    # =========================================================
    # 3. ВКЛАДКА «ДОЛГИ» (баланс по людям, правка по тапу, итог)
    # =========================================================
    debt_name = ft.TextField(label="Имя", expand=True, bgcolor="#191c22", border_color="#2a2f3a")
    debt_amount = ft.TextField(label="Сумма", width=120, bgcolor="#191c22", border_color="#2a2f3a")
    debt_balances_row = ft.Row(wrap=True, spacing=6, run_spacing=6)
    debt_list = ft.ListView(expand=True, spacing=6)
    debt_total = ft.Text("Итого: 0", size=18, weight=ft.FontWeight.BOLD)

    def edit_debt_dialog(idx: int):
        row = debts[idx]
        e_date = ft.TextField(label="Дата", value=str(row.get("date", "")), bgcolor="#191c22")
        e_name = ft.TextField(label="Имя", value=str(row.get("name", "")), bgcolor="#191c22")
        e_amount = ft.TextField(label="Сумма", value=str(row.get("amount", "")), bgcolor="#191c22")

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Редактировать долг"),
            content=ft.Column([e_date, e_name, e_amount], tight=True, spacing=8),
            actions=[
                ft.TextButton("Отмена", on_click=lambda _e: close_dialog(dlg)),
                ft.FilledButton(
                    "Сохранить",
                    on_click=lambda _e: (
                        debts.__setitem__(
                            idx,
                            {
                                "date": (e_date.value or "").strip() or datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "name": (e_name.value or "").strip(),
                                "amount": (e_amount.value or "0").strip(),
                            },
                        ),
                        storage.save_debts(debts),
                        close_dialog(dlg),
                        render_debts(),
                    ),
                ),
            ],
        )
        open_dialog(dlg)

    def render_debts():
        debt_list.controls.clear()
        debt_balances_row.controls.clear()
        total = 0.0
        by_person: dict[str, float] = {}

        for idx, row in enumerate(debts):
            name = (row.get("name") or "").strip() or "Без имени"
            val = parse_amount(str(row.get("amount", "0")))
            total += val
            by_person[name] = by_person.get(name, 0.0) + val

            debt_list.controls.append(
                ft.Container(
                    bgcolor="#191c22",
                    border_radius=10,
                    padding=10,
                    on_click=lambda _e, i=idx: edit_debt_dialog(i),
                    content=ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(name, color="#e6edf7", weight=ft.FontWeight.W_500),
                                    ft.Text(row.get("date", ""), size=12, color="#8b95a5"),
                                ],
                                expand=True,
                                spacing=2,
                            ),
                            ft.Text(fmt_signed(val), color=amount_color(val), weight=ft.FontWeight.BOLD, size=15),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color="#f87171",
                                on_click=lambda _e, i=idx: del_debt(i),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )

        for person, bal in sorted(by_person.items(), key=lambda item: item[0].lower()):
            if abs(bal) < 1e-9:
                continue
            debt_balances_row.controls.append(
                ft.Container(
                    bgcolor="#1a1f29",
                    border_radius=8,
                    padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                    content=ft.Text(
                        f"{person}: {fmt_signed(bal)}",
                        color=amount_color(bal),
                        size=13,
                        weight=ft.FontWeight.W_500,
                    ),
                )
            )

        debt_total.value = f"Итого: {fmt_signed(total)}"
        debt_total.color = amount_color(total)
        page.update()

    def add_debt(_e=None):
        if not (debt_name.value or "").strip() and not (debt_amount.value or "").strip():
            return
        debts.append(
            {
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "name": (debt_name.value or "").strip(),
                "amount": (debt_amount.value or "0").strip(),
            }
        )
        storage.save_debts(debts)
        debt_name.value = ""
        debt_amount.value = ""
        render_debts()

    def del_debt(idx: int):
        if 0 <= idx < len(debts):
            debts.pop(idx)
            storage.save_debts(debts)
            render_debts()

    debts_tab = ft.Column(
        [
            ft.Text("Долги", size=20, weight=ft.FontWeight.BOLD),
            ft.Row([debt_name, debt_amount, ft.FilledButton("+", on_click=add_debt)]),
            debt_balances_row,
            debt_list,
            ft.Container(bgcolor="#1d222b", border_radius=10, padding=12, content=debt_total),
        ],
        expand=True,
        spacing=10,
    )

    body = ft.Container(content=notes_tab, expand=True)

    def on_nav(e):
        idx = e.control.selected_index
        if idx == 0:
            body.content = notes_tab
            render_notes_list()
        elif idx == 1:
            body.content = finance_tab
            render_finance()
        else:
            body.content = debts_tab
            render_debts()
        page.update()

    page.navigation_bar = ft.NavigationBar(
        bgcolor="#181b21",
        selected_index=0,
        on_change=on_nav,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.EDIT_NOTE, label="Заметки"),
            ft.NavigationBarDestination(icon=ft.Icons.ACCOUNT_BALANCE_WALLET, label="Финансы"),
            ft.NavigationBarDestination(icon=ft.Icons.PEOPLE_ALT, label="Долги"),
        ],
    )

    page.add(body)
    render_notes_list()
    render_finance()
    render_debts()


ft.run(main)
