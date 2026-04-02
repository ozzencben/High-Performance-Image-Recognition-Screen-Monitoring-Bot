from pydantic import BaseModel, Field
import sys
import os


class WindowSettings(BaseModel):
    TITLE: str = "BlueStacks"
    TARGET_HEIGHT: int = 800
    TARGET_WIDTH: int = 465


class VisionSettings(BaseModel):
    THRESHOLD: float = 0.70


class Settings(BaseModel):
    window: WindowSettings = Field(default_factory=WindowSettings)
    vision: VisionSettings = Field(default_factory=VisionSettings)


def resource_path(relative_path: str) -> str:
    """
    Dosya yolunu hem geliştirme (Python) hem de paketlenmiş (.exe)
    modu için uyumlu hale getirir.
    """
    try:
        # PyInstaller geçici bir klasör oluşturur ve yolu _MEIPASS içine saklar
        base_path = sys._MEIPASS  # type: ignore
    except Exception:
        # Eğer exe değilse normal bulunduğumuz klasörü baz al
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


settings = Settings()
