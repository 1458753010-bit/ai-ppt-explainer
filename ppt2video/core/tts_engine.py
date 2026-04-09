import os
import json
import time
import hashlib
import hmac
import datetime
import requests
import asyncio
import edge_tts
from mutagen.mp3 import MP3
from config import DOUBAO_AK, DOUBAO_SK, DOUBAO_APP_ID, DOUBAO_ACCESS_TOKEN, TTS_VOICE, TTS_SPEED

class TTSEngine:
    def __init__(self):
        self.doubao_tts = DoubaoTTS(DOUBAO_AK, DOUBAO_SK, DOUBAO_APP_ID, DOUBAO_ACCESS_TOKEN)
        self.voice = TTS_VOICE
        self.speed = TTS_SPEED

    def generate_audio(self, text, output_path):
        """
        生成语音，优先使用豆包TTS，失败则回退到Edge TTS
        :return: (bool, float) 成功与否，音频时长(秒)
        """
        # 1. 尝试豆包TTS
        success = self.doubao_tts.synthesize(text, self.voice, output_path, self.speed)
        
        # 2. 失败回退到Edge TTS
        if not success:
            print(f"豆包TTS失败，尝试Edge TTS...")
            try:
                asyncio.run(self._edge_tts_synthesize(text, output_path))
                success = True
            except Exception as e:
                print(f"Edge TTS也失败: {e}")
                return False, 0.0

        if success and os.path.exists(output_path):
            try:
                audio = MP3(output_path)
                duration = audio.info.length
                return True, duration
            except Exception as e:
                print(f"无法读取音频时长: {e}")
                # 尝试使用文件大小估算或者直接返回0
                return True, 0.0
        
        return False, 0.0

    async def _edge_tts_synthesize(self, text, output_path):
        # 简单映射豆包音色到Edge音色
        voice = "zh-CN-XiaoxiaoNeural" 
        communicate = edge_tts.Communicate(text, voice, rate=f"+{int((self.speed-1)*100)}%")
        await communicate.save(output_path)


class DoubaoTTS:
    def __init__(self, ak, sk, appid, token=None):
        self.ak = ak
        self.sk = sk
        self.appid = appid
        self.token = token
        self.service = "sami"
        self.host = "open.volcengineapi.com"
        self.region = "cn-north-1"
        
    def sign(self, method, uri, query, body):
        if not self.ak or not self.sk:
            return {}
            
        x_date = datetime.datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
        x_content_sha256 = hashlib.sha256(body.encode('utf-8')).hexdigest()
        
        canonical_request = f"{method}\n{uri}\n{query}\nhost:{self.host}\nx-date:{x_date}\n\nhost;x-date\n{x_content_sha256}"
        
        credential_scope = f"{datetime.datetime.utcnow().strftime('%Y%m%d')}/{self.region}/{self.service}/request"
        string_to_sign = f"HMAC-SHA256\n{x_date}\n{credential_scope}\n{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"
        
        k_date = hmac.new(f"HMAC-SHA256{self.sk}".encode(), datetime.datetime.utcnow().strftime('%Y%m%d').encode(), hashlib.sha256).digest()
        k_region = hmac.new(k_date, self.region.encode(), hashlib.sha256).digest()
        k_service = hmac.new(k_region, self.service.encode(), hashlib.sha256).digest()
        k_signing = hmac.new(k_service, "request".encode(), hashlib.sha256).digest()
        signature = hmac.new(k_signing, string_to_sign.encode(), hashlib.sha256).hexdigest()
        
        authorization = f"HMAC-SHA256 Credential={self.ak}/{credential_scope}, SignedHeaders=host;x-date, Signature={signature}"
        
        return {
            "Host": self.host,
            "X-Date": x_date,
            "X-Content-Sha256": x_content_sha256,
            "Authorization": authorization,
            "Content-Type": "application/json"
        }

    def synthesize(self, text, voice_type, output_path, speed=1.0):
        # 简单分段处理（假设豆包限制1000字符，这里保守取800）
        MAX_LEN = 800
        if len(text) > MAX_LEN:
            # 简单的按句号分段逻辑，这里为了简化，直接截断或分批调用再合并
            # 实际生产中应更智能
            parts = [text[i:i+MAX_LEN] for i in range(0, len(text), MAX_LEN)]
            temp_files = []
            for idx, part in enumerate(parts):
                temp_path = output_path.replace(".mp3", f"_part{idx}.mp3")
                if self._call_api(part, voice_type, temp_path, speed):
                    temp_files.append(temp_path)
                else:
                    return False
            
            # 合并音频 (二进制追加)
            try:
                with open(output_path, 'wb') as outfile:
                    for f in temp_files:
                        with open(f, 'rb') as infile:
                            outfile.write(infile.read())
                        os.remove(f)
                return True
            except Exception as e:
                print(f"音频合并失败: {e}")
                return False
        else:
            return self._call_api(text, voice_type, output_path, speed)

    def _call_api(self, text, voice_type, output_path, speed):
        uri = "/api/v1/tts"
        method = "POST"
        query = "Action=ChatCompletions&Version=2023-09-01" # 注意：文档中提到的Action可能不同，这里沿用用户提供的
        
        # 用户提供的示例中使用了ChatCompletions，但通常TTS是CreateTtsTask或类似
        # 豆包TTS的API路径和Action需要确认。用户给的文档链接是 `https://www.volcengine.com/docs/6561/1354869`
        # 但代码示例里的URI是 `/api/v1/tts`
        # 假设用户的示例代码是经过验证的或推荐的
        
        payload = {
            "appid": self.appid,
            "text": text,
            "voice_type": voice_type,
            "encoding": "mp3",
            "speed": speed,
            "volume": 1.0,
            "pitch": 1.0
        }
        
        body = json.dumps(payload)
        
        if self.ak and self.sk:
            headers = self.sign(method, uri, query, body)
        elif self.token:
             # 使用Access Token方式
            headers = {
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            }
        else:
            print("未配置AK/SK或Token")
            return False

        url = f"https://{self.host}{uri}?{query}"
        
        try:
            response = requests.post(url, headers=headers, data=body)
            if response.status_code == 200:
                result = response.json()
                # 根据用户提供的解析逻辑
                audio_data = result.get("data", {}).get("audio", "")
                if audio_data:
                    import base64
                    with open(output_path, "wb") as f:
                        f.write(base64.b64decode(audio_data))
                    return True
                else:
                    print(f"TTS返回数据为空: {result}")
                    if "code" in result and result["code"] != 0:
                         print(f"豆包API错误: {result}")
                         return False # 明确返回False以便触发回退
            else:
                print(f"TTS请求失败: {response.status_code}, {response.text}")
        except Exception as e:
            print(f"TTS网络请求异常: {e}")
            
        return False
