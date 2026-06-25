from ._base import _PageBase
from ..views import AudioConvertView, AudioExtractView

class AudioPage(_PageBase):
    def __init__(self, master):
        super().__init__(master, "音频转换", [
            ("格式转换", AudioConvertView),
            ("提取音频", AudioExtractView),
        ])
