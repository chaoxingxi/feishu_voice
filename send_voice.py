#!/usr/bin/env python3
"""
飞书语音消息发送工具

使用 Edge TTS 生成语音，通过飞书 API 发送语音消息。
默认使用晓晓（zh-CN-XiaoxiaoNeural）标准普通话女声。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import requests

# 默认语音
DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"  # 晓晓，标准普通话女声

# 配置文件路径
CONFIG_PATHS = [
    Path.home() / ".openclaw" / "workspace" / "config" / "feishu_voice.json",
    Path.home() / ".config" / "feishu-voice" / "config.json",
    Path(__file__).parent / "config.json",
]


def load_config() -> dict:
    """加载配置文件"""
    for config_path in CONFIG_PATHS:
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)

    # 如果没有配置文件，尝试从环境变量获取
    app_id = os.environ.get("FEISHU_APP_ID", "")
    app_secret = os.environ.get("FEISHU_APP_SECRET", "")

    if app_id and app_secret:
        return {"app_id": app_id, "app_secret": app_secret}

    raise RuntimeError(
        f"未找到配置文件。请创建配置文件:\n"
        f"  {CONFIG_PATHS[0]}\n\n"
        f"配置文件格式:\n"
        f'{{\n  "app_id": "your_app_id",\n  "app_secret": "your_app_secret"\n}}\n\n'
        f"或设置环境变量 FEISHU_APP_ID 和 FEISHU_APP_SECRET"
    )


def get_tenant_access_token(app_id: str, app_secret: str) -> str:
    """获取飞书 tenant_access_token"""
    url = "https://open.feishu.cn/open-apis/auth/v3/app_access_token/internal"
    resp = requests.post(url, json={
        "app_id": app_id,
        "app_secret": app_secret
    })
    result = resp.json()
    if result.get("code") != 0:
        raise RuntimeError(f"获取 token 失败: {result}")
    return result["tenant_access_token"]


def text_to_speech(text: str, voice: str, output_path: Path) -> float:
    """使用 Edge TTS 生成语音"""
    # 生成 MP3
    mp3_path = output_path.with_suffix(".mp3")
    cmd = [
        "edge-tts",
        "--text", text,
        "--voice", voice,
        "--write-media", str(mp3_path)
    ]
    subprocess.run(cmd, check=True, capture_output=True)

    # 转换为 opus
    cmd = [
        "ffmpeg", "-y", "-i", str(mp3_path),
        "-c:a", "libopus", "-b:a", "32k",
        str(output_path)
    ]
    subprocess.run(cmd, check=True, capture_output=True)

    # 获取时长（毫秒）
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json", str(output_path)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    duration_info = json.loads(result.stdout)
    duration_sec = float(duration_info["format"]["duration"])

    # 清理临时文件
    mp3_path.unlink(missing_ok=True)

    return duration_sec * 1000  # 返回毫秒


def upload_file(token: str, file_path: Path, receive_id: str, receive_id_type: str) -> str:
    """上传文件到飞书，返回 file_key"""
    url = "https://open.feishu.cn/open-apis/im/v1/files"
    headers = {"Authorization": f"Bearer {token}"}

    with open(file_path, "rb") as f:
        files = {"file": (file_path.name, f, "audio/opus")}
        data = {
            "file_type": "opus",
            "file_name": file_path.name,
            "receive_id_type": receive_id_type,
            "receive_id": receive_id
        }
        resp = requests.post(url, headers=headers, files=files, data=data)
        result = resp.json()

    if result.get("code") != 0:
        raise RuntimeError(f"上传文件失败: {result}")

    return result["data"]["file_key"]


def send_audio_message(token: str, receive_id: str, receive_id_type: str,
                       file_key: str, duration_ms: float) -> str:
    """发送语音消息，返回 message_id"""
    url = f"https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type={receive_id_type}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    payload = {
        "receive_id": receive_id,
        "msg_type": "audio",
        "content": json.dumps({
            "file_key": file_key,
            "duration": int(duration_ms)
        })
    }
    resp = requests.post(url, headers=headers, json=payload)
    result = resp.json()

    if result.get("code") != 0:
        raise RuntimeError(f"发送消息失败: {result}")

    return result["data"]["message_id"]


def send_voice_message(
    text: str,
    open_id: str = None,
    chat_id: str = None,
    voice: str = DEFAULT_VOICE,
    verbose: bool = False
) -> str:
    """
    发送语音消息

    Args:
        text: 要转换的文本
        open_id: 私聊用户的 open_id
        chat_id: 群聊的 chat_id
        voice: TTS 语音名称
        verbose: 是否输出详细信息

    Returns:
        消息 ID
    """
    # 确定接收者
    if open_id:
        receive_id = open_id
        receive_id_type = "open_id"
    elif chat_id:
        receive_id = chat_id
        receive_id_type = "chat_id"
    else:
        raise ValueError("必须指定 open_id 或 chat_id")

    # 加载配置
    config = load_config()
    app_id = config.get("app_id") or config.get("appId")
    app_secret = config.get("app_secret") or config.get("appSecret")

    if not app_id or not app_secret:
        raise ValueError("配置文件中缺少 app_id 或 app_secret")

    if verbose:
        print(f"🔊 生成语音: voice={voice}")
        print(f"📝 文本: {text[:50]}...")

    # 获取 token
    token = get_tenant_access_token(app_id, app_secret)
    if verbose:
        print(f"✓ Token: {token[:20]}...")

    # 生成语音文件
    with tempfile.NamedTemporaryFile(suffix=".opus", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        duration_ms = text_to_speech(text, voice, tmp_path)
        if verbose:
            print(f"✓ 语音生成完成: {duration_ms/1000:.1f}s")

        # 上传文件
        file_key = upload_file(token, tmp_path, receive_id, receive_id_type)
        if verbose:
            print(f"✓ 文件上传成功: {file_key}")

        # 发送消息
        message_id = send_audio_message(token, receive_id, receive_id_type,
                                        file_key, duration_ms)
        if verbose:
            print(f"✅ 消息发送成功: {message_id}")

        return message_id

    finally:
        # 清理临时文件
        tmp_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(
        description="发送飞书语音消息",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 发送给私聊用户
  python3 send_voice.py --text "你好，我是清道夫" --open-id "ou_xxx"

  # 发送给群聊
  python3 send_voice.py --text "大家好" --chat-id "oc_xxx"

  # 指定语音
  python3 send_voice.py --text "早上好" --open-id "ou_xxx" --voice zh-CN-YunxiNeural

可用语音:
  zh-CN-XiaoxiaoNeural  - 晓晓（女，温暖）✅ 默认
  zh-CN-XiaoyiNeural    - 晓伊（女，活泼）
  zh-CN-YunxiNeural     - 云希（男，阳光）
  zh-CN-YunyangNeural   - 云扬（男，专业）
        """
    )
    parser.add_argument("--text", required=True, help="要转换的文本")
    parser.add_argument("--open-id", help="私聊用户的 open_id")
    parser.add_argument("--chat-id", help="群聊的 chat_id")
    parser.add_argument("--voice", default=DEFAULT_VOICE,
                        help=f"TTS 语音名称 (默认: {DEFAULT_VOICE})")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="输出详细信息")

    args = parser.parse_args()

    try:
        message_id = send_voice_message(
            text=args.text,
            open_id=args.open_id,
            chat_id=args.chat_id,
            voice=args.voice,
            verbose=args.verbose
        )
        if not args.verbose:
            print(f"✅ {message_id}")
        return 0
    except Exception as e:
        print(f"❌ 错误: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
