import json
import os
from datetime import datetime
import flet as ft


def main(page: ft.Page):
    page.title = "Notepad Offline"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0

    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "notepad_data.json")
    try:
        storage_dir = getattr(page, "storage_path", None) or base_dir
        os.makedirs(storage_dir, exist_ok=True)
        data_path = os.path.join(storage_dir, "notepad_data.json")
    except Exception:
        pass

    def load_data():
        if os.path.exists(data_path):
            try:
                with open(data_path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if isinstance(raw, dict):
                    return {
                        "notes": list(raw.get("notes") or []),
                        "finance": list(raw.get("finance") or []),
                        "debts": list(raw.get("debts") or []),
                    }
            except Exception:
                pass
        return {"notes": [], "finance": [], "debts": []}

    data = load_data()

    def save_data():
        try:
            with open(data_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def fmt_num(val: float) -> str:
        sign = "+" if val > 0 else ("-" if val < 0 else "")
        num = f"{abs(val):,.0f}".replace(",", " ")
        return f"{sign}{num}"

    def now_str() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M")

    def parse_num(raw: str):
        cleaned = (raw or "").replace(" ", "").replace("\u00a0", "").replace(",", ".").strip()
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None

    appbar_title = ft.Text("Заметки")
    page.appbar = ft.AppBar(
        title=appbar_title,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
    )

    # --- ЗАМЕТКИ ---
    notes_search = ft.TextField(
        hint_text="Поиск...",
        prefix_icon=ft.Icons.SEARCH,
        dense=True,
    )
    note_title = ft.TextField(hint_text="Заголовок", dense=True, expand=True)
    note_body = ft.TextField(
        hint_text="Текст заметки",
        multiline=True,
        min_lines=2,
        max_lines=4,
    )
    notes_list = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)

    active_dialog = {"dlg": None}

    def close_dialog():
        dlg = active_dialog["dlg"]
        if dlg is None:
            return
        dlg.open = False
        active_dialog["dlg"] = None
        if dlg in page.overlay:
            page.overlay.remove(dlg)
        page.update()

    def open_note_dialog(note=None):
        t_field = ft.TextField(label="Заголовок", value=note["title"] if note else "")
        b_field = ft.TextField(
            label="Текст",
            value=note["body"] if note else "",
            multiline=True,
            min_lines=4,
        )

        def save_note(_):
            title = (t_field.value or "").strip()
            body = (b_field.value or "").strip()
            if title or body:
                if note is not None:
                    note["title"] = title or "Без названия"
                    note["body"] = body
                    note["updated"] = now_str()
                else:
                    data["notes"].insert(
                        0,
                        {
                            "id": int(datetime.now().timestamp() * 1000),
                            "title": title or "Без названия",
                            "body": body,
                            "updated": now_str(),
                        },
                    )
                save_data()
            close_dialog()
            render_notes()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Редактировать" if note is not None else "Новая заметка"),
            content=ft.Column([t_field, b_field], tight=True, spacing=10),
            actions=[
                ft.TextButton("Отмена", on_click=lambda _: close_dialog()),
                ft.FilledButton("Сохранить", on_click=save_note),
            ],
            open=True,
        )
        active_dialog["dlg"] = dlg
        if dlg not in page.overlay:
            page.overlay.append(dlg)
        page.update()

    def delete_note(note_id):
        data["notes"] = [n for n in data["notes"] if n.get("id") != note_id]
        save_data()
        render_notes()

    def render_notes(_=None):
        q = (notes_search.value or "").strip().lower()
        notes_list.controls.clear()
        for n in data["notes"]:
            title = str(n.get("title", ""))
            body = str(n.get("body", ""))
            if q and q not in title.lower() and q not in body.lower():
                continue
            item_ref = n
            notes_list.controls.append(
                ft.Card(
                    content=ft.Container(
                        padding=12,
                        on_click=lambda _, item=item_ref: open_note_dialog(item),
                        content=ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(title, weight=ft.FontWeight.BOLD, size=16),
                                        ft.Text(
                                            body,
                                            max_lines=3,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                            color=ft.Colors.ON_SURFACE_VARIANT,
                                        ),
                                        ft.Text(
                                            str(n.get("updated", "")),
                                            size=11,
                                            color=ft.Colors.OUTLINE,
                                        ),
                                    ],
                                    expand=True,
                                    spacing=4,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color=ft.Colors.RED_300,
                                    on_click=lambda _, nid=n.get("id"): delete_note(nid),
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    )
                )
            )
        page.update()

    def add_quick_note(_):
        title = (note_title.value or "").strip()
        body = (note_body.value or "").strip()
        if not title and not body:
            return
        data["notes"].insert(
            0,
            {
                "id": int(datetime.now().timestamp() * 1000),
                "title": title or "Без названия",
                "body": body,
                "updated": now_str(),
            },
        )
        note_title.value = ""
        note_body.value = ""
        save_data()
        render_notes()

    notes_search.on_change = render_notes

    notes_tab = ft.SafeArea(
        ft.Container(
            padding=12,
            expand=True,
            content=ft.Column(
                [
                    notes_search,
                    ft.Row(
                        [note_title, ft.FilledButton("+", on_click=add_quick_note)],
                        spacing=8,
                    ),
                    note_body,
                    notes_list,
                ],
                spacing=10,
                expand=True,
            ),
        )
    )

    # --- ФИНАНСЫ ---
    fin_sign = {"value": -1}  # -1 расход, +1 доход
    fin_amount = ft.TextField(
        hint_text="Сумма",
        keyboard_type=ft.KeyboardType.NUMBER,
        expand=True,
        dense=True,
    )
    fin_desc = ft.TextField(hint_text="Описание", expand=True, dense=True)
    fin_list = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)
    fin_total_text = ft.Text("Итого: 0", weight=ft.FontWeight.BOLD, size=16)

    btn_minus = ft.Button("-", width=44)
    btn_plus = ft.Button("+", width=44)

    def sync_sign_buttons():
        if fin_sign["value"] < 0:
            btn_minus.style = ft.ButtonStyle(
                bgcolor=ft.Colors.RED_900,
                color=ft.Colors.WHITE,
            )
            btn_plus.style = ft.ButtonStyle(
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
        else:
            btn_plus.style = ft.ButtonStyle(
                bgcolor=ft.Colors.GREEN_900,
                color=ft.Colors.WHITE,
            )
            btn_minus.style = ft.ButtonStyle(
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                color=ft.Colors.ON_SURFACE_VARIANT,
            )

    def set_sign(val: int):
        fin_sign["value"] = val
        sync_sign_buttons()
        page.update()

    btn_minus.on_click = lambda _: set_sign(-1)
    btn_plus.on_click = lambda _: set_sign(1)

    def delete_finance(fid):
        data["finance"] = [x for x in data["finance"] if x.get("id") != fid]
        save_data()
        render_finance()

    def render_finance():
        fin_list.controls.clear()
        total = 0.0
        for item in data["finance"]:
            amt = float(item.get("amount", 0.0))
            total += amt
            color = ft.Colors.GREEN_400 if amt >= 0 else ft.Colors.RED_300
            fin_list.controls.append(
                ft.Card(
                    content=ft.Container(
                        padding=12,
                        content=ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(
                                            str(item.get("desc", "")),
                                            weight=ft.FontWeight.BOLD,
                                            size=15,
                                        ),
                                        ft.Text(
                                            str(item.get("date", "")),
                                            size=11,
                                            color=ft.Colors.OUTLINE,
                                        ),
                                    ],
                                    expand=True,
                                    spacing=2,
                                ),
                                ft.Text(
                                    fmt_num(amt),
                                    color=color,
                                    weight=ft.FontWeight.BOLD,
                                    size=15,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color=ft.Colors.RED_300,
                                    on_click=lambda _, fid=item.get("id"): delete_finance(fid),
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    )
                )
            )
        fin_total_text.value = f"Итого: {fmt_num(total)}"
        page.update()

    def add_finance(_):
        parsed = parse_num(fin_amount.value or "")
        if parsed is None:
            return
        val = abs(parsed)
        if val == 0:
            return
        signed_val = val * fin_sign["value"]
        desc = (fin_desc.value or "").strip() or ("Доход" if signed_val > 0 else "Расход")
        data["finance"].insert(
            0,
            {
                "id": int(datetime.now().timestamp() * 1000),
                "amount": signed_val,
                "desc": desc,
                "date": now_str(),
            },
        )
        fin_amount.value = ""
        fin_desc.value = ""
        save_data()
        render_finance()

    finance_tab = ft.SafeArea(
        ft.Container(
            padding=12,
            expand=True,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            btn_minus,
                            btn_plus,
                            fin_amount,
                            fin_desc,
                            ft.FilledButton("+", on_click=add_finance),
                        ],
                        spacing=6,
                    ),
                    fin_list,
                    ft.Container(
                        padding=10,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                        border_radius=12,
                        content=fin_total_text,
                    ),
                ],
                spacing=10,
                expand=True,
            ),
        )
    )

    # --- ДОЛГИ ---
    debt_person = ft.TextField(hint_text="Кто", expand=True, dense=True)
    debt_amount = ft.TextField(
        hint_text="Сумма",
        keyboard_type=ft.KeyboardType.NUMBER,
        width=110,
        dense=True,
    )
    debt_note = ft.TextField(hint_text="Комментарий", dense=True)
    debt_list = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)

    def delete_debt(did):
        data["debts"] = [x for x in data["debts"] if x.get("id") != did]
        save_data()
        render_debts()

    def render_debts():
        debt_list.controls.clear()
        totals = {}
        for d in data["debts"]:
            person = str(d.get("person", ""))
            totals[person] = totals.get(person, 0.0) + float(d.get("amount", 0.0))

        for d in data["debts"]:
            person = str(d.get("person", ""))
            amt = float(d.get("amount", 0.0))
            color = ft.Colors.GREEN_400 if amt >= 0 else ft.Colors.RED_300
            debt_list.controls.append(
                ft.Card(
                    content=ft.Container(
                        padding=12,
                        content=ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(
                                            f"{person}  ({fmt_num(totals.get(person, 0.0))})",
                                            weight=ft.FontWeight.BOLD,
                                            size=15,
                                        ),
                                        ft.Text(
                                            str(d.get("note", "")),
                                            color=ft.Colors.ON_SURFACE_VARIANT,
                                            size=13,
                                        ),
                                        ft.Text(
                                            str(d.get("date", "")),
                                            size=11,
                                            color=ft.Colors.OUTLINE,
                                        ),
                                    ],
                                    expand=True,
                                    spacing=2,
                                ),
                                ft.Text(
                                    fmt_num(amt),
                                    color=color,
                                    weight=ft.FontWeight.BOLD,
                                    size=15,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color=ft.Colors.RED_300,
                                    on_click=lambda _, did=d.get("id"): delete_debt(did),
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    )
                )
            )
        page.update()

    def add_debt(_):
        person = (debt_person.value or "").strip()
        amt = parse_num(debt_amount.value or "")
        if not person or amt is None or amt == 0:
            return
        data["debts"].insert(
            0,
            {
                "id": int(datetime.now().timestamp() * 1000),
                "person": person,
                "amount": amt,
                "note": (debt_note.value or "").strip(),
                "date": now_str(),
            },
        )
        debt_person.value = ""
        debt_amount.value = ""
        debt_note.value = ""
        save_data()
        render_debts()

    debts_tab = ft.SafeArea(
        ft.Container(
            padding=12,
            expand=True,
            content=ft.Column(
                [
                    ft.Row(
                        [debt_person, debt_amount, ft.FilledButton("+", on_click=add_debt)],
                        spacing=8,
                    ),
                    debt_note,
                    debt_list,
                ],
                spacing=10,
                expand=True,
            ),
        )
    )

    tabs_content = [notes_tab, finance_tab, debts_tab]
    titles = ["Заметки", "Финансы", "Долги"]
    body_container = ft.Container(content=tabs_content[0], expand=True)

    def on_nav_change(e):
        idx = e.control.selected_index
        appbar_title.value = titles[idx]
        body_container.content = tabs_content[idx]
        if idx == 0:
            render_notes()
        elif idx == 1:
            render_finance()
        elif idx == 2:
            render_debts()
        page.update()

    page.navigation_bar = ft.NavigationBar(
        selected_index=0,
        on_change=on_nav_change,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.EDIT_NOTE, label="Заметки"),
            ft.NavigationBarDestination(
                icon=ft.Icons.ACCOUNT_BALANCE_WALLET, label="Финансы"
            ),
            ft.NavigationBarDestination(icon=ft.Icons.PEOPLE, label="Долги"),
        ],
    )

    sync_sign_buttons()
    page.add(body_container)
    render_notes()
    render_finance()
    render_debts()


if __name__ == "__main__":
    ft.run(main)
