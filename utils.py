# utils.py
import ctypes

def enable_high_dpi_awareness():
    """Kích hoạt chế độ nét cao cho màn hình High DPI (Windows)"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

def is_valid_text(text):
    """Kiểm tra xem text có phải là rác (file ảnh, âm thanh...) không"""
    if (text.strip() 
        and not text.startswith("gui/") 
        and not text.startswith("audio/") 
        and not text.startswith("images/") 
        and not text.endswith((".png", ".ogg", ".mp3", ".webp"))):
        return True
    return False