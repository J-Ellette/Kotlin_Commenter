"""Desktop interface for adding comments to Kotlin files."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from commenter import STYLES, add_comment, find_kotlin_files, format_comment


class CommenterApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Kotlin Commenter")
        self.geometry("650x440")
        self.minsize(480, 360)

        self.folder = tk.StringVar()
        self.style = tk.StringVar(value=STYLES[0])

        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(4, weight=1)

        ttk.Label(frame, text="Kotlin folder").grid(row=0, column=0, sticky="w")
        folder_row = ttk.Frame(frame)
        folder_row.grid(row=1, column=0, sticky="ew", pady=(4, 12))
        folder_row.columnconfigure(0, weight=1)
        ttk.Entry(folder_row, textvariable=self.folder).grid(row=0, column=0, sticky="ew")
        ttk.Button(folder_row, text="Browse...", command=self.choose_folder).grid(row=0, column=1, padx=(8, 0))

        ttk.Label(frame, text="Comment style").grid(row=2, column=0, sticky="w")
        ttk.Combobox(frame, textvariable=self.style, values=STYLES, state="readonly").grid(
            row=3, column=0, sticky="w", pady=(4, 12)
        )

        text_frame = ttk.Frame(frame)
        text_frame.grid(row=4, column=0, sticky="nsew")
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(1, weight=1)
        ttk.Label(text_frame, text="Comment text").grid(row=0, column=0, sticky="w")
        self.text = ScrolledText(text_frame, wrap="word", height=8)
        self.text.grid(row=1, column=0, sticky="nsew", pady=(4, 12))

        ttk.Label(frame, text="Comments are added to every .kt file, including subfolders.").grid(
            row=5, column=0, sticky="w"
        )
        ttk.Button(frame, text="Add comments...", command=self.apply_comments).grid(
            row=6, column=0, sticky="e", pady=(12, 0)
        )

    def choose_folder(self) -> None:
        folder = filedialog.askdirectory(parent=self, title="Choose a Kotlin folder")
        if folder:
            self.folder.set(folder)

    def apply_comments(self) -> None:
        text = self.text.get("1.0", "end-1c")
        style = self.style.get()
        try:
            format_comment(text, style)
            if not self.folder.get().strip():
                raise ValueError("Choose an existing folder.")
            folder = Path(self.folder.get()).expanduser()
            files = find_kotlin_files(folder)
        except (ValueError, OSError) as error:
            messagebox.showerror("Cannot continue", str(error), parent=self)
            return

        if not files:
            messagebox.showinfo("No Kotlin files", "No .kt files were found.", parent=self)
            return
        if not messagebox.askyesno(
            "Confirm changes",
            f"Add this comment to {len(files)} .kt file(s) in:\n{folder}\n\n"
            "Existing files will be modified. Back up or commit your work first.",
            parent=self,
        ):
            return

        errors = []
        for path in files:
            try:
                add_comment(path, text, style)
            except (OSError, ValueError) as error:
                errors.append(f"{path}: {error}")

        if errors:
            self.show_errors(len(files) - len(errors), errors)
        else:
            messagebox.showinfo("Finished", f"Updated {len(files)} file(s).", parent=self)

    def show_errors(self, updated: int, errors: list[str]) -> None:
        window = tk.Toplevel(self)
        window.title("Some files could not be updated")
        window.geometry("700x350")
        ttk.Label(window, text=f"Updated {updated} file(s); {len(errors)} failed.", padding=10).pack(anchor="w")
        details = ScrolledText(window, wrap="word")
        details.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        details.insert("1.0", "\n".join(errors))
        details.configure(state="disabled")
        ttk.Button(window, text="Close", command=window.destroy).pack(pady=(0, 10))


if __name__ == "__main__":
    CommenterApp().mainloop()
