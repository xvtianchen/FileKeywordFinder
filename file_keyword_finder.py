#!/usr/bin/env python3
"""FileKeywordFinder - File keyword search and extract tool"""

import os, shutil, sys, threading, queue, locale
from datetime import datetime

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.dialogs import Messagebox
from tkinter import filedialog, Menu

# i18n
_CN = {
    "title": "FileKeywordFinder — 文件关键词检索工具",
    "ctrl": "搜索条件", "src_label": "源文件夹：", "browse": "浏览...",
    "subfolders": "包含子文件夹", "kw_label": "关键词：",
    "kw_hint": "逗号=或, 空格=且, 如 DSC05785,DSC05786",
    "search": "搜索", "dst_label": "目标文件夹：",
    "result": "搜索结果", "filename": "文件名", "path": "路径",
    "size": "大小", "date": "修改日期", "ready": "就绪",
    "select_all": "全选", "deselect_all": "取消全选",
    "copy_selected": "复制选中", "searching": "搜索中...",
    "matched": "匹配 {} 个文件", "search_done": "搜索完成，匹配 {} 个文件",
    "copying": "复制中：{}", "copying_n": "复制中 {}/{}",
    "done": "复制完成：成功 {}", "skipped": "，跳过 {}", "failed": "，失败 {}",
    "complete_title": "完成", "tip": "提示", "error": "错误",
    "confirm": "确认复制",
    "confirm_msg": "将复制 {} 个文件到：\n{}\n\n同名文件将被覆盖，是否继续？",
    "no_files": "没有选中任何文件", "set_target": "请设置目标文件夹",
    "select_src": "请先选择一个有效的源文件夹",
    "enter_kw": "请输入至少一个关键词",
    "perm_denied": "权限不足：{}", "src_missing": "源文件夹不存在，请重新选择",
    "search_err": "搜索出错：{}", "mkdir_fail": "无法创建目标文件夹：{}",
    "copy_fail": "复制失败 {}：{}", "open_fail": "无法打开文件：{}",
    "filtered": "实时筛选：{} 个文件", "path_copied": "路径已复制到剪贴板",
    "open_file": "打开文件", "open_folder": "打开所在文件夹",
    "copy_path": "复制文件路径", "yes": "OK", "no": "Cancel",
    "sel_src_title": "选择源文件夹", "sel_dst_title": "选择目标文件夹",
}
_EN = {
    "title": "FileKeywordFinder — File Keyword Search Tool",
    "ctrl": "Search Criteria", "src_label": "Source Dir:", "browse": "Browse...",
    "subfolders": "Include subfolders", "kw_label": "Keyword:",
    "kw_hint": "Comma=OR, Space=AND, e.g. DSC05785,DSC05786",
    "search": "Search", "dst_label": "Target Dir:",
    "result": "Search Results", "filename": "Filename", "path": "Path",
    "size": "Size", "date": "Date", "ready": "Ready",
    "select_all": "Select All", "deselect_all": "Deselect All",
    "copy_selected": "Copy Selected", "searching": "Searching...",
    "matched": "Matched {} files", "search_done": "Search done: {} files",
    "copying": "Copying: {}", "copying_n": "Copying {}/{}",
    "done": "Done: {} copied", "skipped": ", {} skipped", "failed": ", {} failed",
    "complete_title": "Complete", "tip": "Tip", "error": "Error",
    "confirm": "Confirm Copy",
    "confirm_msg": "Copy {} files to:\n{}\n\nOverwrite existing files?",
    "no_files": "No files selected", "set_target": "Please set a target folder",
    "select_src": "Please select a valid source folder",
    "enter_kw": "Please enter at least one keyword",
    "perm_denied": "Permission denied: {}", "src_missing": "Source folder not found",
    "search_err": "Search error: {}", "mkdir_fail": "Cannot create target folder: {}",
    "copy_fail": "Copy failed {}: {}", "open_fail": "Cannot open file: {}",
    "filtered": "Filtered: {} files", "path_copied": "Path copied to clipboard",
    "open_file": "Open File", "open_folder": "Open Folder",
    "copy_path": "Copy Path", "yes": "OK", "no": "Cancel",
    "sel_src_title": "Select Source Folder", "sel_dst_title": "Select Target Folder",
}

def _detect_lang():
    try:
        lc = locale.getdefaultlocale()[0] or ""
        return "zh" if lc.startswith("zh") else "en"
    except Exception:
        return "en"

def T(key):
    d = _CN if getattr(App, "_lang", "zh") == "zh" else _EN
    return d.get(key, key)

def format_size(size_bytes):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}" if unit != "B" else f"{size_bytes} B"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"

def format_date(timestamp):
    return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")

def parse_keywords(raw):
    """Comma=OR, Space=AND.
    "DSC05785,DSC05786" -> [["dsc05785"],["dsc05786"]]
    "DSC05785 report" -> [["dsc05785","report"]]"""
    groups = []
    for part in raw.split(","):
        kws = [kw.lower() for kw in part.split() if kw]
        if kws:
            groups.append(kws)
    return groups

def match_file(filename, groups):
    name_lower = filename.lower()
    for group in groups:
        if all(kw in name_lower for kw in group):
            return True
    return False

class SearchThread(threading.Thread):
    def __init__(self, root_dir, keyword_groups, recursive, result_queue):
        super().__init__(daemon=True)
        self.root_dir = root_dir
        self.groups = keyword_groups
        self.recursive = recursive
        self.result_queue = result_queue
        self._stop = threading.Event()

    def stop(self):
        self._stop.set()

    def run(self):
        results = []
        try:
            if self.recursive:
                for dirpath, _, filenames in os.walk(self.root_dir):
                    if self._stop.is_set():
                        return
                    for fname in filenames:
                        if match_file(fname, self.groups):
                            full = os.path.join(dirpath, fname)
                            try:
                                stat = os.stat(full)
                                results.append((full, fname, stat.st_size, stat.st_mtime))
                            except OSError:
                                results.append((full, fname, 0, 0))
            else:
                with os.scandir(self.root_dir) as entries:
                    for entry in entries:
                        if self._stop.is_set():
                            return
                        if entry.is_file() and match_file(entry.name, self.groups):
                            try:
                                stat = entry.stat()
                                results.append((entry.path, entry.name, stat.st_size, stat.st_mtime))
                            except OSError:
                                results.append((entry.path, entry.name, 0, 0))
        except PermissionError as e:
            self.result_queue.put(("error", T("perm_denied").format(e)))
            return
        except FileNotFoundError:
            self.result_queue.put(("error", T("src_missing")))
            return
        except Exception as e:
            self.result_queue.put(("error", T("search_err").format(e)))
            return
        self.result_queue.put(("results", results))

class CopyThread(threading.Thread):
    def __init__(self, files, target_dir, result_queue):
        super().__init__(daemon=True)
        self.files = files
        self.target_dir = target_dir
        self.result_queue = result_queue
        self._stop = threading.Event()

    def stop(self):
        self._stop.set()

    def run(self):
        success = skip = fail = 0
        total = len(self.files)
        try:
            os.makedirs(self.target_dir, exist_ok=True)
        except OSError as e:
            self.result_queue.put(("error", T("mkdir_fail").format(e)))
            return
        for i, src in enumerate(self.files):
            if self._stop.is_set():
                return
            fname = os.path.basename(src)
            dst = os.path.join(self.target_dir, fname)
            self.result_queue.put(("file_progress", fname))
            try:
                if os.path.exists(dst) and os.path.samefile(src, dst):
                    skip += 1
                else:
                    shutil.copy2(src, dst)
                    success += 1
            except (OSError, shutil.SameFileError) as e:
                fail += 1
                self.result_queue.put(("error", T("copy_fail").format(fname, e)))
            self.result_queue.put(("progress", (i + 1, total)))
        self.result_queue.put(("finished", (success, skip, fail)))

class App(ttk.Window):
    _lang = "zh"

    def __init__(self):
        super().__init__(themename="cosmo", title=T("title"))
        self.geometry("1150x720")
        self.minsize(850, 500)
        self._results = []
        self._results_all = []
        self._search_thread = None
        self._copy_thread = None
        self._queue = queue.Queue()
        self._check_vars = []
        self._sort_reverse = False
        self._build_ui()
        self._poll_queue()

    def _build_ui(self):
        ctrl = ttk.Labelframe(self, text=T("ctrl"), padding=10)
        ctrl.pack(fill=X, padx=10, pady=(10, 5))
        self._ctrl_frame = ctrl

        r0 = ttk.Frame(ctrl)
        r0.pack(fill=X, pady=2)
        ttk.Label(r0, text=T("src_label"), width=12).pack(side=LEFT)
        self.src_var = ttk.StringVar()
        self.src_entry = ttk.Entry(r0, textvariable=self.src_var)
        self.src_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 5))
        self._src_btn = ttk.Button(r0, text=T("browse"), command=self._browse_source, width=9)
        self._src_btn.pack(side=LEFT)

        r1 = ttk.Frame(ctrl)
        r1.pack(fill=X, pady=2)
        self.recursive_var = ttk.BooleanVar(value=True)
        self._sub_cb = ttk.Checkbutton(r1, text=T("subfolders"), variable=self.recursive_var)
        self._sub_cb.pack(side=LEFT)
        ttk.Label(r1, text="   " + T("kw_label")).pack(side=LEFT, padx=(15, 0))
        self.kw_var = ttk.StringVar()
        self.kw_entry = ttk.Entry(r1, textvariable=self.kw_var)
        self.kw_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 5))
        self.kw_entry.bind("<Return>", lambda e: self._start_search())
        self.kw_var.trace_add("write", lambda *a: self._real_time_filter())
        self._search_btn = ttk.Button(r1, text=T("search"), command=self._start_search, width=9)
        self._search_btn.pack(side=LEFT)

        r2 = ttk.Frame(ctrl)
        r2.pack(fill=X, pady=2)
        ttk.Label(r2, text=T("dst_label"), width=12).pack(side=LEFT)
        self.dst_var = ttk.StringVar()
        self.dst_entry = ttk.Entry(r2, textvariable=self.dst_var)
        self.dst_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 5))
        self._dst_btn = ttk.Button(r2, text=T("browse"), command=self._browse_target, width=9)
        self._dst_btn.pack(side=LEFT)

        lang_frame = ttk.Frame(ctrl)
        lang_frame.pack(fill=X, pady=(4, 0))
        ttk.Label(lang_frame, text="🌐").pack(side=LEFT)
        self._lang_btn = ttk.Button(lang_frame,
            text="EN" if App._lang == "zh" else "中文",
            command=self._toggle_lang, width=6)
        self._lang_btn.pack(side=LEFT, padx=3)

        result = ttk.Labelframe(self, text=T("result"), padding=10)
        result.pack(fill=BOTH, expand=True, padx=10, pady=5)
        self._result_frame = result

        tree_frame = ttk.Frame(result)
        tree_frame.pack(fill=BOTH, expand=True)

        cols = ("checked", "filename", "path", "size", "date")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="extended")
        self.tree.heading("checked", text="")
        self.tree.heading("filename", text=T("filename"))
        self.tree.heading("path", text=T("path"))
        self.tree.heading("size", text=T("size"))
        self.tree.heading("date", text=T("date"))
        self.tree.column("checked", width=30, stretch=False)
        self.tree.column("filename", width=240)
        self.tree.column("path", width=400)
        self.tree.column("size", width=90, anchor=E)
        self.tree.column("date", width=140, anchor=CENTER)

        vsb = ttk.Scrollbar(tree_frame, orient=VERTICAL, command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient=HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        for col in ("filename", "size", "date"):
            self.tree.heading(col, command=lambda c=col: self._sort_by(c))

        self.tree.bind("<Button-3>", self._tree_context_menu)
        self.tree.bind("<Double-1>", self._open_file)
        self.tree.bind("<Button-1>", self._on_tree_click)

        bot = ttk.Frame(result)
        bot.pack(fill=X, pady=(5, 0))
        self.status_label = ttk.Label(bot, text=T("ready"))
        self.status_label.pack(side=LEFT)
        self._copy_btn = ttk.Button(bot, text=T("copy_selected"), command=self._start_copy)
        self._copy_btn.pack(side=RIGHT, padx=(10, 2))
        self._desel_btn = ttk.Button(bot, text=T("deselect_all"), command=lambda: self._toggle_all(False))
        self._desel_btn.pack(side=RIGHT, padx=2)
        self._sel_btn = ttk.Button(bot, text=T("select_all"), command=lambda: self._toggle_all(True))
        self._sel_btn.pack(side=RIGHT, padx=2)

        self.progress = ttk.Progressbar(result, mode="determinate")
        self.progress.pack(fill=X, pady=(5, 0))
        self.progress.pack_forget()

        self.status_bar = ttk.Label(self, text="", relief=SUNKEN, anchor=W, padding=(5, 2))
        self.status_bar.pack(fill=X, side=BOTTOM, padx=10, pady=(0, 5))

    def _toggle_lang(self):
        App._lang = "en" if App._lang == "zh" else "zh"
        self.title(T("title"))
        self._ctrl_frame.configure(text=T("ctrl"))
        self._result_frame.configure(text=T("result"))
        self._sub_cb.configure(text=T("subfolders"))
        self._search_btn.configure(text=T("search"))
        self._src_btn.configure(text=T("browse"))
        self._dst_btn.configure(text=T("browse"))
        self._copy_btn.configure(text=T("copy_selected"))
        self._sel_btn.configure(text=T("select_all"))
        self._desel_btn.configure(text=T("deselect_all"))
        self._lang_btn.configure(text="EN" if App._lang == "zh" else "中文")
        self.tree.heading("filename", text=T("filename"))
        self.tree.heading("path", text=T("path"))
        self.tree.heading("size", text=T("size"))
        self.tree.heading("date", text=T("date"))
        self.status_label.configure(text=T("ready"))

    def _poll_queue(self):
        try:
            while True:
                msg = self._queue.get_nowait()
                kind = msg[0]
                if kind == "results":
                    self._results_all = msg[1]
                    self._results = list(self._results_all)
                    self._populate_tree()
                    self._search_btn.configure(state="normal")
                    self.progress.stop()
                    self.progress.pack_forget()
                    n = len(self._results)
                    self.status_label.configure(text=T("matched").format(n))
                    self.status_bar.configure(text=T("search_done").format(n))
                elif kind == "error":
                    self._search_btn.configure(state="normal")
                    self.progress.stop()
                    self.progress.pack_forget()
                    self.status_bar.configure(text=msg[1])
                elif kind == "file_progress":
                    self.status_bar.configure(text=T("copying").format(msg[1]))
                elif kind == "progress":
                    cur, total = msg[1]
                    self.progress["value"] = cur
                    self.status_label.configure(text=T("copying_n").format(cur, total))
                elif kind == "finished":
                    success, skip, fail = msg[1]
                    self._copy_btn.configure(state="normal")
                    self.progress.stop()
                    self.progress.pack_forget()
                    self.status_label.configure(text=T("ready"))
                    txt = T("done").format(success)
                    if skip:
                        txt += T("skipped").format(skip)
                    if fail:
                        txt += T("failed").format(fail)
                    self.status_bar.configure(text=txt)
                    Messagebox.show_info(txt, T("complete_title"))
        except queue.Empty:
            pass
        self.after(100, self._poll_queue)

    def _browse_source(self):
        folder = filedialog.askdirectory(title=T("sel_src_title"))
        if folder:
            self.src_var.set(folder)
            if not self.dst_var.get():
                self.dst_var.set(os.path.join(folder, "_search_results"))

    def _browse_target(self):
        folder = filedialog.askdirectory(title=T("sel_dst_title"))
        if folder:
            self.dst_var.set(folder)

    def _start_search(self):
        src = self.src_var.get().strip()
        if not src or not os.path.isdir(src):
            Messagebox.show_warning(T("select_src"), T("tip"))
            return
        raw = self.kw_var.get().strip()
        if not raw:
            Messagebox.show_warning(T("enter_kw"), T("tip"))
            return
        groups = parse_keywords(raw)
        recursive = self.recursive_var.get()
        self._search_btn.configure(state="disabled")
        self.status_bar.configure(text=T("searching"))
        self.progress.pack(fill=X, pady=(5, 0))
        self.progress.configure(mode="indeterminate")
        self.progress.start(10)
        self._search_thread = SearchThread(src, groups, recursive, self._queue)
        self._search_thread.start()

    def _real_time_filter(self):
        if not self._results_all:
            return
        raw = self.kw_var.get().strip()
        if not raw:
            self._results = list(self._results_all)
        else:
            groups = parse_keywords(raw)
            self._results = [r for r in self._results_all if match_file(r[1], groups)]
        self._populate_tree()
        n = len(self._results)
        self.status_label.configure(text=T("matched").format(n))
        self.status_bar.configure(text=T("filtered").format(n))

    def _populate_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._check_vars = []
        for path, name, size, mtime in self._results:
            var = ttk.BooleanVar(value=True)
            self._check_vars.append(var)
            display = "Y" if var.get() else "N"
            self.tree.insert("", END, values=(display, name, path,
                               format_size(size), format_date(mtime) if mtime else ""))

    def _on_tree_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "cell":
            col = self.tree.identify_column(event.x)
            if col == "#1":
                item = self.tree.identify_row(event.y)
                if item:
                    idx = self.tree.index(item)
                    if idx < len(self._check_vars):
                        cur = self._check_vars[idx].get()
                        self._check_vars[idx].set(not cur)
                        self.tree.set(item, "checked", "N" if cur else "Y")

    def _toggle_all(self, checked):
        for var in self._check_vars:
            var.set(checked)
        for item in self.tree.get_children():
            self.tree.set(item, "checked", "Y" if checked else "N")

    def _start_copy(self):
        selected = []
        for i, var in enumerate(self._check_vars):
            if var.get():
                selected.append(self._results[i][0])
        if not selected:
            Messagebox.show_info(T("no_files"), T("tip"))
            return
        target = self.dst_var.get().strip()
        if not target:
            src = self.src_var.get().strip()
            target = os.path.join(src, "_search_results") if src else ""
        if not target:
            Messagebox.show_warning(T("set_target"), T("tip"))
            return
        ok = Messagebox.okcancel(
            T("confirm_msg").format(len(selected), target), T("confirm")
        )
        if ok != T("yes"):
            return
        self._copy_btn.configure(state="disabled")
        self.progress.pack(fill=X, pady=(5, 0))
        self.progress.configure(mode="determinate", maximum=len(selected), value=0)
        self._copy_thread = CopyThread(selected, target, self._queue)
        self._copy_thread.start()

    def _sort_by(self, col):
        col_map = {"filename": 1, "size": 2, "date": 3}
        idx = col_map.get(col, 1)
        reverse = self._sort_reverse
        self._results.sort(
            key=lambda r: r[idx] if isinstance(r[idx], (int, float)) else str(r[idx]).lower(),
            reverse=reverse,
        )
        self._sort_reverse = not reverse
        self._populate_tree()

    def _tree_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if not item:
            return
        idx = self.tree.index(item)
        if idx >= len(self._results):
            return
        menu = Menu(self, tearoff=0)
        menu.add_command(label=T("open_file"), command=lambda: self._open_file_by_idx(idx))
        menu.add_command(label=T("open_folder"), command=lambda: self._open_folder(idx))
        menu.add_separator()
        menu.add_command(label=T("copy_path"), command=lambda: self._copy_path(idx))
        menu.post(event.x_root, event.y_root)

    def _open_file(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            idx = self.tree.index(item)
            if 0 <= idx < len(self._results):
                self._open_file_by_idx(idx)

    def _open_file_by_idx(self, idx):
        try:
            os.startfile(self._results[idx][0])
        except OSError as e:
            Messagebox.show_warning(T("open_fail").format(e), T("error"))

    def _open_folder(self, idx):
        path = self._results[idx][0]
        folder = os.path.dirname(path)
        try:
            os.startfile(folder)
        except OSError:
            os.system('explorer /select,"' + path + '"')

    def _copy_path(self, idx):
        self.clipboard_clear()
        self.clipboard_append(self._results[idx][0])
        self.status_bar.configure(text=T("path_copied"))

    def destroy(self):
        if self._search_thread:
            self._search_thread.stop()
        if self._copy_thread:
            self._copy_thread.stop()
        super().destroy()

def main():
    App._lang = _detect_lang()
    app = App()
    app.mainloop()

if __name__ == "__main__":
    main()