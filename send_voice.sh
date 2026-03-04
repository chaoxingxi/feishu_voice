#!/bin/bash
# 飞书语音消息发送脚本
# 用法: send_voice.sh "文本内容" <open_id> [voice]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="$SCRIPT_DIR/send_voice.py"

# 默认值
DEFAULT_VOICE="zh-CN-XiaoxiaoNeural"  # 晓晓

# 参数检查
if [ $# -lt 2 ]; then
    echo "用法: $0 \"文本内容\" <open_id> [voice]"
    echo ""
    echo "可用语音:"
    echo "  zh-CN-XiaoxiaoNeural  - 晓晓（女，温暖）✅ 默认"
    echo "  zh-CN-XiaoyiNeural    - 晓伊（女，活泼）"
    echo "  zh-CN-YunxiNeural     - 云希（男，阳光）"
    echo "  zh-CN-YunyangNeural   - 云扬（男，专业）"
    echo ""
    echo "示例:"
    echo "  $0 \"你好\" ou_xxx"
    echo "  $0 \"早上好\" ou_xxx zh-CN-YunxiNeural"
    exit 1
fi

TEXT="$1"
OPEN_ID="$2"
VOICE="${3:-$DEFAULT_VOICE}"

# 调用 Python 脚本
python3 "$PYTHON_SCRIPT" --text "$TEXT" --open-id "$OPEN_ID" --voice "$VOICE" -v
