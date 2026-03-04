---
name: feishu-voice
description: "发送飞书语音消息。使用场景：需要发送语音消息给飞书用户或群聊。默认使用晓晓（标准普通话女声）。"
homepage: https://github.com/openclaw/skills/tree/main/feishu-voice
metadata:
  openclaw:
    emoji: "🔊"
    requires:
      bins: ["edge-tts", "ffmpeg", "curl", "python3"]
---

# 飞书语音消息 Skill

通过飞书 API 发送语音消息，使用 Edge TTS 生成标准普通话语音。

## 安装

### 1. 安装依赖

```bash
# 安装 Edge TTS
uv tool install edge-tts

# 安装 ffmpeg（如果未安装）
sudo apt install ffmpeg
```

### 2. 配置飞书应用

创建配置文件：

```bash
mkdir -p ~/.openclaw/workspace/config
```

创建 `~/.openclaw/workspace/config/feishu_voice.json`：

```json
{
  "app_id": "your_app_id",
  "app_secret": "your_app_secret"
}
```

### 3. 获取飞书应用凭证

1. 访问 [飞书开放平台](https://open.feishu.cn/)
2. 创建企业自建应用
3. 获取 App ID 和 App Secret
4. 开通权限：
   - `im:file:read`
   - `im:file:write`
   - `im:message:send_as_bot`

## 默认配置

- **默认语音：** zh-CN-XiaoxiaoNeural（晓晓，女，温暖，标准普通话）
- **音频格式：** opus（飞书推荐格式）
- **码率：** 32k

## 可用语音

### 标准普通话
- `zh-CN-XiaoxiaoNeural` - 晓晓（女，温暖）✅ 默认
- `zh-CN-XiaoyiNeural` - 晓伊（女，活泼）
- `zh-CN-YunxiNeural` - 云希（男，阳光）
- `zh-CN-YunyangNeural` - 云扬（男，专业）

### 方言
- `zh-CN-liaoning-XiaobeiNeural` - 辽宁小贝（东北话）
- `zh-CN-shaanxi-XiaoniNeural` - 陕西小尼（陕北话）

## 使用场景

✅ **使用此技能：**
- "发语音消息给xxx"
- "用语音告诉xxx"
- "发送语音提醒"
- "朗读这段文字"

## 命令

### 发送语音消息

```bash
# 使用默认语音（晓晓）
bash ~/.openclaw/workspace/skills/feishu-voice/send_voice.sh "要说的内容" <open_id>

# 指定语音
bash ~/.openclaw/workspace/skills/feishu-voice/send_voice.sh "要说的内容" <open_id> zh-CN-YunxiNeural
```

### Python 脚本（更灵活）

```bash
python3 ~/.openclaw/workspace/skills/feishu-voice/send_voice.py \
  --text "要说的内容" \
  --open-id "ou_xxx" \
  --voice "zh-CN-XiaoxiaoNeural"
```

## 示例

```bash
# 发送简单消息
bash ~/.openclaw/workspace/skills/feishu-voice/send_voice.sh \
  "主人，任务已完成，请查收。" \
  ou_fa30b0097e222d64dcbcc0aa45602536

# 使用男声
bash ~/.openclaw/workspace/skills/feishu-voice/send_voice.sh \
  "早上好，今天是美好的一天。" \
  ou_fa30b0097e222d64dcbcc0aa45602536 \
  zh-CN-YunxiNeural

# 发送到群聊（使用 chat_id）
python3 ~/.openclaw/workspace/skills/feishu-voice/send_voice.py \
  --text "大家好，会议将在10分钟后开始。" \
  --chat-id "oc_xxx"
```

## 技术流程

```
文本 → Edge TTS → MP3 → ffmpeg → opus → 飞书上传 → 发送语音消息
```

1. **生成语音**：Edge TTS 将文本转为 MP3
2. **转换格式**：ffmpeg 将 MP3 转为 opus
3. **上传文件**：飞书 API 上传获取 file_key
4. **发送消息**：飞书 API 发送 audio 类型消息

## 注意事项

- 私聊使用 `open_id`，群聊使用 `chat_id`
- 飞书语音消息最大时长：30 分钟
- 文本长度建议：不超过 500 字（避免超时）
- 需要开通飞书应用的消息发送权限

## 文件结构

```
feishu-voice/
├── README.md            # 说明文档
├── SKILL.md             # OpenClaw Skill 定义
├── LICENSE              # MIT License
├── send_voice.py        # Python 实现
├── send_voice.sh        # Bash 脚本
├── config.example.json  # 配置文件模板
└── .gitignore
```
