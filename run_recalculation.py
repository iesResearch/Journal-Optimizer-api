#!/usr/bin/env python3
"""
重新計算國際合作數據
"""

import asyncio
from routers.year_2025.recalculate_international_collaboration_optimized import recalculate_international_collaboration_optimized
from db import get_async_db_2025

async def run_recalculation():
    """運行重新計算"""
    async for db_session in get_async_db_2025():
        try:
            print("開始重新計算國際合作數據...")
            await recalculate_international_collaboration_optimized(db_session)
            print("重新計算完成！")
        except Exception as e:
            print(f"重新計算出錯: {str(e)}")
        finally:
            break

if __name__ == "__main__":
    asyncio.run(run_recalculation())
