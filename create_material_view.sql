CREATE MATERIALIZED VIEW ranked_fields AS
SELECT 
    a2.source_issn,
    f2.field_name,
    COUNT(DISTINCT a2.lens_id) as article_count,
    ROW_NUMBER() OVER (
        PARTITION BY a2.source_issn 
        ORDER BY COUNT(DISTINCT a2.lens_id) DESC
    ) as field_rank
FROM articles a2
INNER JOIN fields_of_study f2 ON a2.lens_id = f2.lens_id
WHERE a2.source_issn IS NOT NULL 
  AND f2.field_name IS NOT NULL
  AND a2.title IS NOT NULL
GROUP BY a2.source_issn, f2.field_name;



CREATE MATERIALIZED VIEW ranked_articles AS
WITH limited_articles AS (
    SELECT 
        a.source_issn,
        f.field_name,
        a.lens_id,
        a.title,
        ROW_NUMBER() OVER (
            PARTITION BY a.source_issn, f.field_name 
            ORDER BY a.title
        ) AS article_rank
    FROM articles a
    JOIN fields_of_study f 
        ON a.lens_id = f.lens_id
    JOIN ranked_fields rf
        ON a.source_issn = rf.source_issn
       AND f.field_name = rf.field_name
    WHERE rf.field_rank <= 10
)
SELECT 
    source_issn,
    field_name,
    lens_id,
    title,
    article_rank
FROM limited_articles
WHERE article_rank <= 10;


CREATE MATERIALIZED VIEW mv_issn_field_top10_articles_random AS
WITH ranked_articles AS (
    SELECT 
        a.source_issn,
        f.field_name,
        a.lens_id,
        a.title,
        ROW_NUMBER() OVER (
            PARTITION BY a.source_issn, f.field_name
            ORDER BY RANDOM()
        ) AS article_rank
    FROM articles a
    INNER JOIN fields_of_study f 
        ON a.lens_id = f.lens_id
    INNER JOIN ranked_fields rf
        ON a.source_issn = rf.source_issn
       AND f.field_name = rf.field_name
    WHERE rf.field_rank <= 10   -- 每個 ISSN 的前 10 個領域
)
SELECT 
    source_issn,
    field_name,
    ARRAY_AGG(title ORDER BY article_rank) AS article_titles,
    ARRAY_AGG(lens_id ORDER BY article_rank) AS lens_ids
FROM ranked_articles
WHERE article_rank <= 10   -- 這裡控制只取前 10 篇
GROUP BY source_issn, field_name;




SELECT 
    source_issn,
    field_name,
    COALESCE(array_length(article_titles, 1), 0) AS selected_articles_count,
    STRING_AGG(title, ' | ' ORDER BY title) AS article_titles,
    STRING_AGG(lens_id::text, ', ' ORDER BY title) AS lens_ids
FROM (
    SELECT 
        source_issn,
        field_name,
        unnest(article_titles) AS title,
        unnest(article_ids)   AS lens_id
    FROM mv_issn_field_top10_articles_random
) t
GROUP BY source_issn, field_name
ORDER BY source_issn, selected_articles_count DESC
LIMIT 100;
