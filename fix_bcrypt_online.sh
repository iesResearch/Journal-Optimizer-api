#!/bin/bash
# 線上環境修復 bcrypt 問題的腳本

echo "=========================================="
echo "修復 bcrypt 和 passlib 版本問題"
echo "=========================================="

# 進入項目目錄
cd /mnt/EBS/jo/jo_management_2024 || exit 1

# 激活虛擬環境
source .venv/bin/activate

echo ""
echo "1. 檢查當前版本..."
python check_bcrypt_version.py

echo ""
echo "2. 卸載舊版本..."
uv pip uninstall -y bcrypt passlib

echo ""
echo "3. 安裝正確版本（bcrypt 4.1.2，與 passlib 1.7.4 兼容）..."
uv pip install --no-cache-dir "bcrypt>=4.0.0,<5.0.0"
uv pip install --no-cache-dir "passlib[bcrypt]>=1.7.4"

echo ""
echo "4. 驗證安裝..."
uv pip show bcrypt passlib

echo ""
echo "5. 再次檢查..."
python check_bcrypt_version.py

echo ""
echo "=========================================="
echo "修復完成！請重啟服務："
echo "pkill -f 'gunicorn.*main:app'"
echo "nohup env ENVIRONMENT=production uv run gunicorn -w 1 -k uvicorn.workers.UvicornWorker main:app --bind 0.0.0.0:8791 > app.log 2>&1 &"
echo "=========================================="

