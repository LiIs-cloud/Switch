from ._base import _PageBase
from ..views import ImagesToPptView, PptToImagesView

class PptPage(_PageBase):
    def __init__(self, master):
        super().__init__(master, "PPT 转换", [
            ("图片转 PPT", ImagesToPptView),
            ("PPT 转图片", PptToImagesView),
        ])
