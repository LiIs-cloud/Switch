from ._base import _PageBase
from ..views import MergeView, SplitView, CompressView, RotateView, DeleteView, WatermarkView
from ..views import EncryptView, DecryptView, PageNumbersView, ExtractTextView

class PdfPage(_PageBase):
    def __init__(self, master):
        super().__init__(master, "PDF 转换", [
            ("合并", MergeView), ("拆分", SplitView),
            ("压缩", CompressView), ("旋转", RotateView),
            ("删除页面", DeleteView), ("水印", WatermarkView),
            ("加密", EncryptView), ("解密", DecryptView),
            ("页码", PageNumbersView), ("提取文本", ExtractTextView),
        ])
