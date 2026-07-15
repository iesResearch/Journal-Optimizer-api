#!/usr/bin/env python3
"""
檢查重新計算的結果
"""

import asyncio
from sqlalchemy import text
from db import get_async_db_2025

async def check_result():
    """檢查重新計算結果"""
    async for db_session in get_async_db_2025():
        try:
            test_issn = "21693536"
            
            print(f"=== 檢查 ISSN {test_issn} 的重新計算結果 ===")
            
            # 檢查數據庫記錄
            query = text("""
                SELECT 
                    issn,
                    total_papers,
                    international_papers,
                    international_ratio,
                    country_counts,
                    country_collaborations
                FROM jo_meta_international_collaboration
                WHERE issn = :issn
            """)
            
            result = await db_session.execute(query, {'issn': test_issn})
            record = result.fetchone()
            
            if record:
                print("✅ 找到重新計算的記錄:")
                print(f"  ISSN: {record[0]}")
                print(f"  總論文數: {record[1]}")
                print(f"  國際合作論文數: {record[2]}")
                print(f"  國際合作比例: {record[3]*100:.2f}%")
                print(f"  國家統計 (所有論文): {record[4]}")
                print(f"  國家統計 (僅國際合作): {record[5]}")
                
                # 檢查是否還有 'Japan'
                country_counts = record[4]
                country_collaborations = record[5]
                
                if 'Japan' in str(country_counts) or 'Japan' in str(country_collaborations):
                    print("❌ 仍然包含 'Japan' 數據")
                else:
                    print("✅ 沒有 'Japan' 數據，應該包含 'JP' 數據")
                    
            else:
                print("❌ 沒有找到記錄")
            
            # 檢查總記錄數
            total_query = text("SELECT COUNT(*) FROM jo_meta_international_collaboration")
            result = await db_session.execute(total_query)
            total_records = result.scalar_one()
            print(f"\n總共重新計算了 {total_records} 個 ISSN 的記錄")
            
        except Exception as e:
            print(f"檢查出錯: {str(e)}")
        finally:
            break

if __name__ == "__main__":
    asyncio.run(check_result())
