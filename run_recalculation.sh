#!/bin/bash

echo "🔄 開始重新計算國際合作數據..."

# 檢查是否在正確的目錄
if [ ! -f "recalculate_international_collaboration.py" ]; then
    echo "❌ 請在包含 recalculate_international_collaboration.py 的目錄中執行此腳本"
    exit 1
fi

# 檢查虛擬環境
if [ ! -d ".venv" ]; then
    echo "❌ 找不到虛擬環境 .venv"
    echo "請先運行: uv venv && source .venv/bin/activate"
    exit 1
fi

# 激活虛擬環境
source .venv/bin/activate

# 運行重新計算
echo "🚀 執行重新計算..."
python recalculate_international_collaboration.py

echo "✅ 重新計算完成！"
