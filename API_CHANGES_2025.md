# 2025 年期刊详情 API 更新说明

## 📋 目录

1. [变更概述](#变更概述)
2. [主要端点](#主要端点)
3. [使用场景](#使用场景)
4. [前端实现示例](#前端实现示例)

---

## 变更概述

### 🎯 为什么要改？

原来的 `/detail/{issn}` API 返回所有文章（可能数万篇），导致：

- ⚠️ 响应时间长（10-30 秒）
- ⚠️ CPU 占用高（30-40%）
- ⚠️ 前端渲染慢（大量 DOM 节点）

### ✅ 改进方案

1. `/detail/{issn}` - 快速预览（只返回前 1000 篇）
2. `/detail/{issn}/articles` - 深度查询（支持分页和过滤）

---

## 主要端点

### 1️⃣ `/detail/{issn}` - 期刊详情（快速预览）

#### 📍 用途

获取期刊的完整信息 + 前 1000 篇文章

#### 🔧 变更内容

**新增字段：**

```json
{
  "additional_titles": [...],           // 前 1000 篇文章
  "total_additional_titles": 67797,     // ✅ 新增：实际总文章数
  "articles_displayed": 1000,           // ✅ 新增：当前显示数量
  "articles_limit": 1000,               // ✅ 新增：限制数量
  "has_more_articles": true,            // ✅ 新增：是否还有更多
  "eurekalert_titles_count": 13,        // ✅ 修改：所有文章中的 EurekAlert 总数
  "eurekalert_in_displayed": 1          // ✅ 新增：当前 1000 篇中的 EurekAlert 数量
}
```

#### 📖 使用示例

```javascript
// 获取期刊详情
const response = await fetch("/2025/detail/21693536");
const data = await response.json();

console.log(`总文章数: ${data.total_additional_titles}`); // 67797
console.log(`当前显示: ${data.articles_displayed}`); // 1000
console.log(`EurekAlert 总数: ${data.eurekalert_titles_count}`); // 13
console.log(`是否有更多: ${data.has_more_articles}`); // true

// 判断是否需要"加载更多"按钮
if (data.has_more_articles) {
  showLoadMoreButton();
}
```

---

### 2️⃣ `/detail/{issn}/articles` - 文章列表（深度查询）

#### 📍 用途

获取期刊的所有文章，支持分页和过滤

#### 🔧 参数

| 参数             | 类型     | 必填 | 默认值 | 说明                                 |
| ---------------- | -------- | ---- | ------ | ------------------------------------ |
| `page`           | int      | 否   | 1      | 页码（从 1 开始）                    |
| `page_size`      | int      | 否   | 1000   | 每页数量（10-2000）                  |
| `field_of_study` | string[] | 否   | null   | 研究领域过滤（可传多个）             |
| `source`         | string   | 否   | null   | 来源过滤：`articles` 或 `eurekalert` |

#### 📖 使用示例

**1. 基本分页**

```javascript
// 获取第 2 页（第 1001-2000 篇文章）
const response = await fetch(
  "/2025/detail/21693536/articles?page=2&page_size=1000"
);
const data = await response.json();

console.log(data);
// {
//   "articles": [...],           // 1000 篇文章
//   "current_page": 2,
//   "page_size": 1000,
//   "total_articles": 67797,
//   "total_pages": 68,
//   "has_more": true
// }
```

**2. 过滤 EurekAlert 文章**

```javascript
// 获取所有 EurekAlert 文章
const response = await fetch(
  "/2025/detail/20411723/articles?source=eurekalert"
);
const data = await response.json();

console.log(`找到 ${data.articles_count} 篇 EurekAlert 文章`); // 13
// {
//   "articles": [
//     {
//       "title": "...",
//       "lens_id": "...",
//       "source": "eurekalert",
//       "doi": "10.1234/...",
//       "pr_id": "940531",
//       "year": 2022
//     }
//   ],
//   "total_articles": 13,
//   "eurekalert_count": 13
// }
```

**3. 按研究领域过滤（单个）**

```javascript
// 获取 Medicine 领域的文章
const response = await fetch(
  "/2025/detail/21693536/articles?field_of_study=Medicine"
);
```

**4. 按多个研究领域过滤（OR 条件）**

```javascript
// 获取 Medicine 或 Biology 领域的文章
const url = new URL("/2025/detail/21693536/articles", window.location.origin);
url.searchParams.append("field_of_study", "Medicine");
url.searchParams.append("field_of_study", "Biology");

const response = await fetch(url);
const data = await response.json();

// 文章包含 Medicine 或 Biology 任意一个领域即可
```

**5. 组合过滤**

```javascript
// 获取 Medicine 领域的 EurekAlert 文章
const url = new URL("/2025/detail/20411723/articles", window.location.origin);
url.searchParams.append("field_of_study", "Medicine");
url.searchParams.append("source", "eurekalert");

const response = await fetch(url);
```

---

## 使用场景

### 场景 1：期刊详情页（快速加载）

```javascript
async function loadJournalDetail(issn) {
  // 1. 快速加载期刊信息 + 前 1000 篇文章
  const response = await fetch(`/2025/detail/${issn}`);
  const journal = await response.json();

  // 2. 显示期刊信息
  displayJournalInfo(journal);

  // 3. 显示前 1000 篇文章
  displayArticles(journal.additional_titles);

  // 4. 显示统计信息
  displayStats({
    total: journal.total_additional_titles,
    displayed: journal.articles_displayed,
    eurekalert: journal.eurekalert_titles_count,
  });

  // 5. 如果还有更多文章，显示"加载更多"按钮
  if (journal.has_more_articles) {
    showLoadMoreButton();
  }
}
```

---

### 场景 2：加载更多文章（分页）

```javascript
class ArticlesLoader {
  constructor(issn) {
    this.issn = issn;
    this.currentPage = 1;
    this.pageSize = 1000;
  }

  async loadMore() {
    // 直接加载下一页
    this.currentPage++;

    const url = `/2025/detail/${this.issn}/articles`;
    const params = new URLSearchParams({
      page: this.currentPage,
      page_size: this.pageSize,
    });

    const response = await fetch(`${url}?${params}`);
    const data = await response.json();

    // 追加到列表
    appendArticles(data.articles);

    // 检查是否还有更多
    if (!data.has_more) {
      hideLoadMoreButton();
    }

    return data;
  }
}

// 使用
const loader = new ArticlesLoader("21693536");
document.getElementById("loadMore").addEventListener("click", () => {
  loader.loadMore();
});
```

---

### 场景 3：过滤功能（EurekAlert 文章）

```javascript
async function showEurekAlertArticles(issn) {
  const response = await fetch(
    `/2025/detail/${issn}/articles?source=eurekalert`
  );
  const data = await response.json();

  console.log(`找到 ${data.eurekalert_count} 篇 EurekAlert 文章`);

  // 显示 EurekAlert 文章
  displayArticles(data.articles);

  // 显示过滤状态
  showFilterStatus({
    source: "EurekAlert",
    count: data.eurekalert_count,
    total: data.total_articles,
  });
}
```

---

### 场景 4：研究领域过滤

```javascript
async function filterByFields(issn, fields) {
  const url = new URL(`/2025/detail/${issn}/articles`, window.location.origin);

  // 添加多个研究领域
  fields.forEach((field) => {
    url.searchParams.append("field_of_study", field);
  });

  const response = await fetch(url);
  const data = await response.json();

  console.log(`找到 ${data.total_articles} 篇文章`);

  return data;
}

// 使用示例
const data = await filterByFields("21693536", ["Medicine", "Biology"]);
```

---

### 场景 5：完整的前端实现（Vue.js 示例）

```vue
<template>
  <div class="journal-detail">
    <!-- 期刊信息 -->
    <div class="journal-info">
      <h1>{{ journal.JournalMeta.Title }}</h1>
      <p>总文章数: {{ journal.total_additional_titles }}</p>
      <p>EurekAlert 文章: {{ journal.eurekalert_titles_count }}</p>
    </div>

    <!-- 过滤器 -->
    <div class="filters">
      <select v-model="sourceFilter">
        <option value="">全部来源</option>
        <option value="articles">普通文章</option>
        <option value="eurekalert">EurekAlert</option>
      </select>

      <multiselect
        v-model="selectedFields"
        :options="availableFields"
        multiple
        placeholder="选择研究领域"
      />

      <button @click="applyFilters">应用过滤</button>
    </div>

    <!-- 文章列表 -->
    <div class="articles-list">
      <article-card
        v-for="article in articles"
        :key="article.lens_id"
        :article="article"
      />
    </div>

    <!-- 分页 / 加载更多 -->
    <div class="pagination">
      <p>显示 {{ displayedCount }} / {{ totalCount }} 篇</p>
      <button v-if="hasMore" @click="loadMore" :disabled="loading">
        {{ loading ? "加载中..." : "加载更多" }}
      </button>
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      issn: this.$route.params.issn,
      journal: null,
      articles: [],
      currentPage: 1,
      pageSize: 1000,
      totalCount: 0,
      displayedCount: 0,
      hasMore: false,
      loading: false,
      sourceFilter: "",
      selectedFields: [],
      availableFields: [],
    };
  },

  async mounted() {
    await this.loadJournalDetail();
  },

  methods: {
    async loadJournalDetail() {
      // 1. 加载期刊详情（包含前 1000 篇）
      const response = await fetch(`/2025/detail/${this.issn}`);
      this.journal = await response.json();

      // 2. 初始化文章列表
      this.articles = this.journal.additional_titles;
      this.totalCount = this.journal.total_additional_titles;
      this.displayedCount = this.journal.articles_displayed;
      this.hasMore = this.journal.has_more_articles;

      // 3. 获取可用的研究领域
      this.availableFields = this.getUniqueFields();
    },

    async loadMore() {
      this.loading = true;
      this.currentPage++;

      try {
        const url = new URL(
          `/2025/detail/${this.issn}/articles`,
          window.location.origin
        );
        url.searchParams.set("page", this.currentPage);
        url.searchParams.set("page_size", this.pageSize);

        // 应用过滤条件
        if (this.sourceFilter) {
          url.searchParams.set("source", this.sourceFilter);
        }
        this.selectedFields.forEach((field) => {
          url.searchParams.append("field_of_study", field);
        });

        const response = await fetch(url);
        const data = await response.json();

        // 追加文章
        this.articles.push(...data.articles);
        this.displayedCount += data.articles.length;
        this.hasMore = data.has_more;
      } finally {
        this.loading = false;
      }
    },

    async applyFilters() {
      // 重置并重新加载
      this.currentPage = 1;
      this.articles = [];
      this.displayedCount = 0;

      const url = new URL(
        `/2025/detail/${this.issn}/articles`,
        window.location.origin
      );
      url.searchParams.set("page", 1);
      url.searchParams.set("page_size", this.pageSize);

      if (this.sourceFilter) {
        url.searchParams.set("source", this.sourceFilter);
      }
      this.selectedFields.forEach((field) => {
        url.searchParams.append("field_of_study", field);
      });

      const response = await fetch(url);
      const data = await response.json();

      this.articles = data.articles;
      this.totalCount = data.total_articles;
      this.displayedCount = data.articles.length;
      this.hasMore = data.has_more;
    },

    getUniqueFields() {
      const fields = new Set();
      this.journal.additional_titles.forEach((article) => {
        article.fields_of_study.forEach((field) => fields.add(field));
      });
      return Array.from(fields).sort();
    },
  },
};
</script>
```

---

## 📊 响应字段对比

### `/detail/{issn}` 响应

```json
{
  "CitationMean": 12.5,
  "JournalMeta": { ... },
  "FieldOfStudy": [ ... ],

  // ===== 文章相关字段 =====
  "additional_titles": [ ... ],           // 前 1000 篇文章
  "total_additional_titles": 67797,       // ✅ 实际总数
  "articles_displayed": 1000,             // ✅ 当前显示
  "articles_limit": 1000,                 // ✅ 限制数量
  "has_more_articles": true,              // ✅ 是否还有更多

  // ===== EurekAlert 统计 =====
  "eurekalert_titles_count": 13,          // ✅ 所有文章的总数
  "eurekalert_in_displayed": 1            // ✅ 当前 1000 篇中的数量
}
```

### `/detail/{issn}/articles` 响应

```json
{
  "articles": [ ... ],                    // 文章列表
  "current_page": 1,
  "page_size": 1000,
  "total_articles": 67797,                // 过滤后的总数
  "total_pages": 68,
  "articles_count": 1000,                 // 当前页数量
  "eurekalert_count": 13,                 // 当前页 EurekAlert 数量
  "has_more": true,
  "filters": {
    "field_of_study": ["Medicine"],
    "source": null
  }
}
```

---

## ⚡ 性能对比

| 场景                 | 旧版     | 新版          |
| -------------------- | -------- | ------------- |
| 首次加载（67797 篇） | 20-30 秒 | **2-3 秒** ⚡ |
| CPU 占用             | 30-40%   | **5-10%** ⚡  |
| 内存占用             | 高       | **低** ⚡     |
| 前端渲染             | 卡顿     | **流畅** ⚡   |

---

## 🎯 最佳实践

### 1. 首页加载

- ✅ 使用 `/detail/{issn}` 快速展示
- ✅ 只显示前 1000 篇
- ✅ 提供"加载更多"按钮

### 2. 深度查询

- ✅ 使用 `/articles` API
- ✅ 实现虚拟滚动（推荐）
- ✅ 添加过滤和搜索功能

### 3. EurekAlert 功能

- ✅ 在 `/detail` 响应中显示总数
- ✅ 使用 `/articles?source=eurekalert` 查看详情
- ✅ 可与研究领域过滤组合使用

---

## 📞 技术支持

如有问题，请联系后端团队。

更新日期：2026-01-14


