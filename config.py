# config.py

# --- CẤU HÌNH API ---
API_KEYS = [
]

MODEL_NAME = "z.ai:glm-4.5"
API_URL = "https://api.llm.ai.vn/v1/chat/completions"
BATCH_SIZE = 15

# Tự động tính toán số luồng tối ưu
cal_workers = len(API_KEYS) * 2
MAX_WORKERS = max(3, min(cal_workers, 10))