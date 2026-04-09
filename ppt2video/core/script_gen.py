import json
import openai
from config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL

class ScriptGenerator:
    def __init__(self):
        self.client = openai.OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL
        )

    def generate_script(self, slides_content):
        """
        根据PPT内容生成演讲稿
        :param slides_content: list of dict, [{'page': 1, 'title': '...', 'content': '...'}]
        :return: list of dict, [{'page': 1, 'script': '...', 'duration': 30}]
        """
        
        # 构建提示词
        prompt = self._build_prompt(slides_content)
        
        try:
            response = self.client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个专业的PPT演讲者，擅长将幻灯片内容转化为生动、通俗易懂的口语化演讲稿。"},
                    {"role": "user", "content": prompt}
                ],
                stream=False
            )
            
            content = response.choices[0].message.content
            # 解析返回的内容
            return self._parse_response(content, len(slides_content))
            
        except Exception as e:
            print(f"演讲稿生成失败: {e}")
            return []

    def _build_prompt(self, slides_content):
        slides_text = ""
        for slide in slides_content:
            slides_text += f"第{slide['page']}页:\n标题: {slide['title']}\n内容: {slide['content']}\n\n"
            
        return f"""
请根据以下PPT内容，生成一份总时长约10分钟的演讲稿。
要求：
1. 口语化，自然流畅，像真人在演讲。
2. 对专业概念进行适当扩展解释，不要照读PPT文字。
3. 每一页的演讲稿要与PPT内容对应。
4. 请以JSON格式返回，不要包含Markdown代码块标记（如```json），格式如下：
[
  {{
    "page": 1,
    "script": "这里是第1页的演讲稿...",
    "estimated_seconds": 60
  }},
  ...
]

PPT内容如下：
{slides_text}
"""

    def _parse_response(self, content, expected_pages):
        # 尝试清理可能的Markdown代码块标记
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
            
        try:
            scripts = json.loads(content)
            # 简单的校验
            if isinstance(scripts, list):
                return scripts
            else:
                print("API返回格式错误，非列表")
                return []
        except json.JSONDecodeError:
            print(f"JSON解析失败，原始返回内容: {content[:100]}...")
            return []
