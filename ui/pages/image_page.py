from ._base import _PageBase
from ..views import ImageToPdfView, PdfToImageView, ImageConvertView, ImageCompressView, ImageRotateView

class ImagePage(_PageBase):
    def __init__(self, master):
        super().__init__(master, "图片转换", [
            ("图片转 PDF", ImageToPdfView),
            ("PDF 转图片", PdfToImageView),
            ("格式转换", ImageConvertView),
            ("压缩", ImageCompressView),
            ("旋转", ImageRotateView),
        ])
