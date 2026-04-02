"""
大模型认知决策模块 - 真实实现
基于论文: TidyBot: Personalized Robot Assistance with Large Language Models

实现:
- 真实调用 Ollama 本地 LLM（qwen2.5 / llama3.2）
- Few-shot 偏好总结 (Summarization): 具体示例 -> 通用规则
- 多模态决策融合: 场景描述 + 规则 -> JSON 控制指令
- 流式输出支持（SSE）
"""

import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import requests

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

AVAILABLE_LOCATIONS = ['CounterTop', 'DiningTable', 'Sink', 'Cabinet', 'Shelf', 'StoveBurner', 'Microwave', 'Fridge']

# TidyBot Few-shot 示例模板
FEW_SHOT_SUMMARIZE_TEMPLATE = """你是一个智能家居机器人的认知大脑，基于 TidyBot 的偏好归纳思想。

用户给出了以下具体物品放置偏好示例：
{preferences}

【重要】当前场景可用的放置位置（只能从这些位置中选择，不能输出列表外位置）：
{locations}

你的任务：
1. 从具体示例中归纳出稳定、可泛化的类别规则；
2. 每条规则只描述一个清晰类别，不要把互相冲突的物品混在同一类；
3. keywords 应该是后续识别该类别时最有帮助的关键词；
4. target_location 必须严格逐字从可用位置列表中拷贝；
5. 如果示例不足，不要编造太多规则，只保留高置信度规则；
6. summary 只用一句话概括用户偏好风格。

以 JSON 格式输出：
{{
    "summary": "一句话总结用户偏好风格",
    "rules": [
        {{
            "category": "物品类别（通用名词）",
            "keywords": ["关键词1", "关键词2"],
            "target_location": "目标位置（必须逐字来自可用位置列表）",
            "action_type": "pick_and_place",
            "reasoning": "为什么这个类别应放在该位置"
        }}
    ]
}}

只输出 JSON，不要输出解释、前后缀、Markdown 代码块。"""

FEW_SHOT_DECIDE_TEMPLATE = """你是一个智能家居机器人控制大脑，负责把用户偏好规则转成逐物体的放置决策。

当前场景：{scene_description}
检测到的待整理物品：{objects}

【重要】当前场景可用的放置位置（只能从这些位置中选择，不能输出其他名字，必须逐字拷贝）：
{locations}

【重要】这些位置名可能不是通用类别，而是运行时动态生成的“实例级英文空间语义标签”。
例如：
- left CounterTop
- right CounterTop
- front CounterTop
- CounterTop near sink
- CounterTop near stove
- Cabinet #2

理解原则：
1. 这些标签描述的是当前场景里真实存在的具体放置实例；
2. 你必须把它们当成可执行目标，而不是再翻译成你自创的新地点名；
3. 如果一个标签带有 near sink / near stove / left / right / front / back，说明它包含空间语义，应该结合物品用途理解；
4. 你必须严格逐字复制候选列表中的原文，不能改写大小写，不能自行造词。

已学习的用户偏好规则：
{rules}

请严格遵守以下要求：
1. 必须对输入中的每一个物品各输出一条 command，不能遗漏，不能合并；
2. item 字段必须与输入物品名称完全一致，不能改写、不能翻译、不能补充描述；
3. 先判断该物品属于哪个 item_category，再匹配最合适的规则；
4. matched_rule 要写清楚命中的类别规则；
5. why_not_other_locations 要简短说明为什么不是其他位置，例如“不是清洁用品，因此不放 CounterTop near sink”；
6. target_location 必须严格从可用位置列表中逐字拷贝；
7. 不允许输出任何不在当前场景中的跨场景位置，例如茶几、沙发、电视柜、床头柜、书桌、梳妆台等；
8. 不要把地板当作正常整理目标，除非用户偏好中明确要求放地板；
9. 如果没有完全匹配的规则，也要根据最接近的类别给出一个保守决策，但仍然只能从当前可用位置中选；
10. confidence 取值范围 0 到 1；
11. action 固定输出 move，action_primitive 固定输出 pick_and_place；
12. 只输出一个合法 JSON 对象，不要输出任何解释性文字。

输出 JSON 格式如下：
{{
    "reasoning": "先总述本轮如何按类别逐物体决策",
    "commands": [
        {{
            "action": "move",
            "item": "必须与输入物品名称完全一致",
            "item_category": "物品类别",
            "matched_rule": "命中的规则描述",
            "why_not_other_locations": "为什么不是其他位置",
            "confidence": 0.92,
            "target_location": "必须逐字来自可用位置列表",
            "action_primitive": "pick_and_place"
        }}
    ]
}}

自检后再输出：
- commands 数量必须等于输入物品数量；
- 每个 item 都必须唯一对应一个输入物品；
- 每个 target_location 都必须是可用位置列表中的原文；
- 不允许出现当前场景之外的位置名；
- 若可用位置列表中包含地板，也不要默认选择它；
- 只输出 JSON。"""


class LLMCognitiveEngine:
    """大模型认知决策引擎 - TidyBot思路真实实现"""

    def __init__(self):
        self.provider = os.getenv('LLM_PROVIDER', 'zhipu').lower()  # zhipu | openrouter | huggingface | ollama
        self.model = os.getenv('LLM_MODEL', 'glm-4-flash')
        self.base_url = os.getenv('LLM_BASE_URL', 'https://open.bigmodel.cn/api/paas/v4')
        self.api_key = os.getenv('LLM_API_KEY', '')

        # 智谱 BigModel 云端推理配置
        self.zhipu_api_key = os.getenv('ZHIPU_API_KEY', self.api_key)
        self.zhipu_model = os.getenv('ZHIPU_MODEL', 'glm-4-flash')
        self.zhipu_endpoint = os.getenv('ZHIPU_ENDPOINT', 'https://open.bigmodel.cn/api/paas/v4/chat/completions')

        # OpenRouter 云端推理配置（备用）
        self.or_api_key = os.getenv('OPENROUTER_API_KEY', self.api_key)
        self.or_model = os.getenv('OPENROUTER_MODEL', 'arcee-ai/trinity-large-preview:free')
        self.or_endpoint = os.getenv('OPENROUTER_ENDPOINT', 'https://openrouter.ai/api/v1/chat/completions')
        self.or_site_url = os.getenv('OPENROUTER_SITE_URL', 'http://localhost:5000')
        self.or_site_name = os.getenv('OPENROUTER_SITE_NAME', 'semantic_comm_system')

        # HuggingFace 云端推理配置（免费额度）
        self.hf_token = os.getenv('HF_API_TOKEN', '')
        self.hf_model = os.getenv('HF_MODEL', 'HuggingFaceTB/SmolLM2-1.7B-Instruct')
        self.hf_endpoint = os.getenv('HF_INFERENCE_ENDPOINT', f'https://api-inference.huggingface.co/models/{self.hf_model}')

        self.client: Optional[Any] = None
        self.summarized_rules: List[Dict[str, Any]] = []
        self.decision_log: List[Dict[str, Any]] = []
        self._llm_available = False
        self.last_error = ''
        self._init_client()

    def _refresh_runtime_config(self):
        """每次调用前从环境变量刷新关键配置，避免进程长期持有旧 key。"""
        self.provider = os.getenv('LLM_PROVIDER', self.provider or 'zhipu').lower()
        self.model = os.getenv('LLM_MODEL', self.model or 'glm-4-flash')
        self.base_url = os.getenv('LLM_BASE_URL', self.base_url or 'https://open.bigmodel.cn/api/paas/v4')
        self.api_key = os.getenv('LLM_API_KEY', self.api_key or '')

        self.zhipu_api_key = os.getenv('ZHIPU_API_KEY', self.api_key or self.zhipu_api_key or '')
        self.zhipu_model = os.getenv('ZHIPU_MODEL', self.zhipu_model or 'glm-4-flash')
        self.zhipu_endpoint = os.getenv('ZHIPU_ENDPOINT', self.zhipu_endpoint or 'https://open.bigmodel.cn/api/paas/v4/chat/completions')

        self.or_api_key = os.getenv('OPENROUTER_API_KEY', self.api_key or self.or_api_key or '')
        self.or_model = os.getenv('OPENROUTER_MODEL', self.or_model or 'arcee-ai/trinity-large-preview:free')
        self.or_endpoint = os.getenv('OPENROUTER_ENDPOINT', self.or_endpoint or 'https://openrouter.ai/api/v1/chat/completions')
        self.or_site_url = os.getenv('OPENROUTER_SITE_URL', self.or_site_url or 'http://localhost:5000')
        self.or_site_name = os.getenv('OPENROUTER_SITE_NAME', self.or_site_name or 'semantic_comm_system')

        self.hf_token = os.getenv('HF_API_TOKEN', self.hf_token or '')
        self.hf_model = os.getenv('HF_MODEL', self.hf_model or 'HuggingFaceTB/SmolLM2-1.7B-Instruct')
        self.hf_endpoint = os.getenv('HF_INFERENCE_ENDPOINT', f'https://api-inference.huggingface.co/models/{self.hf_model}')

    def _mask_secret(self, value: str) -> Optional[str]:
        """把 API Key 脱敏，只保留头尾几位"""
        text = str(value or '').strip()
        if not text:
            return None
        if len(text) <= 10:
            return text[:2] + '***'
        return text[:6] + '...' + text[-4:]

    def _active_key_masked(self) -> Optional[str]:
        if self.provider == 'zhipu':
            return self._mask_secret(self.zhipu_api_key)
        if self.provider == 'openrouter':
            return self._mask_secret(self.or_api_key)
        if self.provider == 'huggingface':
            return self._mask_secret(self.hf_token)
        return self._mask_secret(self.api_key)

    def _init_client(self):
        """初始化 LLM 客户端（支持 Zhipu / OpenRouter / Ollama / HuggingFace）"""
        self._refresh_runtime_config()

        if self.provider == 'zhipu':
            if not self.zhipu_api_key:
                print('[LLM] 未配置 ZHIPU_API_KEY，无法使用智谱云端模型')
                self.client = None
                self._llm_available = False
                return
            self.client = 'zhipu'
            self.model = self.zhipu_model
            self._llm_available = True
            print(f'[LLM] 使用智谱 BigModel 云端模型: {self.zhipu_model}')
            return

        if self.provider == 'openrouter':
            if not self.or_api_key:
                print('[LLM] 未配置 OPENROUTER_API_KEY，无法使用 OpenRouter 云端模型')
                self.client = None
                self._llm_available = False
                return
            self.client = 'openrouter'
            self.model = self.or_model
            self._llm_available = True
            print(f'[LLM] 使用 OpenRouter 云端模型: {self.or_model}')
            return

        if self.provider == 'huggingface':
            if not self.hf_token:
                print('[LLM] 未配置 HF_API_TOKEN，无法使用 HuggingFace 云端模型')
                self.client = None
                self._llm_available = False
                return
            self.client = 'huggingface'
            self.model = self.hf_model
            self._llm_available = True
            print(f'[LLM] 使用 HuggingFace 云端模型: {self.hf_model}')
            return

        if OpenAI is None:
            return
        try:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
            models = self.client.models.list()
            available = [m.id for m in models.data]
            print(f'[LLM] Ollama 连接成功，可用模型: {available}')
            preferred = ['qwen2.5:7b-instruct', 'qwen2.5:1.5b', 'llama3.2:1b',
                         'llama3.2:3b', 'qwen2.5:3b', 'gemma2:2b']
            for m in preferred:
                if m in available:
                    self.model = m
                    break
            else:
                if available:
                    self.model = available[0]
            print(f'[LLM] 使用模型: {self.model}')
            self._llm_available = True
        except Exception as e:
            print(f'[LLM] Ollama 未运行或无法连接: {e}，将使用本地规则回退')
            self.client = None
            self._llm_available = False

    def _call_llm(self, prompt: str, system: str = '你是一个机器人控制大脑，只输出JSON。',
                  temperature: float = 0.3) -> Optional[str]:
        """调用 LLM，返回原始文本（OpenRouter / Ollama / HuggingFace）"""
        self._refresh_runtime_config()
        if self.provider in ('zhipu', 'openrouter', 'huggingface'):
            self._init_client()
        if not self._llm_available:
            return None

        # 智谱 BigModel 云端推理
        if self.provider == 'zhipu':
            try:
                headers = {
                    'Authorization': f'Bearer {self.zhipu_api_key}',
                    'Content-Type': 'application/json',
                }
                payload = {
                    'model': self.zhipu_model,
                    'messages': [
                        {'role': 'system', 'content': system},
                        {'role': 'user', 'content': prompt},
                    ],
                    'temperature': temperature,
                    'max_tokens': int(os.getenv('ZHIPU_MAX_TOKENS', '1000')),
                }
                resp = requests.post(self.zhipu_endpoint, headers=headers, json=payload, timeout=90)
                if resp.status_code >= 400:
                    self.last_error = f'Zhipu {resp.status_code}: {resp.text[:180]}'
                    print(f'[LLM] 智谱调用失败: {resp.status_code} {resp.text[:200]}')
                    return None
                data = resp.json()
                choices = data.get('choices', []) if isinstance(data, dict) else []
                content = None
                if choices and isinstance(choices[0], dict):
                    msg = choices[0].get('message', {}) or {}
                    content = msg.get('content')
                if not isinstance(content, str) or not content.strip():
                    self.last_error = f'Zhipu 空响应: {str(data)[:180]}'
                    return None
                self.last_error = ''
                return content.strip()
            except Exception as e:
                self.last_error = f'Zhipu 异常: {e}'
                print(f'[LLM] 智谱调用异常: {e}')
                return None

        # OpenRouter 云端推理
        if self.provider == 'openrouter':
            try:
                headers = {
                    'Authorization': f'Bearer {self.or_api_key}',
                    'Content-Type': 'application/json',
                    'HTTP-Referer': self.or_site_url,
                    'X-Title': self.or_site_name,
                }
                messages = [
                    {'role': 'system', 'content': system},
                    {'role': 'user', 'content': prompt},
                ]
                payload = {
                    'model': self.or_model,
                    'messages': messages,
                    'temperature': temperature,
                    'max_tokens': int(os.getenv('OPENROUTER_MAX_TOKENS', '1000')),
                }

                resp = None
                for i in range(2):
                    resp = requests.post(self.or_endpoint, headers=headers, json=payload, timeout=90)
                    if resp.status_code == 429 and i == 0:
                        time.sleep(1.2)
                        continue
                    break

                # 部分免费模型不支持 system/developer 指令，自动降级重试
                if resp.status_code == 400 and 'Developer instruction is not enabled' in resp.text:
                    payload['messages'] = [{'role': 'user', 'content': f'{system}\n\n{prompt}'}]
                    resp = requests.post(self.or_endpoint, headers=headers, json=payload, timeout=90)

                if resp.status_code >= 400:
                    self.last_error = f'OpenRouter {resp.status_code}: {resp.text[:180]}'
                    print(f'[LLM] OpenRouter 调用失败: {resp.status_code} {resp.text[:200]}')
                    return None
                data = resp.json()
                content = None
                try:
                    choices = data.get('choices', []) if isinstance(data, dict) else []
                    if choices and isinstance(choices[0], dict):
                        msg = choices[0].get('message', {}) or {}
                        content = msg.get('content')
                        if isinstance(content, list):
                            content = ''.join([(c.get('text', '') if isinstance(c, dict) else str(c)) for c in content])
                        if content is None:
                            content = choices[0].get('text')
                except Exception:
                    content = None

                if not isinstance(content, str) or not content.strip():
                    # 某些免费推理模型会只返回 reasoning，不返回 content；改用更直接提示再重试一次
                    retry_payload = {
                        'model': self.or_model,
                        'messages': [{'role': 'user', 'content': f'{prompt}\n\n只输出合法JSON，不要解释。'}],
                        'temperature': 0.0,
                        'max_tokens': int(os.getenv('OPENROUTER_RETRY_MAX_TOKENS', '900')),
                    }
                    retry_resp = requests.post(self.or_endpoint, headers=headers, json=retry_payload, timeout=90)
                    if retry_resp.status_code < 400:
                        retry_data = retry_resp.json()
                        retry_choices = retry_data.get('choices', []) if isinstance(retry_data, dict) else []
                        if retry_choices and isinstance(retry_choices[0], dict):
                            retry_msg = retry_choices[0].get('message', {}) or {}
                            retry_content = retry_msg.get('content')
                            if isinstance(retry_content, list):
                                retry_content = ''.join([(c.get('text', '') if isinstance(c, dict) else str(c)) for c in retry_content])
                            if isinstance(retry_content, str) and retry_content.strip():
                                self.last_error = ''
                                return retry_content.strip()

                    self.last_error = f'OpenRouter 空响应: {str(data)[:180]}'
                    return None

                self.last_error = ''
                return content.strip()
            except Exception as e:
                self.last_error = f'OpenRouter 异常: {e}'
                print(f'[LLM] OpenRouter 调用异常: {e}')
                return None

        # HuggingFace 云端推理
        if self.provider == 'huggingface':
            try:
                headers = {
                    'Authorization': f'Bearer {self.hf_token}',
                    'Content-Type': 'application/json',
                }
                payload = {
                    'inputs': f'{system}\n\n{prompt}',
                    'parameters': {
                        'temperature': temperature,
                        'max_new_tokens': 900,
                        'return_full_text': False,
                    },
                    'options': {
                        'wait_for_model': True,
                        'use_cache': False,
                    },
                }
                resp = requests.post(self.hf_endpoint, headers=headers, json=payload, timeout=90)
                if resp.status_code >= 400:
                    print(f'[LLM] HuggingFace 调用失败: {resp.status_code} {resp.text[:200]}')
                    return None

                data = resp.json()
                # 兼容不同返回格式
                if isinstance(data, list) and data and isinstance(data[0], dict):
                    txt = data[0].get('generated_text') or data[0].get('summary_text')
                    return txt.strip() if isinstance(txt, str) else None
                if isinstance(data, dict):
                    txt = data.get('generated_text') or data.get('text')
                    return txt.strip() if isinstance(txt, str) else None
                return None
            except Exception as e:
                print(f'[LLM] HuggingFace 调用异常: {e}')
                return None

        # Ollama 本地
        if not self.client:
            return None
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': system},
                    {'role': 'user', 'content': prompt},
                ],
                temperature=temperature,
                timeout=30,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            print(f'[LLM] 调用失败: {e}')
            self._llm_available = False
            return None

    def _parse_json(self, text: str) -> Optional[dict]:
        """从 LLM 输出中提取 JSON"""
        if not text:
            return None
        text = text.strip()
        if '```' in text:
            lines = text.split('\n')
            lines = [l for l in lines if not l.strip().startswith('```')]
            text = '\n'.join(lines)
        start = text.find('{')
        end = text.rfind('}') + 1
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end])
            except Exception:
                return None
        return None

    def _normalize_text(self, value: str) -> str:
        return str(value or '').strip().replace('（', '(').replace('）', ')')

    def _is_floor_location(self, location: str) -> bool:
        text = self._normalize_text(location)
        return bool(text) and ('地板' in text or 'floor' in text.lower())

    def _filter_available_locations(self, available_locations: List[str] = None, allow_floor: bool = False) -> List[str]:
        locs = [self._normalize_text(loc) for loc in list(available_locations or AVAILABLE_LOCATIONS) if self._normalize_text(loc)]
        if allow_floor:
            return locs
        filtered = [loc for loc in locs if not self._is_floor_location(loc)]
        return filtered if filtered else locs

    def _contains_cross_scene_keyword(self, location: str, available_locations: List[str] = None) -> bool:
        raw = self._normalize_text(location)
        if not raw:
            return False
        locs = self._filter_available_locations(available_locations, allow_floor=True)
        if raw in locs:
            return False
        cross_scene_keywords = [
            '茶几', '沙发', '电视柜', '床头柜', '书桌', '梳妆台', '窗台', '书架', '抽屉',
            '床上', '衣柜', '角落', '客厅', '卧室', '书房', '茶几下', '茶几上', '沙发上',
        ]
        return any(keyword in raw for keyword in cross_scene_keywords)

    def _resolve_target_location(self, target_location: str, available_locations: List[str] = None, allow_floor: bool = False) -> dict:
        original_locs = [self._normalize_text(loc) for loc in list(available_locations or AVAILABLE_LOCATIONS) if self._normalize_text(loc)]
        locs = self._filter_available_locations(original_locs, allow_floor=allow_floor)
        raw_target = self._normalize_text(target_location)
        if not raw_target:
            return {
                'raw_target_location': target_location,
                'target_location': None,
                'location_valid': False,
                'location_resolution': 'empty',
                'candidate_locations': locs,
            }

        if self._contains_cross_scene_keyword(raw_target, original_locs):
            return {
                'raw_target_location': raw_target,
                'target_location': None,
                'location_valid': False,
                'location_resolution': 'cross_scene_rejected',
                'candidate_locations': locs,
            }

        if not allow_floor and self._is_floor_location(raw_target):
            return {
                'raw_target_location': raw_target,
                'target_location': None,
                'location_valid': False,
                'location_resolution': 'floor_rejected',
                'candidate_locations': locs,
            }

        if raw_target in locs:
            return {
                'raw_target_location': raw_target,
                'target_location': raw_target,
                'location_valid': True,
                'location_resolution': 'exact',
                'candidate_locations': locs,
            }

        compact_raw = raw_target.replace('台面', '').replace('旁', '').replace('边', '').replace('上', '').strip()
        for loc in locs:
            compact_loc = self._normalize_text(loc).replace('台面', '').replace('旁', '').replace('边', '').replace('上', '').strip()
            if compact_raw and compact_raw == compact_loc:
                return {
                    'raw_target_location': raw_target,
                    'target_location': loc,
                    'location_valid': True,
                    'location_resolution': 'normalized',
                    'candidate_locations': locs,
                }

        fuzzy_matches = [loc for loc in locs if raw_target in loc or loc in raw_target]
        if len(fuzzy_matches) == 1:
            return {
                'raw_target_location': raw_target,
                'target_location': fuzzy_matches[0],
                'location_valid': True,
                'location_resolution': 'fuzzy',
                'candidate_locations': locs,
            }

        return {
            'raw_target_location': raw_target,
            'target_location': None,
            'location_valid': False,
            'location_resolution': 'unresolved',
            'candidate_locations': locs,
        }

    def _validate_commands(self, commands: list, detected_objects: List[str] = None, available_locations: List[str] = None) -> list:
        """校验并规范化命令，尽量保证一物一决策且字段完整"""
        detected = list(detected_objects or [])
        safe_locations = self._filter_available_locations(available_locations)
        validated = []
        used_items = set()

        for cmd in commands or []:
            if not isinstance(cmd, dict):
                continue
            normalized = dict(cmd)

            raw_item = str(normalized.get('item') or '').strip()
            matched_item = raw_item if raw_item in detected else None
            if not matched_item and raw_item:
                matched_item = next((obj for obj in detected if raw_item in obj or obj in raw_item), None)
            if not matched_item:
                matched_item = next((obj for obj in detected if obj not in used_items), raw_item or None)
            normalized['item'] = matched_item
            if matched_item:
                used_items.add(matched_item)

            resolved = self._resolve_target_location(normalized.get('target_location'), safe_locations)
            normalized.update({
                'raw_target_location': resolved['raw_target_location'],
                'target_location': resolved['target_location'],
                'location_valid': resolved['location_valid'],
                'location_resolution': resolved['location_resolution'],
                'candidate_locations': resolved['candidate_locations'],
            })
            normalized['action'] = 'move'
            normalized['action_primitive'] = normalized.get('action_primitive') or 'pick_and_place'
            normalized['item_category'] = normalized.get('item_category') or '未明确类别'
            normalized['matched_rule'] = normalized.get('matched_rule') or f"{normalized['item_category']} -> {normalized.get('raw_target_location') or normalized.get('target_location') or '未指定位置'}"
            normalized['why_not_other_locations'] = normalized.get('why_not_other_locations') or '模型未提供该说明'
            try:
                normalized['confidence'] = float(normalized.get('confidence', 0.5))
            except Exception:
                normalized['confidence'] = 0.5
            normalized['confidence'] = max(0.0, min(1.0, normalized['confidence']))
            if not normalized['location_valid'] and safe_locations:
                fallback_target = self._pick_best_available_location([normalized.get('target_location') or ''], safe_locations)
                normalized['candidate_locations'] = list(safe_locations)
                normalized['why_not_other_locations'] = (
                    f"{normalized.get('why_not_other_locations') or '模型未提供该说明'}；"
                    f"原位置因{normalized['location_resolution']}被拦截，已限制为当前场景安全位置"
                )
                if fallback_target:
                    normalized['raw_target_location'] = normalized.get('raw_target_location') or normalized.get('target_location')
                    normalized['target_location'] = fallback_target
                    normalized['location_valid'] = True
                    normalized['location_resolution'] = 'safe_fallback'
                    normalized['confidence'] = min(normalized['confidence'], 0.45)
            validated.append(normalized)

        missing_items = [obj for obj in detected if obj not in used_items]
        for obj in missing_items:
            validated.append({
                'action': 'move',
                'item': obj,
                'item_category': '未明确类别',
                'matched_rule': '模型遗漏该物体，后处理自动补齐',
                'why_not_other_locations': 'LLM 未返回该物体的决策结果，已限制为当前场景安全位置',
                'confidence': 0.2,
                'raw_target_location': None,
                'target_location': self._pick_best_available_location([], safe_locations),
                'location_valid': bool(safe_locations),
                'location_resolution': 'missing_safe_fallback' if safe_locations else 'missing',
                'candidate_locations': list(safe_locations),
                'action_primitive': 'pick_and_place',
            })
        return validated


    def _pick_best_available_location(self, preferred_candidates: List[str], available_locations: List[str]) -> Optional[str]:
        locs = self._filter_available_locations(available_locations)
        for candidate in preferred_candidates:
            resolved = self._resolve_target_location(candidate, locs)
            if resolved.get('location_valid') and resolved.get('target_location'):
                return resolved['target_location']
        return locs[0] if locs else None

    def _pick_location_by_keywords(self, available_locations: List[str], keyword_groups: List[List[str]]) -> Optional[str]:
        locs = self._filter_available_locations(available_locations)
        ranked = []
        for loc in locs:
            lower = loc.lower()
            score = 0
            for idx, keywords in enumerate(keyword_groups):
                if any(keyword in lower for keyword in keywords):
                    score = max(score, len(keyword_groups) - idx)
            if score > 0:
                ranked.append((score, loc))
        ranked.sort(key=lambda item: (-item[0], item[1]))
        return ranked[0][1] if ranked else (locs[0] if locs else None)

    def _guess_fallback_category_and_location(self, obj_name: str, available_locations: List[str]) -> Tuple[str, Optional[str], str]:
        name = str(obj_name or '').lower()
        locs = self._filter_available_locations(available_locations)
        category_candidates = [
            ('食材', ['apple', 'tomato', 'lettuce', 'banana', 'orange', 'egg', 'bread', 'potato', 'onion'], [['countertop', 'counter top', 'sink', 'fridge'], ['cabinet', 'drawer']]),
            ('餐具', ['mug', 'cup', 'bowl', 'plate', 'spoon', 'ladle', 'fork', 'knife', 'butterknife'], [['countertop', 'counter top', 'table'], ['cabinet', 'drawer']]),
            ('炊具', ['pot', 'pan', 'kettle'], [['stove', 'burner', 'countertop'], ['cabinet']]),
            ('调料', ['salt', 'pepper', 'saltshaker', 'peppershaker', 'bottle'], [['cabinet', 'shelf'], ['countertop']]),
            ('清洁用品', ['sponge', 'dishsponge', 'cloth', 'soap', 'detergent'], [['sink', 'countertop'], ['cabinet']]),
            ('饮品', ['water', 'juice', 'milk', 'coffee', 'drink'], [['countertop', 'sink', 'coffee'], ['fridge', 'cabinet']]),
            ('其他', [], [['countertop'], ['cabinet', 'drawer']]),
        ]
        for category, keywords, keyword_groups in category_candidates:
            if not keywords or any(keyword in name for keyword in keywords):
                target = self._pick_location_by_keywords(locs, keyword_groups)
                if target:
                    reason = '未命中明确规则，按当前场景动态英文位置保守回退' if category == '其他' else f'{category}按当前场景动态英文位置回退匹配'
                    return category, target, reason
        return '其他', (locs[0] if locs else None), '未命中类别，按当前场景首个安全英文位置回退'

    def summarize_from_preset(self, preset_rules: list) -> dict:
        """从预设规则加载（无需LLM）"""
        self.summarized_rules = []
        for rule in preset_rules:
            self.summarized_rules.append({
                'category': rule.get('category', ''),
                'keywords': rule.get('keywords', [rule.get('category', '')]),
                'target_location': rule.get('target', rule.get('target_location', '')),
                'action_type': rule.get('action', 'pick_and_place'),
                'reasoning': rule.get('description', '按预设偏好放置'),
            })
        return {
            'success': True,
            'result': {
                'summary': f'已加载 {len(self.summarized_rules)} 条预设偏好规则',
                'rules': self.summarized_rules,
                'source': 'preset',
            },
            'response_time_ms': 0,
        }



    def summarize_preferences(self, user_preferences: List[str], available_locations: List[str] = None) -> dict:
        """TidyBot核心: 用LLM从具体示例总结通用规则"""
        t0 = time.time()
        preferences_text = '\n'.join([f'- {p}' for p in user_preferences])
        locs = available_locations if available_locations else AVAILABLE_LOCATIONS
        locations_text = ', '.join(locs)

        prompt = FEW_SHOT_SUMMARIZE_TEMPLATE.format(
            preferences=preferences_text,
            locations=locations_text,
        )

        raw = self._call_llm(prompt)
        response_time = (time.time() - t0) * 1000
        parsed = self._parse_json(raw) if raw else None

        if parsed:
            self.summarized_rules = parsed.get('rules', [])
            self.decision_log.append({
                'stage': 'summarization',
                'input': user_preferences,
                'output': parsed,
                'response_time_ms': response_time,
                'model': self.model,
            })
            return {
                'success': True,
                'result': {
                    **parsed,
                    'source': 'llm',
                    'diagnostics': {
                        'provider': self.provider,
                        'model': self.model,
                        'raw_llm_output': raw,
                        'parsed_ok': True,
                        'fallback_used': False,
                        'last_error': None,
                        'available_locations': locs,
                    },
                },
                'response_time_ms': response_time,
                'model': self.model,
            }

        self.last_error = 'LLM总结结果为空或无法解析为JSON'
        fallback = self._fallback_summarize(user_preferences)
        fallback_result = fallback.setdefault('result', {})
        fallback_result['diagnostics'] = {
            'provider': self.provider,
            'model': self.model,
            'raw_llm_output': raw,
            'parsed_ok': False,
            'fallback_used': True,
            'last_error': self.last_error,
            'available_locations': locs,
        }
        return fallback

    # ------------------------------------------------------------------ #
    #  决策推理 (TidyBot Decision Making)
    # ------------------------------------------------------------------ #
    def make_decision(self, scene_description: str, detected_objects: List[str], available_locations: List[str] = None) -> dict:
        """为每个物品生成放置指令"""
        if not detected_objects:
            return {
                'success': True,
                'result': {
                    'reasoning': '所有物品已整理完毕！',
                    'commands': [],
                    'source': 'none',
                    'diagnostics': {'parsed_ok': True, 'fallback_used': False},
                },
                'response_time_ms': 0,
            }

        t0 = time.time()
        locs = self._filter_available_locations(available_locations)
        rules_text = ''
        if self.summarized_rules:
            for r in self.summarized_rules:
                kw = ', '.join(r.get('keywords', [r.get('category', '')]))
                rules_text += f"- 类别[{r['category']}](关键词:{kw}) → {r['target_location']} ({r.get('reasoning', '')})\n"
        else:
            rules_text = '暂无规则，请根据物品名称合理判断'

        prompt = FEW_SHOT_DECIDE_TEMPLATE.format(
            scene_description=scene_description,
            objects=', '.join(detected_objects),
            locations=', '.join(locs),
            rules=rules_text,
        )

        raw = self._call_llm(prompt, temperature=0.2)
        response_time = (time.time() - t0) * 1000
        parsed = self._parse_json(raw) if raw else None
        used_retry = False
        raw_retry = None

        if raw and not parsed:
            raw_retry = self._call_llm(
                prompt + '\n\n请只输出一个合法JSON对象，不要输出任何解释文字。',
                system='你是一个JSON生成器。只输出合法JSON对象。',
                temperature=0.0,
            )
            used_retry = bool(raw_retry)
            parsed = self._parse_json(raw_retry) if raw_retry else None

        if parsed:
            parsed['commands'] = self._validate_commands(parsed.get('commands', []), detected_objects, locs)
            invalid_count = sum(1 for cmd in parsed['commands'] if not cmd.get('location_valid'))
            parsed['source'] = 'llm-retry' if used_retry else 'llm'
            parsed['diagnostics'] = {
                'provider': self.provider,
                'model': self.model,
                'raw_llm_output': raw_retry if used_retry and raw_retry else raw,
                'first_raw_llm_output': raw,
                'retry_used': used_retry,
                'parsed_ok': True,
                'fallback_used': False,
                'last_error': None,
                'available_locations': locs,
                'invalid_location_count': invalid_count,
            }
            self.decision_log.append({
                'stage': 'decision_making',
                'input': {'scene': scene_description, 'objects': detected_objects},
                'output': parsed,
                'response_time_ms': response_time,
                'model': self.model,
            })
            return {
                'success': True,
                'result': parsed,
                'response_time_ms': response_time,
                'model': self.model,
            }

        self.last_error = '云端返回内容为空或无法解析为JSON'
        fallback = self._fallback_decision(detected_objects, locs)
        fallback_result = fallback.setdefault('result', {})
        fallback_result['diagnostics'] = {
            'provider': self.provider,
            'model': self.model,
            'raw_llm_output': raw_retry if raw_retry else raw,
            'first_raw_llm_output': raw,
            'retry_used': used_retry,
            'parsed_ok': False,
            'fallback_used': True,
            'last_error': self.last_error,
            'available_locations': locs,
        }
        return fallback

    # ------------------------------------------------------------------ #
    #  回退逻辑（Ollama 不可用时）
    # ------------------------------------------------------------------ #
    def _fallback_summarize(self, user_preferences: List[str]) -> dict:
        available_locations = self._filter_available_locations(AVAILABLE_LOCATIONS)
        keyword_map = [
            (['食材', '蔬菜', '水果', '肉', '食物'], '食材', [['countertop', 'sink', 'fridge'], ['cabinet', 'drawer']]),
            (['炊具', '锅', '铲', '勺', '厨具'], '炊具', [['stove', 'burner', 'countertop'], ['cabinet']]),
            (['餐具', '碗', '盘', '筷', '叉', '勺子'], '餐具', [['countertop', 'table'], ['cabinet', 'drawer']]),
            (['清洁', '洗洁精', '海绵', '抹布', '刷'], '清洁用品', [['sink', 'countertop'], ['cabinet']]),
            (['调料', '盐', '糖', '酱油', '醋', '香料'], '调料', [['cabinet', 'shelf'], ['countertop']]),
            (['饮料', '水', '茶', '咖啡', '饮品'], '饮品', [['countertop', 'sink', 'coffee'], ['fridge', 'cabinet']]),
        ]
        rules = []
        joined = ' '.join(user_preferences)
        for keywords, category, keyword_groups in keyword_map:
            if any(kw in joined for kw in keywords):
                target = self._pick_location_by_keywords(available_locations, keyword_groups)
                rules.append({
                    'category': category,
                    'keywords': keywords,
                    'target_location': target,
                    'action_type': 'pick_and_place',
                    'reasoning': f'{category}按当前场景动态英文位置回退放置',
                })

        if not rules:
            default_target = self._pick_location_by_keywords(available_locations, [['countertop'], ['cabinet', 'drawer']])
            rules = [
                {'category': '食材', 'keywords': ['食材', '蔬菜', '水果'], 'target_location': default_target, 'action_type': 'pick_and_place', 'reasoning': '未识别具体偏好，使用当前场景动态英文位置默认回退'}
            ]

        self.summarized_rules = rules
        return {
            'success': True,
            'result': {
                'summary': '云端LLM不可用，使用本地规则引擎回退（请检查模型输出或API配置）',
                'rules': rules,
                'source': 'local-fallback',
            },
            'response_time_ms': 0,
        }

    def _fallback_decision(self, detected_objects: List[str], available_locations: List[str] = None) -> dict:
        locs = self._filter_available_locations(available_locations)
        commands = []
        for obj_name in detected_objects:
            target = None
            category = '其他'
            matched_rule = None
            for rule in self.summarized_rules:
                kws = rule.get('keywords', [rule.get('category', '')])
                if any(kw in obj_name for kw in kws) or rule.get('category', '') in obj_name:
                    target = rule.get('target_location')
                    category = rule.get('category', '其他')
                    matched_rule = f'{category} → {target or "未命中规则"}'
                    break
            if not target:
                category, target, matched_rule = self._guess_fallback_category_and_location(obj_name, locs)
            resolved = self._resolve_target_location(target, locs)
            if not resolved['location_valid'] and locs:
                safe_target = self._pick_best_available_location([target or ''], locs)
                resolved = {
                    'raw_target_location': resolved['raw_target_location'],
                    'target_location': safe_target,
                    'location_valid': bool(safe_target),
                    'location_resolution': 'safe_fallback' if safe_target else resolved['location_resolution'],
                    'candidate_locations': list(locs),
                }
            commands.append({
                'action': 'move',
                'item': obj_name,
                'item_category': category,
                'matched_rule': matched_rule or f'{category} → {target or "未命中规则"}',
                'why_not_other_locations': '基于当前场景可用位置进行保守回退，已过滤跨场景位置和地板',
                'confidence': 0.65 if resolved['location_valid'] else 0.35,
                'raw_target_location': resolved['raw_target_location'],
                'target_location': resolved['target_location'],
                'location_valid': resolved['location_valid'],
                'location_resolution': resolved['location_resolution'],
                'candidate_locations': resolved['candidate_locations'],
                'action_primitive': 'pick_and_place',
            })
        return {
            'success': True,
            'result': {
                'reasoning': f"云端LLM不可用或输出不可解析，使用场景强约束的本地规则回退决策（{self.last_error or '未知原因'}）",
                'commands': commands,
                'source': 'local-fallback',
            },
            'response_time_ms': 0,
        }

    def get_llm_status(self) -> dict:
        self._refresh_runtime_config()
        if self.provider == 'zhipu':
            endpoint = self.zhipu_endpoint
        elif self.provider == 'openrouter':
            endpoint = self.or_endpoint
        elif self.provider == 'huggingface':
            endpoint = self.hf_endpoint
        else:
            endpoint = self.base_url
        return {
            'available': self._llm_available,
            'provider': self.provider,
            'model': self.model if self._llm_available else None,
            'base_url': endpoint,
            'last_error': self.last_error,
            'key_masked': self._active_key_masked(),
        }

    def list_cloud_models(self) -> List[str]:
        self._refresh_runtime_config()
        glm_models = ['glm-4-flash', 'glm-4-air', 'glm-4-airx', 'glm-4-plus', 'glm-4-long', 'glm-4v-flash']
        if self.zhipu_api_key or self.provider == 'zhipu':
            return glm_models
        router_models = self.list_openrouter_free_models()
        return router_models if router_models else glm_models

    def list_openrouter_free_models(self) -> List[str]:
        if not self.or_api_key:
            return []
        try:
            headers = {'Authorization': f'Bearer {self.or_api_key}'}
            resp = requests.get('https://openrouter.ai/api/v1/models', headers=headers, timeout=30)
            if resp.status_code != 200:
                print(f'[LLM] 获取 OpenRouter 模型列表失败: {resp.status_code}')
                return []
            data = resp.json().get('data', [])
            free_models = sorted([m.get('id', '') for m in data if ':free' in m.get('id', '')])
            return [m for m in free_models if m]
        except Exception as e:
            print(f'[LLM] 获取 OpenRouter 模型列表异常: {e}')
            return []

    def set_cloud_model(self, model_id: str) -> dict:
        if not model_id:
            return {'success': False, 'error': 'model_id 不能为空'}
        if model_id.startswith('glm-'):
            self.provider = 'zhipu'
            self.zhipu_model = model_id
            self.model = model_id
        else:
            self.provider = 'openrouter'
            self.or_model = model_id
            self.model = model_id
        self._init_client()
        return {'success': True, 'provider': self.provider, 'model': self.model}

    def set_openrouter_model(self, model_id: str) -> dict:
        return self.set_cloud_model(model_id)

    def check_openrouter_model_health(self, model_id: str) -> dict:
        self._refresh_runtime_config()
        if model_id.startswith('glm-'):
            if not self.zhipu_api_key:
                return {
                    'success': False,
                    'healthy': False,
                    'status_code': 401,
                    'message': '未配置 ZHIPU_API_KEY',
                    'key_masked': self._active_key_masked(),
                }
            headers = {
                'Authorization': f'Bearer {self.zhipu_api_key}',
                'Content-Type': 'application/json',
            }
            payload = {
                'model': model_id,
                'messages': [{'role': 'user', 'content': '只输出 ok'}],
                'temperature': 0,
                'max_tokens': 32,
            }
            try:
                resp = requests.post(self.zhipu_endpoint, headers=headers, json=payload, timeout=35)
                if resp.status_code != 200:
                    return {
                        'success': True,
                        'healthy': False,
                        'status_code': resp.status_code,
                        'model': model_id,
                        'message': resp.text[:180],
                        'key_masked': self._active_key_masked(),
                    }
                data = resp.json()
                choices = data.get('choices', []) if isinstance(data, dict) else []
                content = None
                if choices and isinstance(choices[0], dict):
                    msg = choices[0].get('message', {}) or {}
                    content = msg.get('content')
                return {
                    'success': True,
                    'healthy': isinstance(content, str) and bool(content.strip()),
                    'status_code': 200,
                    'model': model_id,
                    'message': '可用' if isinstance(content, str) and content.strip() else '接口200但无可用content',
                    'key_masked': self._active_key_masked(),
                }
            except Exception as e:
                return {
                    'success': False,
                    'healthy': False,
                    'status_code': 500,
                    'model': model_id,
                    'message': str(e),
                    'key_masked': self._active_key_masked(),
                }

        if not self.or_api_key:
            return {'success': False, 'healthy': False, 'status_code': 401, 'message': '未配置 OPENROUTER_API_KEY'}
        if not model_id:
            return {'success': False, 'healthy': False, 'status_code': 400, 'message': 'model_id 不能为空'}

        headers = {
            'Authorization': f'Bearer {self.or_api_key}',
            'Content-Type': 'application/json',
            'HTTP-Referer': self.or_site_url,
            'X-Title': self.or_site_name,
        }
        payload = {
            'model': model_id,
            'messages': [{'role': 'user', 'content': '只输出 ok'}],
            'temperature': 0,
            'max_tokens': 64,
        }
        try:
            resp = requests.post(self.or_endpoint, headers=headers, json=payload, timeout=35)
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get('choices', []) if isinstance(data, dict) else []
                content = None
                if choices and isinstance(choices[0], dict):
                    msg = choices[0].get('message', {}) or {}
                    content = msg.get('content')
                    if isinstance(content, list):
                        content = ''.join([(c.get('text', '') if isinstance(c, dict) else str(c)) for c in content])
                if isinstance(content, str) and content.strip():
                    return {'success': True, 'healthy': True, 'status_code': 200, 'model': model_id, 'message': '可用'}
                return {
                    'success': True,
                    'healthy': False,
                    'status_code': 200,
                    'model': model_id,
                    'message': '接口200但无可用content，运行时可能回退',
                }

            msg = ''
            try:
                data = resp.json()
                msg = data.get('error', {}).get('message', '') if isinstance(data, dict) else ''
            except Exception:
                msg = resp.text[:180]

            return {
                'success': True,
                'healthy': False,
                'status_code': resp.status_code,
                'model': model_id,
                'message': msg or '不可用',
            }
        except Exception as e:
            return {'success': False, 'healthy': False, 'status_code': 500, 'model': model_id, 'message': str(e)}

    def get_decision_log(self) -> list:
        return self.decision_log

    def reset(self):
        self.summarized_rules = []
        self.decision_log = []
        self._llm_available = False
        self._init_client()


# 全局单例
_engine_instance = None


def get_llm_engine() -> LLMCognitiveEngine:
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = LLMCognitiveEngine()
    return _engine_instance
