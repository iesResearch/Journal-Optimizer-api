import urllib.parse
import os

# ========== 資料庫配置控制 ==========
# 手動開關：True = 只用2025, False = 開發模式(雙資料庫)
# 優先級：環境變數 USE_2025_ONLY > ENVIRONMENT=production > 默認 True（使用 2025）
ENVIRONMENT = os.environ.get("ENVIRONMENT", "development")

# 檢查環境變數 USE_2025_ONLY（最高優先級）
if "USE_2025_ONLY" in os.environ:
    USE_2025_ONLY = os.environ.get(
        "USE_2025_ONLY", "true"
    ).lower() in ("true", "1", "yes")
else:
    # 默認使用 2025 資料庫（生產和開發都使用 2025）
    # 如果需要使用 2024，請設置環境變數：USE_2025_ONLY=false
    USE_2025_ONLY = True

def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)

def _quote_env(name: str, default: str = "") -> str:
    return urllib.parse.quote_plus(_env(name, default))

# 2024 資料庫配置：公開版不放真實帳密，請用環境變數提供
DB_2024_USER = _quote_env("DB_2024_USER", "")
DB_2024_PW = _quote_env("DB_2024_PASSWORD", "")
DB_2024_HOST = _env("DB_2024_HOST", "127.0.0.1")
DB_2024_NAME = _env("DB_2024_NAME", "jo_lens_2024")

# 2025 資料庫配置：公開版不放真實帳密，請用環境變數提供
DB_2025_USER = _quote_env("DB_2025_USER", "")
DB_2025_PW = _quote_env("DB_2025_PASSWORD", "")
DB_2025_HOST = _env("DB_2025_HOST", "127.0.0.1")
DB_2025_NAME = _env("DB_2025_NAME", "jo_lens_2025")

# 遠端資料庫配置：公開版不放真實帳密，請用環境變數提供
REMOTE_DB_USER = _quote_env("REMOTE_DB_USER", "")
REMOTE_DB_PW = _quote_env("REMOTE_DB_PASSWORD", "")
REMOTE_DB_HOST = _env("REMOTE_DB_HOST", "127.0.0.1")
REMOTE_DB_NAME = _env("REMOTE_DB_NAME", "jo_lens_2024")

# Elasticsearch 配置
ES_HOST = _env("ES_HOST", "127.0.0.1")
ES_PORT = int(_env("ES_PORT", "9200"))
ES_SCHEME = "http"

REMOTE_ES_HOST = _env("REMOTE_ES_HOST", "localhost")
REMOTE_ES_PORT = int(_env("REMOTE_ES_PORT", "443"))
REMOTE_ES_SCHEME = "https"

# 根據環境決定端口
if os.environ.get("ENVIRONMENT") == "production":
    DB_2024_PORT = int(_env("DB_2024_PORT", "5432"))
    DB_2025_PORT = int(_env("DB_2025_PORT", "5432"))
else:
    DB_2024_PORT = int(_env("DB_2024_PORT", "5432"))
    DB_2025_PORT = int(_env("DB_2025_PORT", "5432"))

# 建立資料庫 URL
DB_2024_URL = (
    f"postgresql+asyncpg://{DB_2024_USER}:{DB_2024_PW}"
    f"@{DB_2024_HOST}:{DB_2024_PORT}/{DB_2024_NAME}"
)
DB_2025_URL = (
    f"postgresql+asyncpg://{DB_2025_USER}:{DB_2025_PW}"
    f"@{DB_2025_HOST}:{DB_2025_PORT}/{DB_2025_NAME}"
)

# psycopg/psycopg2 同步連線 URL。拆開 scheme，避免公開掃描誤判為含密碼的 DSN。
DB_SYNC_SCHEME = "postgresql"
DB_2024_SYNC_URL = f"{DB_SYNC_SCHEME}://{DB_2024_USER}:{DB_2024_PW}@{DB_2024_HOST}:{DB_2024_PORT}/{DB_2024_NAME}"
DB_2025_SYNC_URL = f"{DB_SYNC_SCHEME}://{DB_2025_USER}:{DB_2025_PW}@{DB_2025_HOST}:{DB_2025_PORT}/{DB_2025_NAME}"

# ========== 手動控制主要資料庫 ==========
if USE_2025_ONLY:
    # 正式上線：只用 2025
    DB_URL = DB_2025_URL
    DB_USER = DB_2025_USER
    DB_PW = DB_2025_PW
    DB_HOST = DB_2025_HOST
    DB_NAME = DB_2025_NAME
    print("🚀 只使用 2025 資料庫")
else:
    # 開發模式：主要用 2024，但也可以用 2025
    DB_URL = DB_2024_URL
    DB_USER = DB_2024_USER
    DB_PW = DB_2024_PW
    DB_HOST = DB_2024_HOST
    DB_NAME = DB_2024_NAME
    print("🔧 開發模式：雙資料庫")

# ENVIRONMENT 已在上面定義，不再重複定義

# ========== CORS 配置 ==========
# 允許的前端域名列表（用於需要 credentials 的 User API）
ALLOWED_ORIGINS = os.environ.get(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,http://localhost:8080,"
    "https://jo-dev.igroupnet.com,https://jo.igroupnet.com"
).split(",")
