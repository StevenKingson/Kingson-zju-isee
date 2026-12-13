"""Edit ordinary pipe tables without exposing Markdown delimiters."""
import tkinter as tk
from tkinter import messagebox, ttk
from visual_markdown import cell_markdown, cell_text, inline, table_rows


def edit_table(parent, raw, on_save):
    rows = table_rows(raw) if raw else [[" 标题一 ", " 标题二 "], [" --- ", " --- "], [" ", " "], [" ", " "]]
    if not rows:
        return
    dialog = tk.Toplevel(parent)
    dialog.transient(parent)
    dialog.title("编辑表格" if raw else "插入表格")
    width = min(900, max(630, 210 * len(rows[0]) + 100))
    height = min(540, max(350, 42 * len(rows) + 155))
    x = max(0, parent.winfo_rootx() + (parent.winfo_width() - width) // 2)
    y = max(0, parent.winfo_rooty() + (parent.winfo_height() - height) // 2)
    dialog.geometry(f"{width}x{height}+{x}+{y}")
    dialog.grab_set()
    frame = ttk.Frame(dialog, padding=14)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(1, weight=1)
    ttk.Label(frame, text="第一行为表头。可直接修改文字，链接会保留。灰色单元格含复杂格式，已保护。",
              style="Muted.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 10))
    canvas = tk.Canvas(frame, highlightthickness=0, background="#ffffff")
    vertical = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=canvas.xview)
    canvas.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    canvas.grid(row=1, column=0, sticky="nsew")
    horizontal.grid(row=2, column=0, sticky="ew")
    vertical.grid(row=1, column=1, sticky="ns")
    grid = ttk.Frame(canvas, style="Card.TFrame", padding=6)
    canvas.create_window(0, 0, window=grid, anchor="nw")
    grid.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
    dialog.bind("<MouseWheel>", lambda event: canvas.yview_scroll(-int(event.delta / 120), "units"))
    cells = {}

    def cell(i, j):
        old = rows[i][j]
        if not j:
            ttk.Label(grid, text="表头" if not i else str(i-1), style="CardMuted.TLabel",
                      width=5, anchor="center").grid(row=i, column=0, padx=3)
        label = cell_text(old)
        entry = tk.Entry(grid, relief="flat", width=24, highlightthickness=1, highlightcolor="#a24f79",
                         highlightbackground="#e6dfe4", background="#fff2f9" if not i else "#ffffff",
                         foreground="#703656" if not i else "#352a30",
                         font=("Microsoft YaHei UI", 10, "bold" if not i else "normal"))
        entry.insert(0, label)
        entry.grid(row=i, column=j+1, ipady=6, padx=1, pady=1)
        if label == "网页组件" or len(set(inline(old.strip())[1])) > 1:
            entry.configure(state="readonly")
        cells[i, j] = entry

    for i, parts in enumerate(rows):
        if i != 1:
            for j in range(len(parts)):
                cell(i, j)

    def new_row():
        rows.append([" "] * len(rows[0]))
        for j in range(len(rows[0])):
            cell(len(rows)-1, j)
        grid.update_idletasks()
        canvas.yview_moveto(1)
        canvas.xview_moveto(0)
        cells[len(rows)-1, 0].focus_set()

    def new_col():
        for i, row in enumerate(rows):
            row.append(" --- " if i == 1 else " ")
            if i != 1:
                cell(i, len(row)-1)
        grid.update_idletasks()
        canvas.yview_moveto(0)
        canvas.xview_moveto(1)
        cells[0, len(rows[0])-1].focus_set()

    def close():
        dialog.destroy()
        if parent.master is not None:
            parent.grab_set()

    def save():
        result = [row[:] for row in rows]
        for (i, j), entry in cells.items():
            try:
                result[i][j] = cell_markdown(rows[i][j], entry.get())
            except ValueError as exc:
                messagebox.showinfo("表格", str(exc), parent=dialog)
                entry.focus_set()
                return
        on_save("\n".join("|" + "|".join(row) + "|" for row in result))
        close()

    controls = ttk.Frame(frame)
    controls.grid(row=3, columnspan=2, sticky="ew", pady=(12, 0))
    ttk.Button(controls, text="＋ 行", command=new_row).pack(side="left")
    ttk.Button(controls, text="＋ 列", command=new_col).pack(side="left", padx=6)
    ttk.Button(controls, text="应用到正文", style="Accent.TButton", command=save).pack(side="right")
    ttk.Button(controls, text="取消", command=close).pack(side="right", padx=6)
    dialog.protocol("WM_DELETE_WINDOW", close)
    dialog.bind("<Escape>", lambda _: close())
    dialog.bind("<Control-s>", lambda _: save())
    cells[0, 0].focus_set()
