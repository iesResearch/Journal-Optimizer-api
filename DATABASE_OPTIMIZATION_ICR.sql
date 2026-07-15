-- ============================================================================
-- International Collaboration Distribution API 数据库优化方案
-- ============================================================================
-- API: /2025/get_international_collaboration_distribution/{issn}
-- 问题: 响应时间 40 秒
-- 目标: 降低到 2-5 秒
-- ============================================================================

-- 1️⃣ 检查当前索引状态
-- ============================================================================

-- 检查 articles 表的索引
\d articles

-- 检查 author_affiliations 表的索引
\d author_affiliations

-- 列出所有相关索引
SELECT 
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename IN ('articles', 'author_affiliations')
ORDER BY tablename, indexname;


-- 2️⃣ 必需索引（如果不存在则创建）
-- ============================================================================

-- ✅ articles 表索引
CREATE INDEX IF NOT EXISTS idx_articles_source_issn 
    ON articles(source_issn);

CREATE INDEX IF NOT EXISTS idx_articles_lens_id 
    ON articles(lens_id);

-- ✅ author_affiliations 表索引（最重要！）
CREATE INDEX IF NOT EXISTS idx_author_affiliations_lens_id 
    ON author_affiliations(lens_id);

CREATE INDEX IF NOT EXISTS idx_author_affiliations_country_code 
    ON author_affiliations(country_code) 
    WHERE country_code IS NOT NULL;

-- ✅ 复合索引（专门为 JOIN 查询优化）
CREATE INDEX IF NOT EXISTS idx_author_affiliations_lens_country 
    ON author_affiliations(lens_id, country_code) 
    WHERE country_code IS NOT NULL;


-- 3️⃣ 分析查询性能
-- ============================================================================

-- 使用 EXPLAIN ANALYZE 查看实际执行计划
SET jit = off;

EXPLAIN (ANALYZE, BUFFERS, VERBOSE)
SELECT 
    a.lens_id,
    aa.country_code
FROM articles a
JOIN author_affiliations aa ON a.lens_id = aa.lens_id
WHERE (
    a.source_issn = '21693536'
    OR a.source_issn = '2169-3536'  -- 替换为实际的 issn2
)
AND aa.country_code IS NOT NULL;

-- 查看查询的实际行数
SELECT COUNT(*)
FROM articles a
JOIN author_affiliations aa ON a.lens_id = aa.lens_id
WHERE a.source_issn = '21693536'
AND aa.country_code IS NOT NULL;


-- 4️⃣ 索引使用情况检查
-- ============================================================================

-- 检查索引是否被使用
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
WHERE tablename IN ('articles', 'author_affiliations')
ORDER BY idx_scan DESC;

-- 检查未使用的索引
SELECT 
    schemaname,
    tablename,
    indexname
FROM pg_stat_user_indexes
WHERE idx_scan = 0
AND tablename IN ('articles', 'author_affiliations');


-- 5️⃣ 表统计信息更新
-- ============================================================================

-- 更新表统计信息（帮助查询优化器做出更好的决策）
ANALYZE articles;
ANALYZE author_affiliations;

-- 或者对整个数据库
VACUUM ANALYZE;


-- 6️⃣ 性能优化配置检查
-- ============================================================================

-- 检查 PostgreSQL 配置
SHOW shared_buffers;
SHOW work_mem;
SHOW effective_cache_size;
SHOW random_page_cost;

-- 推荐配置（根据服务器内存调整）
-- shared_buffers = 25% 的总内存（例如：4GB 内存 → 1GB）
-- work_mem = 64MB - 256MB
-- effective_cache_size = 75% 的总内存
-- random_page_cost = 1.1（如果使用 SSD）


-- 7️⃣ 高级优化：部分索引（针对特定查询）
-- ============================================================================

-- 为常见的 ISSN 创建专门的索引
-- 例如，如果 21693536 经常被查询：
CREATE INDEX IF NOT EXISTS idx_articles_issn_21693536 
    ON articles(lens_id) 
    WHERE source_issn = '21693536';

CREATE INDEX IF NOT EXISTS idx_author_aff_for_21693536 
    ON author_affiliations(lens_id, country_code) 
    WHERE country_code IS NOT NULL
    AND lens_id IN (
        SELECT lens_id FROM articles WHERE source_issn = '21693536'
    );


-- 8️⃣ 检查表膨胀（Table Bloat）
-- ============================================================================

-- 检查表是否需要清理
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size,
    n_dead_tup,
    n_live_tup,
    ROUND(n_dead_tup * 100.0 / NULLIF(n_live_tup + n_dead_tup, 0), 2) AS dead_pct
FROM pg_stat_user_tables
WHERE tablename IN ('articles', 'author_affiliations')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- 如果 dead_pct > 10%，执行 VACUUM
VACUUM FULL articles;
VACUUM FULL author_affiliations;


-- 9️⃣ 物化视图方案（推荐，用于替代实时计算）
-- ============================================================================

-- 创建物化视图，预先计算每个 ISSN 的国家统计
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_journal_country_author_stats AS
SELECT 
    a.source_issn,
    aa.country_code,
    COUNT(DISTINCT aa.lens_id) as unique_authors,
    COUNT(*) as total_affiliations
FROM articles a
JOIN author_affiliations aa ON a.lens_id = aa.lens_id
WHERE aa.country_code IS NOT NULL
GROUP BY a.source_issn, aa.country_code;

-- 创建索引
CREATE INDEX idx_mv_country_stats_issn 
    ON mv_journal_country_author_stats(source_issn);

-- 定期刷新（例如每天凌晨 2 点）
-- 可以使用 cron job 或 pg_cron 扩展
REFRESH MATERIALIZED VIEW mv_journal_country_author_stats;

-- 🔧 修改 API 使用物化视图（性能提升 100+ 倍）
/*
SELECT 
    country_code,
    unique_authors
FROM mv_journal_country_author_stats
WHERE source_issn = '21693536';
*/


-- 🔟 临时解决方案：增加语句超时时间
-- ============================================================================

-- 检查当前超时设置
SHOW statement_timeout;

-- 临时增加超时（仅用于诊断，不推荐生产环境）
SET statement_timeout = '60s';


-- ============================================================================
-- 推荐执行顺序
-- ============================================================================

-- Step 1: 创建基础索引（必需）
CREATE INDEX IF NOT EXISTS idx_articles_source_issn ON articles(source_issn);
CREATE INDEX IF NOT EXISTS idx_articles_lens_id ON articles(lens_id);
CREATE INDEX IF NOT EXISTS idx_author_affiliations_lens_id ON author_affiliations(lens_id);
CREATE INDEX IF NOT EXISTS idx_author_affiliations_lens_country ON author_affiliations(lens_id, country_code) WHERE country_code IS NOT NULL;

-- Step 2: 更新统计信息
ANALYZE articles;
ANALYZE author_affiliations;

-- Step 3: 测试查询性能
EXPLAIN (ANALYZE, BUFFERS)
SELECT a.lens_id, aa.country_code
FROM articles a
JOIN author_affiliations aa ON a.lens_id = aa.lens_id
WHERE a.source_issn = '21693536'
AND aa.country_code IS NOT NULL;

-- Step 4: 如果还是慢，考虑物化视图
-- (参见第 9 步)


-- ============================================================================
-- 监控和维护
-- ============================================================================

-- 定期监控慢查询
SELECT 
    query,
    calls,
    total_time,
    mean_time,
    max_time
FROM pg_stat_statements
WHERE query LIKE '%author_affiliations%'
ORDER BY mean_time DESC
LIMIT 10;

-- 定期维护（建议每周执行）
VACUUM ANALYZE articles;
VACUUM ANALYZE author_affiliations;



