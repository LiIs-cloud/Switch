"""Switch 工具视图"""
import os, threading, tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import customtkinter as ctk
from core.pdf_processor import (
    merge_pdfs, split_pdf, compress_pdf, rotate_pages,
    delete_pages, images_to_pdf, pdf_to_images,
    pdf_to_word, add_watermark, WORK_DIR
)

COLOR = {
    "primary": "#2B5EA7", "success": "#22C55E", "danger": "#EF4444",
    "bg_card": "#FFFFFF", "bg_page": "#F0F2F5",
    "text": "#1E2029", "text_muted": "#8B8FA3", "border": "#DEE2E9",
}

def format_size(sz):
    if sz < 1024: return f"{sz} B"
    if sz < 1048576: return f"{sz/1024:.1f} KB"
    return f"{sz/1048576:.1f} MB"

def _top_dialog():
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True)
    return root

def open_file_dialog(title, filetypes):
    root = _top_dialog()
    from tkinter import filedialog
    p = filedialog.askopenfilename(title=title, filetypes=filetypes)
    root.destroy(); return p or None

def open_files_dialog(title, filetypes):
    root = _top_dialog()
    from tkinter import filedialog
    ps = filedialog.askopenfilenames(title=title, filetypes=filetypes)
    root.destroy(); return list(ps) if ps else []

def save_file_dialog(title, ext, filetypes):
    root = _top_dialog()
    from tkinter import filedialog
    p = filedialog.asksaveasfilename(title=title, defaultextension=ext, filetypes=filetypes)
    root.destroy(); return p or None

class ViewBase(ctk.CTkFrame):
    app_ref = None
    def __init__(self, master, title, desc='', **kw):
        super().__init__(master, fg_color=COLOR['bg_page'], **kw)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.selected_files = []
        self.result_path = None

        hdr = ctk.CTkFrame(self, fg_color='transparent')
        hdr.grid(row=0, column=0, pady=(0,8), sticky='ew')
        ctk.CTkLabel(hdr, text=title, font=ctk.CTkFont(size=24, weight='bold'),
            text_color=COLOR['text']).pack(anchor='w')
        if desc:
            ctk.CTkLabel(hdr, text=desc, font=ctk.CTkFont(size=13),
                text_color=COLOR['text_muted']).pack(anchor='w', pady=(2,0))

        self.card = ctk.CTkScrollableFrame(self, fg_color=COLOR['bg_card'],
            corner_radius=12, border_width=1, border_color=COLOR['border'])
        self.card.grid(row=2, column=0, sticky='nsew')
        self.card.grid_columnconfigure(0, weight=1)

        self.file_section = ctk.CTkFrame(self.card, fg_color='transparent')
        self.file_section.grid(row=0, column=0, pady=(20,8), padx=24, sticky='ew')
        self.file_section.grid_columnconfigure(0, weight=1)

        self.drop_frame = ctk.CTkFrame(self.file_section, fg_color='#F8F9FC',
            corner_radius=10, border_width=2, border_color=COLOR['border'], height=140)
        self.drop_frame.grid(row=0, column=0, sticky='ew')
        self.drop_frame.grid_propagate(False)
        self._create_drop_content()

        self.file_list_frame = ctk.CTkFrame(self.card, fg_color='transparent')
        self.file_list_frame.grid(row=1, column=0, padx=24, sticky='ew')
        self.file_list_frame.grid_columnconfigure(0, weight=1)

        self.options_frame = ctk.CTkFrame(self.card, fg_color='transparent')
        self.options_frame.grid(row=2, column=0, padx=24, pady=(12,0), sticky='ew')
        self.options_frame.grid_columnconfigure(0, weight=1)

        self.action_btn = ctk.CTkButton(self.card, text=self._action_text(),
            command=self._on_action, font=ctk.CTkFont(size=14, weight='bold'),
            fg_color=COLOR['primary'], hover_color='#1D4B8F',
            height=44, corner_radius=10, state='disabled')
        self.action_btn.grid(row=3, column=0, padx=24, pady=(16,4), sticky='ew')

        self.progress_frame = ctk.CTkFrame(self.card, fg_color='transparent')
        self.progress_frame.grid(row=4, column=0, padx=24, pady=(4,0), sticky='ew')
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, mode='indeterminate',
            fg_color='#E8ECF5', progress_color=COLOR['primary'], height=4)

        self.result_frame = ctk.CTkFrame(self.card, fg_color='transparent')
        self.result_frame.grid(row=5, column=0, padx=24, pady=(8,20), sticky='ew')

    def _create_drop_content(self):
        icon = self._drop_icon()
        fg = self.drop_frame
        ctk.CTkLabel(fg, text=icon, font=ctk.CTkFont(size=40),
            text_color=COLOR['text_muted']).pack(pady=(24,4))
        ctk.CTkLabel(fg, text=self._drop_text(),
            font=ctk.CTkFont(size=13), text_color=COLOR['text_muted']).pack()
        ctk.CTkButton(fg, text='选择文件', command=self._select_files,
            fg_color=COLOR['primary'], hover_color='#1D4B8F',
            height=32, font=ctk.CTkFont(size=12), corner_radius=8).pack(pady=(8,0))

    def _drop_icon(self): return '\U0001f4c4'
    def _drop_text(self): return '点击上方按钮选择文件'
    def _action_text(self): return '开始处理'
    def _file_types(self): return [('PDF files', '*.pdf')]
    def _select_files(self): pass
    def _on_action(self): pass
    def _check_ready(self):
        self.action_btn.configure(state='normal' if self.selected_files else 'disabled')

    def _update_file_list(self):
        for w in self.file_list_frame.winfo_children(): w.destroy()
        for fpath in self.selected_files:
            name = Path(fpath).name
            try: sz = format_size(os.path.getsize(fpath))
            except: sz = ''
            row = ctk.CTkFrame(self.file_list_frame, fg_color='#F8F9FC', corner_radius=8, height=36)
            row.pack(fill='x', pady=2); row.pack_propagate(False)
            ico = '\U0001f5d1' if fpath.lower().endswith('.pdf') else '\U0001f5bc'
            ctk.CTkLabel(row, text=f'{ico} {name}', font=ctk.CTkFont(size=12)
                ).pack(side='left', padx=(12,8))
            ctk.CTkLabel(row, text=sz, font=ctk.CTkFont(size=11),
                text_color=COLOR['text_muted']).pack(side='right', padx=12)

    def _show_processing(self, show=True):
        if show:
            self.progress_bar.pack(fill='x', pady=(8,4))
            self.progress_bar.start()
        else:
            self.progress_bar.stop()
            self.progress_bar.pack_forget()

    def _show_result(self, filepath, success=True):
        for w in self.result_frame.winfo_children(): w.destroy()
        if not success:
            ctk.CTkLabel(self.result_frame,
                text='\u274c 处理失败：文件可能已损坏或格式不支持',
                font=ctk.CTkFont(size=13), text_color=COLOR['danger']
            ).pack(anchor='w', pady=(8,0))
            return
        self.result_path = filepath
        name = Path(filepath).name
        card = ctk.CTkFrame(self.result_frame, fg_color='#F0FDF4',
            corner_radius=10, border_width=1, border_color='#BBF7D0')
        card.pack(fill='x', pady=(12,0))
        ctk.CTkLabel(card, text='\u2705 处理完成！',
            font=ctk.CTkFont(size=14, weight='bold'), text_color='#16A34A'
        ).pack(anchor='w', padx=16, pady=(12,4))
        ctk.CTkLabel(card, text=f'文件名: {name}',
            font=ctk.CTkFont(size=12)).pack(anchor='w', padx=16)
        try:
            ctk.CTkLabel(card, text=f'大小: {format_size(os.path.getsize(filepath))}',
                font=ctk.CTkFont(size=12), text_color=COLOR['text_muted']
            ).pack(anchor='w', padx=16, pady=(0,12))
        except: pass
        bf = ctk.CTkFrame(card, fg_color='transparent')
        bf.pack(fill='x', padx=16, pady=(0,12))
        ctk.CTkButton(bf, text='\U0001f4c2 打开文件夹',
            command=lambda: os.startfile(str(Path(filepath).parent)),
            fg_color='#E8ECF5', text_color=COLOR['text'],
            hover_color='#DDE2EC', height=32, font=ctk.CTkFont(size=12), corner_radius=8
        ).pack(side='left', padx=(0,8))
        ctk.CTkButton(bf, text='\U0001f4be 另存为...',
            command=lambda: self._save_as(filepath),
            fg_color=COLOR['primary'], hover_color='#1D4B8F',
            height=32, font=ctk.CTkFont(size=12), corner_radius=8
        ).pack(side='left')

    def _save_as(self, filepath):
        ext = Path(filepath).suffix
        sp = save_file_dialog('保存文件', ext, [(f'*{ext.upper()}', f'*{ext}')])
        if sp:
            import shutil; shutil.copy2(filepath, sp)
            messagebox.showinfo('保存成功', f'文件已保存到:\n{sp}')

    def _run_async(self, target, args=()):
        self._show_processing(True)
        self.action_btn.configure(state='disabled')
        def _run():
            try:
                result = target(*args)
                self.after(0, lambda: self._on_async_done(result))
            except Exception as e:
                self.after(0, lambda: self._on_async_error(str(e)))
        threading.Thread(target=_run, daemon=True).start()

    def _on_async_done(self, result):
        self._show_processing(False)
        self.action_btn.configure(state='normal')
        if result and os.path.exists(result):
            self._show_result(result)
        else:
            self._show_result('', False)

    def _on_async_error(self, msg):
        self._show_processing(False)
        self.action_btn.configure(state='normal')
        self._show_result('', False)
        messagebox.showerror('处理出错', f'处理文件时出错:\n{msg}')


class HomeView(ViewBase):
    def __init__(self, master):
        super().__init__(master, 'Switch', '所有文件在本地处理，安全无上传。选择一个工具开始。')
        for w in self.drop_frame.winfo_children(): w.destroy()
        self.drop_frame.pack_forget()
        tools = [
            ('\U0001f4c4','合并PDF','merge'),('\u2702\ufe0f','拆分PDF','split'),
            ('\U0001f4e6','压缩PDF','compress'),('\U0001f504','旋转PDF','rotate'),
            ('\U0001f5d1\ufe0f','删除页面','delete'),('\U0001f5bc\ufe0f','图片转PDF','image-to-pdf'),
            ('\U0001f4f8','PDF转图片','pdf-to-image'),('\U0001f4dd','PDF转Word','pdf-to-word'),
            ('\U0001f4a7','添加水印','watermark'),
        ]
        grid = ctk.CTkFrame(self.card, fg_color='transparent')
        grid.grid(row=0, column=0, pady=8, padx=8, sticky='nsew')
        for i,(ico,name,tid) in enumerate(tools):
            col,ri = i%3, i//3
            cd = ctk.CTkFrame(grid, fg_color='#F8F9FC', corner_radius=12,
                border_width=1, border_color=COLOR['border'], height=100)
            cd.grid(row=ri, column=col, padx=6, pady=6, sticky='nsew')
            grid.grid_columnconfigure(col, weight=1)
            grid.grid_rowconfigure(ri, weight=1)
            cd.grid_propagate(False)
            cd.configure(cursor='hand2')
            cd.bind('<Button-1>', lambda e,t=tid: self.__class__.app_ref and self.__class__.app_ref.show_view(t))
            ctk.CTkLabel(cd, text=ico, font=ctk.CTkFont(size=32)).pack(pady=(14,2))
            ctk.CTkLabel(cd, text=name, font=ctk.CTkFont(size=13, weight='bold'),
                text_color=COLOR['text']).pack()
            def hover_on(e,f=cd): f.configure(fg_color='#E8ECF5')
            def hover_off(e,f=cd): f.configure(fg_color='#F8F9FC')
            cd.bind('<Enter>', hover_on)
            cd.bind('<Leave>', hover_off)
        self.action_btn.grid_forget()
        self.progress_frame.grid_forget()
        self.result_frame.grid_forget()


class MergeView(ViewBase):
    def __init__(self, master):
        super().__init__(master, '合并 PDF', '将多个 PDF 文件合并为一个文件')
        self.action_btn.configure(text='\U0001f4c4 合并 PDF')
    def _drop_icon(self): return '\U0001f4c4\u2795\U0001f4c4'
    def _drop_text(self): return '选择多个 PDF 文件（支持多选）'
    def _select_files(self):
        ps = open_files_dialog('选择 PDF 文件', [('PDF files', '*.pdf')])
        if ps: self.selected_files = list(ps); self._update_file_list(); self._check_ready()
    def _on_action(self):
        if len(self.selected_files) < 2: messagebox.showwarning('提示', '请至少选择 2 个 PDF 文件'); return
        self._run_async(merge_pdfs, (self.selected_files,))
        self.action_btn.configure(state='disabled', text='\u23f3 合并中...', fg_color='#94A3B8')
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text='\U0001f4c4 合并 PDF', fg_color=COLOR['primary'])


class SplitView(ViewBase):
    def __init__(self, master):
        super().__init__(master, '拆分 PDF', '按页码范围或每 N 页拆分 PDF 文件')
        self.action_btn.configure(text='\u2702\ufe0f 拆分 PDF')
        oc = ctk.CTkFrame(self.options_frame, fg_color='transparent')
        oc.grid(sticky='ew'); oc.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(oc, text='拆分方式:', font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky='w', padx=(0,12))
        self.split_mode = ctk.StringVar(value='range')
        ctk.CTkRadioButton(oc, text='按页码范围', variable=self.split_mode, value='range',
            font=ctk.CTkFont(size=12)).grid(row=0, column=1, sticky='w')
        ctk.CTkRadioButton(oc, text='按每 N 页', variable=self.split_mode, value='every',
            font=ctk.CTkFont(size=12)).grid(row=0, column=2, sticky='w', padx=(16,0))
        ctk.CTkLabel(oc, text='页码范围:', font=ctk.CTkFont(size=13)).grid(row=1, column=0, pady=(12,0), sticky='w', padx=(0,12))
        self.range_entry = ctk.CTkEntry(oc, placeholder_text='1-3, 5, 8-10', height=36, corner_radius=8)
        self.range_entry.grid(row=1, column=1, columnspan=2, sticky='ew', pady=(12,0))
        ctk.CTkLabel(oc, text='例如: 1-3,5,8-10', font=ctk.CTkFont(size=11), text_color=COLOR['text_muted']
            ).grid(row=2, column=1, columnspan=2, sticky='w')
        ctk.CTkLabel(oc, text='每 N 页:', font=ctk.CTkFont(size=13)).grid(row=3, column=0, pady=(12,0), sticky='w', padx=(0,12))
        self.every_entry = ctk.CTkEntry(oc, height=36, corner_radius=8, width=100)
        self.every_entry.grid(row=3, column=1, sticky='w', pady=(12,0)); self.every_entry.insert(0, '2')
    def _select_files(self):
        p = open_file_dialog('选择 PDF 文件', [('PDF files', '*.pdf')])
        if p: self.selected_files = [p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        v = self.range_entry.get() if self.split_mode.get()=='range' else self.every_entry.get()
        self._run_async(split_pdf, (self.selected_files[0], self.split_mode.get(), v))
        self.action_btn.configure(state='disabled', text='\u23f3 拆分中...', fg_color='#94A3B8')
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text='\u2702\ufe0f 拆分 PDF', fg_color=COLOR['primary'])


class CompressView(ViewBase):
    def __init__(self, master):
        super().__init__(master, '压缩 PDF', '减小 PDF 文件大小，保留良好质量')
        self.action_btn.configure(text='\U0001f4e6 压缩 PDF')
        self.compress_level = ctk.StringVar(value='recommended')
        bf = ctk.CTkFrame(self.options_frame, fg_color='transparent')
        bf.grid(row=1, column=0, pady=(6,0), sticky='ew')
        for val,lbl,desc in [('light','轻度压缩','清理冗余对象'),('recommended','推荐压缩','图片降采样至150dpi'),('extreme','极限压缩','图片降至72dpi')]:
            cd = ctk.CTkFrame(bf, fg_color='#F8F9FC', corner_radius=8, border_width=2,
                border_color=COLOR['primary'] if val=='recommended' else COLOR['border'])
            cd.pack(side='left', padx=(0,10), fill='x', expand=True)
            ctk.CTkRadioButton(cd, text=lbl, variable=self.compress_level, value=val,
                font=ctk.CTkFont(size=13, weight='bold')).pack(padx=12, pady=(10,2), anchor='w')
            ctk.CTkLabel(cd, text=desc, font=ctk.CTkFont(size=11),
                text_color=COLOR['text_muted']).pack(padx=12, pady=(0,10), anchor='w')
    def _select_files(self):
        p = open_file_dialog('选择 PDF 文件', [('PDF files', '*.pdf')])
        if p: self.selected_files = [p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(compress_pdf, (self.selected_files[0], self.compress_level.get()))
        self.action_btn.configure(state='disabled', text='\u23f3 压缩中...', fg_color='#94A3B8')
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text='\U0001f4e6 压缩 PDF', fg_color=COLOR['primary'])


class RotateView(ViewBase):
    def __init__(self, master):
        super().__init__(master, '旋转 PDF', '旋转 PDF 页面方向')
        self.action_btn.configure(text='\U0001f504 旋转 PDF')
        oc = ctk.CTkFrame(self.options_frame, fg_color='transparent')
        oc.grid(sticky='ew'); oc.grid_columnconfigure(1, weight=1)
        self.rotate_angle = ctk.IntVar(value=90)
        ctk.CTkLabel(oc, text='旋转角度:', font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky='w', padx=(0,12))
        bf = ctk.CTkFrame(oc, fg_color='transparent')
        bf.grid(row=0, column=1, sticky='w')
        for a,l in [(90,'顺时针 90\u00b0'),(180,'旋转 180\u00b0'),(270,'逆时针 90\u00b0')]:
            ctk.CTkRadioButton(bf, text=l, variable=self.rotate_angle, value=a,
                font=ctk.CTkFont(size=12)).pack(side='left', padx=(0,16))
        ctk.CTkLabel(oc, text='应用页面:', font=ctk.CTkFont(size=13)).grid(row=1, column=0, pady=(12,0), sticky='w', padx=(0,12))
        self.page_entry = ctk.CTkEntry(oc, placeholder_text='all 或 1,3,5-7', height=36, corner_radius=8)
        self.page_entry.grid(row=1, column=1, sticky='ew', pady=(12,0)); self.page_entry.insert(0, 'all')
    def _select_files(self):
        p = open_file_dialog('选择 PDF 文件', [('PDF files', '*.pdf')])
        if p: self.selected_files = [p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(rotate_pages, (self.selected_files[0], self.rotate_angle.get(), self.page_entry.get()))
        self.action_btn.configure(state='disabled', text='\u23f3 旋转中...', fg_color='#94A3B8')
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text='\U0001f504 旋转 PDF', fg_color=COLOR['primary'])


class DeleteView(ViewBase):
    def __init__(self, master):
        super().__init__(master, '删除页面', '从 PDF 文件中删除指定页面')
        self.action_btn.configure(text='\U0001f5d1\ufe0f 删除页面')
        ctk.CTkLabel(self.options_frame, text='要删除的页面:', font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky='w')
        self.page_entry = ctk.CTkEntry(self.options_frame, placeholder_text='例如: 1,3,5-7', height=36, corner_radius=8)
        self.page_entry.grid(row=1, column=0, pady=(6,0), sticky='ew'); self.page_entry.insert(0, '1')
    def _select_files(self):
        p = open_file_dialog('选择 PDF 文件', [('PDF files', '*.pdf')])
        if p: self.selected_files = [p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(delete_pages, (self.selected_files[0], self.page_entry.get()))
        self.action_btn.configure(state='disabled', text='\u23f3 处理中...', fg_color='#94A3B8')
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text='\U0001f5d1\ufe0f 删除页面', fg_color=COLOR['primary'])


class ImageToPdfView(ViewBase):
    def __init__(self, master):
        super().__init__(master, '图片转 PDF', '将 JPG、PNG 等图片转换为 PDF 文件')
        self.action_btn.configure(text='\U0001f5bc\ufe0f 转换为 PDF')
    def _drop_icon(self): return '\U0001f5bc\ufe0f\u27a1\ufe0f\U0001f4c4'
    def _drop_text(self): return '选择多张图片（JPG, PNG, WebP, BMP）'
    def _file_types(self): return [('Image files', '*.jpg *.jpeg *.png *.webp *.bmp'),('All files','*.*')]
    def _select_files(self):
        ps = open_files_dialog('选择图片', [('Image files','*.jpg *.jpeg *.png *.webp *.bmp *.tiff *.tif'),('All files','*.*')])
        if ps: self.selected_files = list(ps); self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(images_to_pdf, (self.selected_files,))
        self.action_btn.configure(state='disabled', text='\u23f3 生成中...', fg_color='#94A3B8')
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text='\U0001f5bc\ufe0f 转换为 PDF', fg_color=COLOR['primary'])


class PdfToImageView(ViewBase):
    def __init__(self, master):
        super().__init__(master, 'PDF 转图片', '将 PDF 每一页导出为 PNG 图片')
        self.action_btn.configure(text='\U0001f4f8 转换为图片')
        oc = ctk.CTkFrame(self.options_frame, fg_color='transparent')
        oc.grid(sticky='ew'); oc.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(oc, text='输出分辨率:', font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky='w', padx=(0,12))
        self.dpi_var = ctk.StringVar(value='200')
        dm = ctk.CTkOptionMenu(oc, values=['72 DPI','150 DPI','200 DPI','300 DPI'],
            command=lambda v: self.dpi_var.set(v.split()[0]), height=34, corner_radius=8,
            fg_color='#F8F9FC', button_color=COLOR['primary'])
        dm.grid(row=0, column=1, sticky='w'); dm.set('200 DPI')
    def _select_files(self):
        p = open_file_dialog('选择 PDF 文件', [('PDF files', '*.pdf')])
        if p: self.selected_files = [p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(pdf_to_images, (self.selected_files[0], 'page', int(self.dpi_var.get())))
        self.action_btn.configure(state='disabled', text='\u23f3 转换中...', fg_color='#94A3B8')
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text='\U0001f4f8 转换为图片', fg_color=COLOR['primary'])


class PdfToWordView(ViewBase):
    def __init__(self, master):
        super().__init__(master, 'PDF 转 Word', '提取 PDF 中的文本并生成可编辑的 Word 文档')
        self.action_btn.configure(text='\U0001f4dd 转换为 Word')
    def _drop_icon(self): return '\U0001f4c4\u27a1\ufe0f\U0001f4dd'
    def _select_files(self):
        p = open_file_dialog('选择 PDF 文件', [('PDF files', '*.pdf')])
        if p: self.selected_files = [p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(pdf_to_word, (self.selected_files[0],))
        self.action_btn.configure(state='disabled', text='\u23f3 转换中...', fg_color='#94A3B8')
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text='\U0001f4dd 转换为 Word', fg_color=COLOR['primary'])


class WatermarkView(ViewBase):
    def __init__(self, master):
        super().__init__(master, '添加水印', '为 PDF 每一页添加文字水印')
        self.action_btn.configure(text='\U0001f4a7 添加水印')
        oc = ctk.CTkFrame(self.options_frame, fg_color='transparent')
        oc.grid(sticky='ew'); oc.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(oc, text='水印文字:', font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky='w', padx=(0,12))
        self.text_entry = ctk.CTkEntry(oc, placeholder_text='输入水印文字', height=36, corner_radius=8)
        self.text_entry.grid(row=0, column=1, sticky='ew'); self.text_entry.insert(0, 'DRAFT')
        ctk.CTkLabel(oc, text='透明度:', font=ctk.CTkFont(size=13)).grid(row=1, column=0, sticky='w', pady=(12,0), padx=(0,12))
        sf = ctk.CTkFrame(oc, fg_color='transparent')
        sf.grid(row=1, column=1, pady=(12,0), sticky='ew')
        self.opacity_slider = ctk.CTkSlider(sf, from_=0.1, to=1.0, number_of_steps=9,
            command=lambda v: self.ol.configure(text=f'{v:.1f}'),
            fg_color='#DDE2EC', progress_color=COLOR['primary'])
        self.opacity_slider.set(0.3); self.opacity_slider.pack(side='left', fill='x', expand=True, padx=(0,8))
        self.ol = ctk.CTkLabel(sf, text='0.3', font=ctk.CTkFont(size=12), width=36)
        self.ol.pack(side='right')
        ctk.CTkLabel(oc, text='角度:', font=ctk.CTkFont(size=13)).grid(row=2, column=0, sticky='w', pady=(12,0), padx=(0,12))
        self.angle_var = ctk.StringVar(value='-45')
        am = ctk.CTkOptionMenu(oc, values=['-45\u00b0','0\u00b0','-90\u00b0'],
            command=lambda v: self.angle_var.set(v.split('\u00b0')[0]),
            height=34, corner_radius=8, fg_color='#F8F9FC', button_color=COLOR['primary'])
        am.grid(row=2, column=1, sticky='w', pady=(12,0)); am.set('-45\u00b0')
    def _select_files(self):
        p = open_file_dialog('选择 PDF 文件', [('PDF files', '*.pdf')])
        if p: self.selected_files = [p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(add_watermark, (self.selected_files[0], self.text_entry.get() or 'DRAFT',
            'watermarked.pdf', float(f'{self.opacity_slider.get():.1f}'), int(self.angle_var.get())))
        self.action_btn.configure(state='disabled', text='\u23f3 添加中...', fg_color='#94A3B8')
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text='\U0001f4a7 添加水印', fg_color=COLOR['primary'])

from core.pdf_processor import encrypt_pdf, decrypt_pdf, add_page_numbers, extract_text
from core.pdf_processor import convert_image, compress_image
import customtkinter as ctk
import os, threading
from pathlib import Path
from tkinter import messagebox


class EncryptView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "加密PDF", "为PDF文件添加密码保护")
        self.action_btn.configure(text="加密PDF")
        import customtkinter as ctk
        lbl = ctk.CTkLabel(self.options_frame, text="密码：", font=ctk.CTkFont(size=13))
        lbl.grid(row=0, column=0, sticky="w")
        self.pw_entry = ctk.CTkEntry(self.options_frame, placeholder_text="输入密码", height=36, corner_radius=8, show="*")
        self.pw_entry.grid(row=0, column=1, pady=(6,0), sticky="ew", padx=(0,100))
        lbl2 = ctk.CTkLabel(self.options_frame, text="确认密码：", font=ctk.CTkFont(size=13))
        lbl2.grid(row=1, column=0, pady=(8,0), sticky="w")
        self.pw2_entry = ctk.CTkEntry(self.options_frame, placeholder_text="确认密码", height=36, corner_radius=8, show="*")
        self.pw2_entry.grid(row=1, column=1, pady=(8,0), sticky="ew", padx=(0,100))

    def _select_files(self):
        p = open_file_dialog("选择PDF", [("PDF","*.pdf")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()

    def _on_action(self):
        if not self.selected_files: return
        pw = self.pw_entry.get()
        if not pw or pw != self.pw2_entry.get():
            messagebox.showerror("错误", "密码不匹配或为空"); return
        self._run_async(encrypt_pdf, (self.selected_files[0], pw))
        self.action_btn.configure(state="disabled", text="加密中...", fg_color="#94A3B8")

    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="加密PDF", fg_color=COLOR["primary"])


class DecryptView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "解密PDF", "移除PDF密码保护")
        self.action_btn.configure(text="解密PDF")
        import customtkinter as ctk
        lbl = ctk.CTkLabel(self.options_frame, text="密码：", font=ctk.CTkFont(size=13))
        lbl.grid(row=0, column=0, sticky="w")
        self.pw_entry = ctk.CTkEntry(self.options_frame, placeholder_text="输入密码", height=36, corner_radius=8, show="*")
        self.pw_entry.grid(row=0, column=1, pady=(6,0), sticky="ew", padx=(0,100))

    def _select_files(self):
        p = open_file_dialog("选择PDF", [("PDF","*.pdf")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()

    def _on_action(self):
        if not self.selected_files: return
        pw = self.pw_entry.get()
        if not pw: messagebox.showerror("错误", "请输入密码"); return
        self._run_async(decrypt_pdf, (self.selected_files[0], pw))
        self.action_btn.configure(state="disabled", text="解密中...", fg_color="#94A3B8")

    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="解密PDF", fg_color=COLOR["primary"])


class PageNumbersView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "添加页码", "Add page numbers to every page")
        self.action_btn.configure(text="添加页码")

    def _select_files(self):
        p = open_file_dialog("选择PDF", [("PDF","*.pdf")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()

    def _on_action(self):
        if not self.selected_files: return
        self._run_async(add_page_numbers, (self.selected_files[0],))
        self.action_btn.configure(state="disabled", text="处理中...", fg_color="#94A3B8")

    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="添加页码", fg_color=COLOR["primary"])


class ExtractTextView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "提取文本", "Extract all text from PDF to a .txt file")
        self.action_btn.configure(text="提取文本")

    def _select_files(self):
        p = open_file_dialog("选择PDF", [("PDF","*.pdf")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()

    def _on_action(self):
        if not self.selected_files: return
        self._run_async(extract_text, (self.selected_files[0],))
        self.action_btn.configure(state="disabled", text="提取中...", fg_color="#94A3B8")

    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="提取文本", fg_color=COLOR["primary"])


class ImageConvertView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "图片格式转换", "JPG/PNG/WebP/BMP/GIF格式互转")
        self.action_btn.configure(text="转换")
        import customtkinter as ctk
        oc = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        oc.grid(sticky="ew"); oc.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(oc, text="输出格式：", font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky="w", padx=(0,12))
        self.fmt_var = ctk.StringVar(value="PNG")
        dm = ctk.CTkOptionMenu(oc, values=["PNG","JPG","WebP","BMP","GIF"],
            command=lambda v: self.fmt_var.set(v), height=34, corner_radius=8,
            fg_color="#F8F9FC", button_color="#2563EB")
        dm.grid(row=0, column=1, sticky="w"); dm.set("PNG")
    def _file_types(self): return [("Images","*.jpg *.jpeg *.png *.webp *.bmp *.gif"),("All","*.*")]
    def _select_files(self):
        p = open_file_dialog("选择图片", [("Images","*.jpg *.jpeg *.png *.webp *.bmp *.gif"),("All","*.*")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(convert_image, (self.selected_files[0], self.fmt_var.get()))
        self.action_btn.configure(state="disabled", text="转换中...", fg_color="#94A3B8")
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="转换", fg_color=COLOR["primary"])


class ImageCompressView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "压缩图片", "减小图片文件体积")
        self.action_btn.configure(text="压缩")
        import customtkinter as ctk
        ctk.CTkLabel(self.options_frame, text="Quality: 0-100", font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky="w")
        self.quality_slider = ctk.CTkSlider(self.options_frame, from_=10, to=100, number_of_steps=9,
            command=lambda v: self.ql.configure(text=f"{int(v)}"),
            fg_color="#DDE2EC", progress_color="#2563EB")
        self.quality_slider.set(80); self.quality_slider.grid(row=0, column=1, pady=(6,0), sticky="ew")
        self.ql = ctk.CTkLabel(self.options_frame, text="80", font=ctk.CTkFont(size=12))
        self.ql.grid(row=0, column=2, padx=(8,0))
    def _file_types(self): return [("Images","*.jpg *.jpeg *.png *.webp *.bmp"),("All","*.*")]
    def _select_files(self):
        p = open_file_dialog("选择图片", [("Images","*.jpg *.jpeg *.png *.webp *.bmp"),("All","*.*")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(compress_image, (self.selected_files[0], int(self.quality_slider.get())))
        self.action_btn.configure(state="disabled", text="压缩中...", fg_color="#94A3B8")
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="压缩", fg_color=COLOR["primary"])


class ImageRotateView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "旋转图片", "Rotate image clockwise")
        self.action_btn.configure(text="Rotate")
        import customtkinter as ctk
        ctk.CTkLabel(self.options_frame, text="角度：", font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky="w", padx=(0,12))
        self.angle_var = ctk.IntVar(value=90)
        bf = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        bf.grid(row=0, column=1, sticky="w")
        for a,l in [(90,"90 deg"),(180,"180 deg"),(270,"270 deg")]:
            ctk.CTkRadioButton(bf, text=l, variable=self.angle_var, value=a,
                font=ctk.CTkFont(size=12)).pack(side="left", padx=(0,16))
        self.image_path = None
    def _file_types(self): return [("Images","*.jpg *.jpeg *.png *.webp *.bmp"),("All","*.*")]
    def _select_files(self):
        import PIL.Image
        p = open_file_dialog("选择图片", [("Images","*.jpg *.jpeg *.png *.webp *.bmp"),("All","*.*")])
        if p:
            self.selected_files=[p]
            self.image_path = p
            self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        import PIL.Image
        img = PIL.Image.open(self.selected_files[0])
        rotated = img.rotate(-self.angle_var.get(), expand=True, fillcolor=(255,255,255))
        out = Path(self.selected_files[0])
        output_path = out.parent / f"{out.stem}_rotated{out.suffix}"
        rotated.save(str(output_path), quality=95)
        self._on_async_done(str(output_path))
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="Rotate", fg_color=COLOR["primary"])


from core.pdf_processor import convert_audio, convert_video, video_to_gif, extract_audio, images_to_pptx, pptx_to_images
import customtkinter as ctk, os, threading
from pathlib import Path
from tkinter import messagebox


class AudioConvertView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "音频转换", "MP3/WAV/OGG/FLAC格式互转")
        self.action_btn.configure(text="音频转换")
        self._audio_file = None
        oc = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        oc.grid(sticky="ew")
        ctk.CTkLabel(oc, text="输出格式：", font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky="w", padx=(0,12))
        self.fmt_var = ctk.StringVar(value="mp3")
        dm = ctk.CTkOptionMenu(oc, values=["mp3","wav","ogg","flac","aac","m4a"],
            command=lambda v: self.fmt_var.set(v), height=34, corner_radius=8,
            fg_color="#F8F9FC", button_color="#2563EB")
        dm.grid(row=0, column=1, sticky="w"); dm.set("mp3")
    def _file_types(self): return [("Audio","*.mp3 *.wav *.ogg *.flac *.aac *.m4a *.wma"),("All","*.*")]
    def _select_files(self):
        p = open_file_dialog("选择音频", [("Audio","*.mp3 *.wav *.ogg *.flac *.aac *.m4a"),("All","*.*")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(convert_audio, (self.selected_files[0], self.fmt_var.get()))
        self.action_btn.configure(state="disabled", text="转换中...", fg_color="#94A3B8")
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="音频转换", fg_color=COLOR["primary"])


class AudioExtractView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "提取视频音频", "从视频中提取音频轨道")
        self.action_btn.configure(text="Extract Audio")
        oc = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        oc.grid(sticky="ew")
        ctk.CTkLabel(oc, text="输出格式：", font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky="w", padx=(0,12))
        self.fmt_var = ctk.StringVar(value="mp3")
        dm = ctk.CTkOptionMenu(oc, values=["mp3","wav","aac","ogg"],
            command=lambda v: self.fmt_var.set(v), height=34, corner_radius=8,
            fg_color="#F8F9FC", button_color="#2563EB")
        dm.grid(row=0, column=1, sticky="w"); dm.set("mp3")
    def _file_types(self): return [("Video","*.mp4 *.avi *.mkv *.mov *.webm *.flv"),("All","*.*")]
    def _select_files(self):
        p = open_file_dialog("选择视频", [("Video","*.mp4 *.avi *.mkv *.mov *.webm"),("All","*.*")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(extract_audio, (self.selected_files[0], self.fmt_var.get()))
        self.action_btn.configure(state="disabled", text="提取中...", fg_color="#94A3B8")
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="Extract Audio", fg_color=COLOR["primary"])


class VideoConvertView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "视频转换", "MP4/AVI/MKV/MOV/WebM格式互转")
        self.action_btn.configure(text="视频转换")
        oc = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        oc.grid(sticky="ew")
        ctk.CTkLabel(oc, text="输出格式：", font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky="w", padx=(0,12))
        self.fmt_var = ctk.StringVar(value="mp4")
        dm = ctk.CTkOptionMenu(oc, values=["mp4","avi","mkv","mov","webm"],
            command=lambda v: self.fmt_var.set(v), height=34, corner_radius=8,
            fg_color="#F8F9FC", button_color="#2563EB")
        dm.grid(row=0, column=1, sticky="w"); dm.set("mp4")
    def _file_types(self): return [("Video","*.mp4 *.avi *.mkv *.mov *.webm *.flv"),("All","*.*")]
    def _select_files(self):
        p = open_file_dialog("选择视频", [("Video","*.mp4 *.avi *.mkv *.mov *.webm"),("All","*.*")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(convert_video, (self.selected_files[0], self.fmt_var.get()))
        self.action_btn.configure(state="disabled", text="转换中...", fg_color="#94A3B8")
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="视频转换", fg_color=COLOR["primary"])


class VideoToGifView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "视频转GIF", "将视频片段转为动图GIF")
        self.action_btn.configure(text="Convert to GIF")
        oc = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        oc.grid(sticky="ew")
        ctk.CTkLabel(oc, text="帧率：", font=ctk.CTkFont(size=13)).grid(row=0, column=0, sticky="w", padx=(0,12))
        self.fps_var = ctk.StringVar(value="10")
        fps_m = ctk.CTkOptionMenu(oc, values=["5","10","15","20","30"],
            command=lambda v: self.fps_var.set(v), height=34, corner_radius=8,
            fg_color="#F8F9FC", button_color="#2563EB")
        fps_m.grid(row=0, column=1, sticky="w"); fps_m.set("10")
    def _file_types(self): return [("Video","*.mp4 *.avi *.mkv *.mov *.webm"),("All","*.*")]
    def _select_files(self):
        p = open_file_dialog("选择视频", [("Video","*.mp4 *.avi *.mkv *.mov *.webm"),("All","*.*")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(video_to_gif, (self.selected_files[0], int(self.fps_var.get())))
        self.action_btn.configure(state="disabled", text="转换中...", fg_color="#94A3B8")
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="Convert to GIF", fg_color=COLOR["primary"])


class ImagesToPptView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "图片转PPT", "用图片创建PPT，每张图一页")
        self.action_btn.configure(text="Create PPT")
    def _drop_icon(self): return "U+1F5BC U+2795 U+1F4CA"
    def _drop_text(self): return "Select multiple images for slides"
    def _file_types(self): return [("Images","*.jpg *.jpeg *.png *.webp *.bmp"),("All","*.*")]
    def _select_files(self):
        ps = open_files_dialog("选择图片", [("Images","*.jpg *.jpeg *.png *.webp *.bmp"),("All","*.*")])
        if ps: self.selected_files=list(ps); self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(images_to_pptx, (self.selected_files,))
        self.action_btn.configure(state="disabled", text="创建中...", fg_color="#94A3B8")
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="Create PPT", fg_color=COLOR["primary"])


class PptToImagesView(ViewBase):
    def __init__(self, master):
        super().__init__(master, "PPT转图片", "提取PPT幻灯片为PNG图片")
        self.action_btn.configure(text="Extract Images")
    def _select_files(self):
        p = open_file_dialog("选择PPTX", [("PPTX","*.pptx"),("All","*.*")])
        if p: self.selected_files=[p]; self._update_file_list(); self._check_ready()
    def _on_action(self):
        if not self.selected_files: return
        self._run_async(pptx_to_images, (self.selected_files[0],))
        self.action_btn.configure(state="disabled", text="提取中...", fg_color="#94A3B8")
    def _on_async_done(self, r):
        super()._on_async_done(r)
        self.action_btn.configure(text="Extract Images", fg_color=COLOR["primary"])


