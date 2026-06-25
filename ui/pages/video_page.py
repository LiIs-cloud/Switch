from ._base import _PageBase
from ..views import VideoConvertView, VideoToGifView, AudioExtractView

class VideoPage(_PageBase):
    def __init__(self, master):
        super().__init__(master, "视频转换", [
            ("格式转换", VideoConvertView),
            ("视频转 GIF", VideoToGifView),
            ("提取音频", AudioExtractView),
        ])
