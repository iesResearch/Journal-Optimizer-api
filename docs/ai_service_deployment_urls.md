# AI 服務部署 URL 說明

## 服務架構

- **FastAPI 服務**：端口 8791，通過 Nginx 代理
- **Flask AI 服務**：端口 5000，通過 Nginx 代理

## URL 映射規則

### FastAPI 服務（參考）

**本地開發**：

```
http://localhost:8791/2025/listpost-combined/*
```

**線上生產**：

```
https://jo-dev.igroupnet.com/2025_api_jo/2025/listpost-combined/*
```

**映射規則**：

- 本地：`http://localhost:8791` + `/2025/...`
- 線上：`https://jo-dev.igroupnet.com` + `/2025_api_jo` + `/2025/...`

---

### Flask AI 服務

#### 本地開發環境

**基礎 URL**：`http://localhost:5000`

**主要端點**：

- `GET  /api/health` - 健康檢查
- `POST /api/query` - 非串流查詢
- `POST /api/query/stream` - 串流查詢 (SSE)
- `GET  /api/search-history` - 查詢搜索歷史
- `GET  /api/files` - 列出知識庫檔案
- `GET  /api/config` - 取得配置

**完整 URL 範例**：

```
http://localhost:5000/api/search-history?page=1&page_size=20
http://localhost:5000/api/query/stream
```

#### 線上生產環境（推測）

根據 FastAPI 的 URL 模式，Flask AI 服務的線上 URL 可能是：

**選項 1：通過 `/2025_api_jo/ai_api/` 前綴**

```
https://jo-dev.igroupnet.com/2025_api_jo/ai_api/api/search-history?page=1&page_size=20
https://jo-dev.igroupnet.com/2025_api_jo/ai_api/api/query/stream
```

**選項 2：通過 `/2025_api_jo/api/` 前綴**

```
https://jo-dev.igroupnet.com/2025_api_jo/api/search-history?page=1&page_size=20
https://jo-dev.igroupnet.com/2025_api_jo/api/query/stream
```

**選項 3：直接代理到端口 5000（不推薦，可能與 FastAPI 衝突）**

```
https://jo-dev.igroupnet.com/api/search-history?page=1&page_size=20
```

---

## 確認 Nginx 配置

要確認實際的線上 URL，請檢查 Nginx 配置文件中的 `location` 區塊：

```nginx
# 可能的配置範例 1
location /2025_api_jo/ai_api/ {
    proxy_pass http://localhost:5000/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}

# 可能的配置範例 2
location /2025_api_jo/api/ {
    proxy_pass http://localhost:5000/api/;
    # ... 其他配置
}
```

---

## 測試方法

### 1. 本地測試

```bash
# 測試健康檢查
curl http://localhost:5000/api/health

# 測試搜索歷史（需要 JWT token）
curl -X GET "http://localhost:5000/api/search-history?page=1&page_size=20" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 2. 線上測試

```bash
# 測試健康檢查（根據實際 Nginx 配置調整路徑）
curl https://jo-dev.igroupnet.com/2025_api_jo/ai_api/api/health

# 測試搜索歷史（根據實際 Nginx 配置調整路徑）
curl -X GET "https://jo-dev.igroupnet.com/2025_api_jo/ai_api/api/search-history?page=1&page_size=20" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

---

## 建議的 Nginx 配置

如果還沒有配置，建議使用以下配置：

```nginx
# Flask AI 服務代理
location /2025_api_jo/ai_api/ {
    rewrite ^/2025_api_jo/ai_api/(.*)$ /$1 break;
    proxy_pass http://localhost:5000;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection 'upgrade';
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_cache_bypass $http_upgrade;

    # SSE 支持
    proxy_buffering off;
    proxy_cache off;
    chunked_transfer_encoding on;
}
```

使用此配置後，線上 URL 將是：

```
https://jo-dev.igroupnet.com/2025_api_jo/ai_api/api/search-history
https://jo-dev.igroupnet.com/2025_api_jo/ai_api/api/query/stream
```

---

## 快速確認方法

1. **查看 Nginx 配置**：

   ```bash
   sudo nginx -T | grep -A 10 "location.*5000\|location.*ai_api\|location.*api"
   ```

2. **查看服務器日誌**：

   ```bash
   tail -f /var/log/nginx/access.log
   ```

3. **測試連接**：
   ```bash
   curl -I https://jo-dev.igroupnet.com/2025_api_jo/ai_api/api/health
   ```

---

## 總結

- **本地開發**：`http://localhost:5000/api/search-history`
- **線上生產**：需要根據實際 Nginx 配置確定，可能是：
  - `https://jo-dev.igroupnet.com/2025_api_jo/ai_api/api/search-history`
  - 或其他路徑（請檢查 Nginx 配置）

建議聯繫系統管理員確認實際的 Nginx 配置路徑。
