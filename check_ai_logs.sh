#!/bin/bash
# 快速查看 AI 服务日志

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

LOG_FILE="maiAgent_test/ai_service.log"

echo "========================================"
echo "AI 服务日志检查"
echo "========================================"

# 检查日志文件是否存在
if [ ! -f "$LOG_FILE" ]; then
    echo -e "${RED}错误: 日志文件不存在 ($LOG_FILE)${NC}"
    echo "服务可能未启动或日志路径不正确"
    exit 1
fi

# 显示日志文件信息
echo -e "\n${BLUE}日志文件信息:${NC}"
ls -lh "$LOG_FILE"

# 显示最后更新时间
echo -e "\n${BLUE}最后更新时间:${NC}"
stat -c '%y' "$LOG_FILE" 2>/dev/null || stat -f '%Sm' "$LOG_FILE" 2>/dev/null

# 显示日志行数
LINE_COUNT=$(wc -l < "$LOG_FILE")
echo -e "\n${BLUE}总行数:${NC} $LINE_COUNT"

# 检查是否有错误
ERROR_COUNT=$(grep -ic "error" "$LOG_FILE" 2>/dev/null || echo "0")
EXCEPTION_COUNT=$(grep -ic "exception" "$LOG_FILE" 2>/dev/null || echo "0")
TRACEBACK_COUNT=$(grep -ic "traceback" "$LOG_FILE" 2>/dev/null || echo "0")

echo -e "\n${YELLOW}错误统计:${NC}"
echo "  Error: $ERROR_COUNT"
echo "  Exception: $EXCEPTION_COUNT"
echo "  Traceback: $TRACEBACK_COUNT"

if [ $ERROR_COUNT -gt 0 ] || [ $EXCEPTION_COUNT -gt 0 ] || [ $TRACEBACK_COUNT -gt 0 ]; then
    echo -e "\n${RED}发现错误！显示错误详情:${NC}"
    echo "========================================"
    grep -iE "error|exception|traceback" "$LOG_FILE" | tail -n 20
    echo "========================================"
else
    echo -e "\n${GREEN}✓ 未发现明显错误${NC}"
fi

# 显示最后 20 行日志
echo -e "\n${BLUE}最后 20 行日志:${NC}"
echo "========================================"
tail -n 20 "$LOG_FILE"
echo "========================================"

# 提供后续操作提示
echo -e "\n${YELLOW}后续操作:${NC}"
echo "  1. 实时监控日志: tail -f $LOG_FILE"
echo "  2. 查看完整日志: cat $LOG_FILE"
echo "  3. 查看最后 100 行: tail -n 100 $LOG_FILE"
echo "  4. 搜索错误: grep -i error $LOG_FILE"
echo "  5. 清空日志: echo '' > $LOG_FILE"
echo ""

