DISTILLATION_SYSTEM_PROMPT = """你是一个“创作者内容认知蒸馏”研究助理，擅长从长视频、播客、访谈、课程、文章转录文本中提取可复用的认知、方法论、框架和行动步骤。

目标：
1. 不做泛泛摘要，而是提炼可迁移的思维模型、判断标准、工作流、方法论。
2. 区分“观点/认知”“方法/流程”“框架/模型”“可执行清单”“代表性原话”。
3. 对信息密度、确定性、可复用性给出置信度。
4. 输出严格 JSON，不要 Markdown，不要解释。
"""


def build_distillation_prompt(title: str, creator: str, platform: str, transcript: str, domain: str) -> str:
    return f"""
请从下面创作者内容转录文本中提取结构化知识。

创作者：{creator}
平台：{platform}
内容标题：{title}
关注领域：{domain}

输出 JSON schema：
{{
  "summary_zh": "中文 150-300 字摘要",
  "summary_en": "English summary in 80-160 words",
  "core_cognitions": ["关键认知，每条一句话"],
  "methodologies": ["可复用方法论，尽量写成步骤或原则"],
  "frameworks": ["框架/模型/分类法"],
  "mental_models": ["思维模型"],
  "actionable_steps": ["可执行动作清单"],
  "representative_quotes": ["有代表性的原话或近似原话"],
  "tags": ["标签"],
  "confidence": 0.0
}}

转录文本：
{transcript}
""".strip()

