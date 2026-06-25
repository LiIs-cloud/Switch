import customtkinter as ctk
from .views import ViewBase
from .pages.pdf_page import PdfPage
from .pages.word_page import WordPage
from .pages.ppt_page import PptPage
from .pages.image_page import ImagePage
from .pages.audio_page import AudioPage
from .pages.video_page import VideoPage

THEME = {"primary":"#2962FF","primary_hover":"#1E4BD2","bg_sidebar":"#0F172A",
    "bg_sidebar_hover":"#1E293B","bg_content":"#F1F5F9","text_light":"#94A3B8","text_active":"#FFFFFF"}

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Switch")
        self.geometry("1100x700")
        self.minsize(900, 600)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.views = {}
        self.current_view = None
        self.sidebar_buttons = []
        self._create_sidebar()
        self.content_frame = ctk.CTkFrame(self, fg_color=THEME["bg_content"], corner_radius=0)
        self.content_frame.grid(row=0, column=1, sticky="nsew")
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)
        self._register_views()
        self.show_view("pdf")

    def _create_sidebar(self):
        s = ctk.CTkFrame(self, width=200, fg_color=THEME["bg_sidebar"], corner_radius=0)
        s.grid(row=0, column=0, sticky="nsew")
        s.grid_rowconfigure(2, weight=1)
        s.grid_columnconfigure(0, weight=1)

        l = ctk.CTkFrame(s, fg_color="transparent")
        l.grid(row=0, column=0, pady=(24,16), padx=16, sticky="ew")
        ctk.CTkLabel(l, text="Switch", font=ctk.CTkFont(size=20,weight="bold"),
            text_color=THEME["text_active"]).pack(anchor="w")
        ctk.CTkLabel(l, text="格式转换工具", font=ctk.CTkFont(size=11),
            text_color=THEME["text_light"]).pack(anchor="w")

        ctk.CTkFrame(s, height=1, fg_color="#1E293B").grid(row=1, column=0, padx=16, pady=(0,12), sticky="ew")

        bf = ctk.CTkFrame(s, fg_color="transparent")
        bf.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0,8))
        bf.grid_columnconfigure(0, weight=1)

        items = [
            ("U+1F4C4", "PDF 转换", "pdf"),
            ("U+1F4DD", "Word 转换", "word"),
            ("U+1F4CA", "PPT 转换", "ppt"),
            ("U+1F5BC", "图片转换", "image"),
            ("U+1F3B5", "音频转换", "audio"),
            ("U+1F3AC", "视频转换", "video"),
        ]
        for i, (code, label, vid) in enumerate(items):
            icon = chr(int(code.split("+")[1], 16))
            btn = ctk.CTkButton(
                bf, text=f"{icon}  {label}",
                command=lambda t=vid: self.show_view(t),
                fg_color="transparent", text_color="#94A3B8",
                hover_color="#1E293B", anchor="w", height=46,
                corner_radius=8, font=ctk.CTkFont(size=13),
            )
            btn.grid(row=i, column=0, pady=2, sticky="ew")
            self.sidebar_buttons.append(btn)

        ctk.CTkLabel(s, text="所有文件在本地处理", font=ctk.CTkFont(size=10),
            text_color="#475569").grid(row=3, column=0, pady=(0,16), padx=16, sticky="w")

    def _register_views(self):
        self.views = {
            "pdf": PdfPage, "word": WordPage, "ppt": PptPage,
            "image": ImagePage, "audio": AudioPage, "video": VideoPage,
        }

    def show_view(self, view_id):
        if self.current_view:
            self.current_view.destroy()
        for btn in self.sidebar_buttons:
            btn.configure(fg_color="transparent", text_color="#94A3B8")
        ViewBase.app_ref = self
        vc = self.views.get(view_id)
        if vc:
            self.current_view = vc(self.content_frame)
            self.current_view.grid(row=0, column=0, sticky="nsew")

    def run(self):
        self.mainloop()


if __name__ == "__main__":
    App().run()


