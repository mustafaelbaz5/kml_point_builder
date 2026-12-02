from __future__ import annotations

import threading
import tkinter as tk
import os
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .builder import build_project
from .models import BuildOptions


class Application(ttk.Frame):
    def __init__(self, root: tk.Tk) -> None:
        super().__init__(root, padding=20)
        self.root = root
        self.source = tk.StringVar()
        self.output = tk.StringVar()
        self.association = tk.StringVar()
        self.last_output = None
        self.status = tk.StringVar(value="جاهز لاختيار ملف KML أو KMZ.")
        self.grid(sticky="nsew")
        self._build()

    def _build(self) -> None:
        self.root.title("أداة تجهيز خرائط الجمعيات")
        self.root.minsize(760, 470)
        ttk.Label(self, text="تجهيز خرائط الجمعيات", font=("Segoe UI", 20, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w"
        )
        ttk.Label(
            self, text="تحويل القطع والنقاط وتجهيز ملفات ArcGIS وQField في مجلد واحد."
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 18))
        self._file_row(2, "ملف الإدخال", self.source, self._select_source, "KML أو KMZ")
        self._file_row(
            3, "مجلد الإخراج", self.output, self._select_output, "اختيار مجلد"
        )
        ttk.Label(self, text="اسم الجمعية").grid(row=4, column=0, sticky="w", pady=5)
        ttk.Entry(self, textvariable=self.association).grid(row=4, column=1, sticky="ew", pady=5)
        ttk.Separator(self).grid(row=5, column=0, columnspan=3, sticky="ew", pady=15)
        ttk.Label(
            self,
            text="الناتج: GeoDatabase ونسخة ZIP، وGeoPackage وKML ومشروع QField ومجلد الصور.",
            wraplength=620,
        ).grid(row=6, column=0, columnspan=3, sticky="w")
        self.run_button = ttk.Button(self, text="إنشاء المشروع", command=self._run)
        self.run_button.grid(row=7, column=0, sticky="w", pady=22)
        self.open_button = ttk.Button(self, text="فتح مجلد النتائج", command=self._open_output, state="disabled")
        self.open_button.grid(row=7, column=1, sticky="w")
        self.progress_bar = ttk.Progressbar(self, mode="indeterminate")
        self.progress_bar.grid(row=8, column=0, columnspan=3, sticky="ew", pady=(0, 10))
        ttk.Label(self, textvariable=self.status, wraplength=620).grid(
            row=9, column=0, columnspan=3, sticky="w"
        )
        self.columnconfigure(1, weight=1)

    def _file_row(
        self, row: int, label: str, variable: tk.StringVar, command, button: str
    ) -> None:
        ttk.Label(self, text=label).grid(row=row, column=0, sticky="w", pady=5)
        ttk.Entry(self, textvariable=variable, width=62).grid(
            row=row, column=1, sticky="ew", pady=5
        )
        ttk.Button(self, text=button, command=command).grid(
            row=row, column=2, padx=(8, 0)
        )

    def _select_source(self) -> None:
        value = filedialog.askopenfilename(filetypes=[("KML/KMZ", "*.kml *.kmz")])
        if value:
            self.source.set(value)
            self.association.set(Path(value).parent.name)
            if not self.output.get():
                self.output.set(str(Path(value).parent))

    def _select_output(self) -> None:
        value = filedialog.askdirectory()
        if value:
            self.output.set(value)

    def _run(self) -> None:
        if not self.source.get() or not self.output.get() or not self.association.get().strip():
            messagebox.showerror(
                "بيانات ناقصة", "اختر ملف الإدخال ومجلد الإخراج واكتب اسم الجمعية أولًا."
            )
            return
        self.run_button.state(["disabled"])
        self.open_button.state(["disabled"])
        self.progress_bar.start(12)
        self.status.set("جارٍ قراءة الملف وإنشاء القطع والنقاط المرجعية…")
        options = BuildOptions(
            Path(self.source.get()),
            Path(self.output.get()),
            Path(self.source.get()).stem,
            association_name=self.association.get().strip(),
            progress=lambda message: self.root.after(0, lambda: self.status.set(message)),
        )
        threading.Thread(target=self._work, args=(options,), daemon=True).start()

    def _work(self, options: BuildOptions) -> None:
        try:
            result = build_project(options)
            self.last_output = result.output_directory
            message = (
                f"تم إنشاء {result.parcel_count} قطعة و{result.point_count} نقطة.\n"
                f"مجلد النتائج: {result.output_directory}\n"
                f"GeoPackage: {result.geopackage}\n"
                f"GeoDatabase: {result.geodatabase}\n"
                f"ZIP: {result.geodatabase_zip}\n"
                f"KML: {result.kml}\n"
                f"مشروع QField: {result.qgis_project}\n"
                f"مجلد الصور: {result.attachments_directory}"
            )
            if result.warnings:
                message += "\n\nتنبيهات:\n" + "\n".join(result.warnings)
            self.root.after(0, lambda: self._complete(message, False))
        except Exception as error:  # surfaced clearly to the operator
            # Keep the text, not the exception variable: Python clears the
            # latter after ``except`` to avoid reference cycles.
            error_message = str(error)
            self.root.after(0, lambda: self._complete(error_message, True))

    def _complete(self, message: str, failed: bool) -> None:
        self.progress_bar.stop()
        self.run_button.state(["!disabled"])
        if not failed:
            self.open_button.state(["!disabled"])
        self.status.set(message)
        (messagebox.showerror if failed else messagebox.showinfo)(
            "تعذر إنشاء المشروع" if failed else "اكتمل", message
        )

    def _open_output(self) -> None:
        if self.last_output:
            os.startfile(self.last_output)


def main() -> None:
    root = tk.Tk()
    Application(root)
    root.mainloop()
