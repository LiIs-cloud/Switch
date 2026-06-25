from ._base import _PageBase
from ..views import PdfToWordView

class WordPage(_PageBase):
    def __init__(self, master):
        super().__init__(master, "Word 转换", [
            ("PDF 转 Word", PdfToWordView),
        ])
