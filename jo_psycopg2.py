# Example scratch file kept for SQL reference only.
# Do not place database credentials in this file; use environment variables in real scripts.

# # 創建游標對象
# cur = conn.cursor()

# # 執行SQL語句
# sql_query = """
# INSERT INTO article_meta (issn, lens_id, metadata)
# SELECT DISTINCT ON (lens_id)
#   jp.issn,
#   lens_id_obj->>'lens_id' AS lens_id,
#   jp.response::jsonb AS metadata
# FROM journal_pub_total jp
# CROSS JOIN LATERAL jsonb_array_elements(jp.response::jsonb) AS lens_id_obj
# WHERE jp.response IS NOT NULL
# ON CONFLICT (lens_id) DO UPDATE SET
#   metadata = EXCLUDED.metadata
# WHERE EXCLUDED.metadata->>'total' > article_meta.metadata->>'total';
# """

# cur.execute(sql_query)

# # 提交事務
# conn.commit()

# # 關閉游標和連接
# cur.close()
# conn.close()
