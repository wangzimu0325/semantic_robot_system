"""
人机协作任务导向的实时网络智能体系统
Flask后端 - 整合所有模块并提供API
"""

import os
import sys

# 必须在所有 huggingface 相关 import 之前设置镜像
os.environ.setdefault('HF_ENDPOINT', 'https://hf-mirror.com')
os.environ.setdefault('HUGGINGFACE_HUB_VERBOSITY', 'warning')
os.environ.setdefault('ENABLE_AI2THOR', '1')
os.environ.setdefault('DISPLAY', ':99')
os.environ.setdefault('LLM_PROVIDER', 'zhipu')
os.environ.setdefault('ZHIPU_MODEL', 'glm-4-flash')

import json
import time
import base64
from typing import List
import numpy as np
from PIL import Image

from flask import Flask, render_template, request, jsonify

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.vae_semantic import get_semantic_comm_system
from modules.llm_cognitive import get_llm_engine
from modules.peernet_monitor import get_peernet_profiler
from modules.scene_manager import get_scene_manager, PREFERENCE_PRESETS
from modules.ai2thor_adapter import get_ai2thor_adapter

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'semantic_comm_2024')

OBJECT_DISPLAY_MAP = {
    'apple': '苹果', 'tomato': '番茄', 'lettuce': '生菜', 'banana': '香蕉', 'orange': '橙子', 'egg': '鸡蛋',
    'mug': '马克杯', 'cup': '水杯', 'bowl': '碗', 'plate': '盘子', 'spoon': '勺子', 'ladle': '汤勺',
    'fork': '叉子', 'knife': '刀', 'butterknife': '黄油刀', 'pan': '平底锅', 'pot': '汤锅', 'kettle': '水壶',
    'bottle': '瓶子', 'winebottle': '酒瓶', 'saltshaker': '盐瓶', 'peppershaker': '胡椒瓶',
    'sponge': '海绵', 'dishsponge': '海绵', 'cloth': '抹布', 'tissuebox': '纸巾盒',
    'laptop': '笔记本电脑', 'remotecontrol': '遥控器', 'newspaper': '报纸', 'watch': '手表',
    'keychain': '钥匙串', 'box': '盒子', 'statue': '摆件', 'creditcard': '卡片', 'wateringcan': '浇水壶',
    'book': '书', 'vase': '花瓶', 'pillow': '枕头', 'boots': '靴子',
}


def humanize_object_name(name: str) -> str:
    text = str(name or '').strip()
    if not text:
        return '未知物体'
    lower = text.lower()
    for key, value in OBJECT_DISPLAY_MAP.items():
        if key in lower:
            return value
    return text


def attach_display_name(obj: dict) -> dict:
    if not isinstance(obj, dict):
        return obj
    enriched = dict(obj)
    source_name = enriched.get('display_name') or enriched.get('name') or enriched.get('objectType') or enriched.get('item') or enriched.get('object_name') or enriched.get('object_id')
    enriched['display_name'] = humanize_object_name(source_name)
    return enriched



def get_runtime_available_locations() -> List[str]:
    # 只认这些类型的 receptacle，其他家具/物体不作为放置目标
    VALID_RECEPTACLE_TYPES = {
        'countertop', 'counter', 'table', 'diningtable', 'coffeetable', 'sidetable',
        'sink', 'sinkbasin',
        'cabinet', 'drawer', 'shelf', 'shelving',
        'stoveburner', 'stove', 'burner', 'microwave',
        'fridge', 'refrigerator',
        'bathtub', 'toilet', 'bathtubbasin',
        'box', 'bin', 'trashcan', 'laundryhamper',
        'ottoman', 'desk', 'dresser',
        'bed', 'sofa', 'armchair', 'chair',  # 允许但低优先级
    }

    def _looks_like_runtime_label(text: str) -> bool:
        lower = str(text or '').strip().lower()
        if not lower:
            return False
        # 过滤地板
        if 'floor' in lower:
            return False
        # 过滤含坐标格式：Obj|+00.00|+00.00
        if '|' in lower or ('+' in lower and lower.count('+') >= 2):
            return False
        # 过滤纯 objectId 格式（含 _ 但不含 # 也不含 near/left/right/front/back）
        spatial_keywords = ('near', 'left', 'right', 'front', 'back')
        has_spatial = any(kw in lower for kw in spatial_keywords)
        if '_' in lower and '#' not in lower and not has_spatial:
            return False
        # 过滤纯器皿词（不是容器）
        banned_exact = {'bowl', 'cup', 'plate', 'pan', 'pot', 'mug',
                        'knife', 'fork', 'spoon', 'apple', 'tomato',
                        'egg', 'bread', 'bottle', 'statue', 'book'}
        if lower.strip() in banned_exact:
            return False
        return True

    def _is_receptacle_type(label: str) -> bool:
        """检查 label 是否属于可用于放置的容器类型"""
        lower = label.lower()
        for rtype in VALID_RECEPTACLE_TYPES:
            if rtype in lower:
                return True
        return False

    ai2thor = get_ai2thor_adapter()
    status = ai2thor.get_status()
    if status.backend == 'ai2thor':
        receptacles = ai2thor.get_dynamic_receptacles()
        labels = []
        for rec in receptacles:
            primary = str(rec.get('label') or rec.get('name') or rec.get('objectType') or '').strip()
            # 主标签：必须通过格式检查 AND 属于容器类型
            if _looks_like_runtime_label(primary) and _is_receptacle_type(primary):
                labels.append(primary)
            # 别名：优先收录带空间语义的别名（near/left/right/front/back）
            for alias in rec.get('aliases', []):
                alias_text = str(alias or '').strip()
                if not _looks_like_runtime_label(alias_text):
                    continue
                lower_a = alias_text.lower()
                spatial_keywords = ('near', 'left', 'right', 'front', 'back')
                has_spatial = any(kw in lower_a for kw in spatial_keywords)
                # 带空间语义的别名优先加入（即使主标签是通用词），否则只收录容器类型的别名
                if has_spatial or _is_receptacle_type(alias_text):
                    labels.append(alias_text)
        seen = set()
        ordered = []
        # 把有空间语义的标签排在前面
        spatial_kws = ('near', 'left', 'right', 'front', 'back')
        def _has_spatial(s: str) -> bool:
            return any(kw in s.lower() for kw in spatial_kws)
        priority = [l for l in labels if _has_spatial(l)]
        rest = [l for l in labels if not _has_spatial(l)]
        for label in (priority + rest):
            key = label.lower()
            if key in seen:
                continue
            seen.add(key)
            ordered.append(label)
        if ordered:
            return ordered

    manager = get_scene_manager()
    scene_state = manager.get_scene_state()
    current_containers = list(scene_state.get('containers', {}).keys()) if scene_state else []
    return current_containers if current_containers else None


def is_visible_item_name(item_name: str, visible_names: List[str]) -> bool:
    query = str(item_name or '').strip().lower()
    if not query:
        return False
    for name in visible_names or []:
        candidate = str(name or '').strip().lower()
        if not candidate:
            continue
        if query == candidate or query in candidate or candidate in query:
            return True
    return False


def polish_summary_result(summary_result: dict, user_preferences: list) -> dict:
    if not summary_result.get('success'):
        return summary_result
    result = summary_result.setdefault('result', {})
    rules = [attach_display_name(rule) for rule in result.get('rules', [])]
    result['rules'] = rules
    diagnostics = result.setdefault('diagnostics', {})
    result['source'] = result.get('source') or ('llm' if diagnostics.get('parsed_ok') else 'unknown')
    if result.get('source') == 'local-fallback':
        result['summary'] = result.get('summary') or '本次偏好总结未成功采用 LLM 原始结果，已回退到本地规则。'
    elif user_preferences:
        result['summary'] = result.get('summary') or '系统已读取用户现场输入的偏好示例，并归纳出可用于任务规划的通用放置规则。'
    elif result.get('source') == 'preset':
        result['summary'] = '系统已加载预设偏好规则，并将其作为后续任务规划的认知先验。'
    else:
        result['summary'] = result.get('summary') or '系统已完成偏好总结，并生成可执行的规则描述。'
    return summary_result


def polish_decision_result(decision_result: dict) -> dict:
    if not decision_result.get('success'):
        return decision_result
    result = decision_result.setdefault('result', {})
    diagnostics = result.setdefault('diagnostics', {})
    commands = []
    for cmd in result.get('commands', []):
        enriched = dict(cmd)
        enriched['display_name'] = humanize_object_name(cmd.get('item'))
        target_label = cmd.get('target_location') or cmd.get('raw_target_location') or '未解析目标区域'
        status_label = '有效' if cmd.get('location_valid', True) else '无效'
        enriched['matched_rule_text'] = f"{enriched.get('display_name')} -> {target_label}（位置{status_label}）"
        commands.append(enriched)
    result['commands'] = commands
    source = result.get('source', 'unknown')
    if commands:
        if source == 'local-fallback':
            result['reasoning'] = result.get('reasoning') or '当前结果由本地规则回退生成，不是 LLM 原生决策。'
        else:
            result['reasoning'] = result.get('reasoning') or '系统已完成规则匹配与目标区域决策。'
    else:
        result['reasoning'] = result.get('reasoning') or '当前视野内暂无可执行整理任务。'
    diagnostics['source'] = source
    diagnostics['command_count'] = len(commands)
    return decision_result


# ==================== 页面路由 ====================

@app.route('/')
def index():
    return render_template('index.html')


# ==================== 场景管理API ====================

@app.route('/api/scene/init', methods=['POST'])
def init_scene():
    """初始化场景"""
    manager = get_scene_manager()
    data = request.get_json() or {}
    num_objects = data.get('num_objects', 10)
    scene_type = data.get('scene_type', 'random')
    scene_state = manager.initialize_scene(num_objects=num_objects, scene_type=scene_type)

    ai2thor = get_ai2thor_adapter()
    ai2thor_result = ai2thor.initialize(scene_type=scene_type)

    # 初始化PEERNet监控数据
    profiler = get_peernet_profiler()
    profiler.reset()
    profiler.simulate_continuous_monitoring(
        semantic_size_bytes=512,
        traditional_size_bytes=196608,
        snr_db=20,
        drop_rate=0.0,
        count=10
    )

    return jsonify({
        'success': True,
        'scene': scene_state,
        'simulator': {
            **ai2thor_result,
            'objects': [attach_display_name(o) for o in ai2thor_result.get('objects', [])],
            'visible_objects': [attach_display_name(o) for o in ai2thor_result.get('visible_objects', [])],
        },
    })


@app.route('/api/scene/state', methods=['GET'])
def get_scene_state():
    manager = get_scene_manager()

    ai2thor = get_ai2thor_adapter()
    ai2thor_status = ai2thor.get_status()
    simulator = {
        'available': ai2thor_status.available,
        'enabled': ai2thor_status.enabled,
        'backend': ai2thor_status.backend,
        'scene': ai2thor_status.scene,
        'error': ai2thor_status.error,
    }
    if ai2thor_status.backend == 'ai2thor':
        simulator['dynamic_receptacles'] = ai2thor.get_dynamic_receptacles()
    available_locs = get_runtime_available_locations()
    return jsonify({
        **manager.get_scene_state(),
        'simulator': simulator,
        'available_locations': available_locs or [],
    })


@app.route('/api/scene/presets', methods=['GET'])
def get_presets():
    """获取偏好预设列表"""
    manager = get_scene_manager()
    return jsonify(manager.get_preference_presets())


@app.route('/api/scene/frame', methods=['GET'])
def get_scene_frame():
    ai2thor = get_ai2thor_adapter()
    status = ai2thor.get_status()
    frame_base64 = ai2thor.get_current_frame_base64()
    return jsonify({
        'success': frame_base64 is not None,
        'backend': status.backend,
        'scene': status.scene,
        'frame_base64': frame_base64,
        'visible_objects': [attach_display_name(o) for o in ai2thor.list_pickupable_objects(limit=12)],
        'dynamic_receptacles': ai2thor.get_dynamic_receptacles() if status.backend == 'ai2thor' else [],
        'error': None if frame_base64 is not None else status.error,
    })


@app.route('/api/scene/reset', methods=['POST'])
def reset_scene():
    """重置当前场景：重置机械臂状态和物品位置"""
    manager = get_scene_manager()
    ai2thor = get_ai2thor_adapter()

    # 重新初始化 AI2-THOR 场景（保持同一个场景类型）
    current_scene = ai2thor.current_scene
    scene_type = 'random'
    if current_scene:
        # 根据 FloorPlan 编号推断场景类型
        if current_scene.startswith('FloorPlan') and int(current_scene[9:]) < 11:
            scene_type = 'kitchen'
        elif current_scene.startswith('FloorPlan') and 200 <= int(current_scene[9:]) < 211:
            scene_type = 'living_room'
        elif current_scene.startswith('FloorPlan') and 300 <= int(current_scene[9:]) < 311:
            scene_type = 'bedroom'
        elif current_scene.startswith('FloorPlan') and 400 <= int(current_scene[9:]) < 411:
            scene_type = 'study'

    ai2thor_result = ai2thor.initialize(scene_type=scene_type)
    scene_state = manager.get_scene_state()

    return jsonify({
        'success': ai2thor_result.get('success', False),
        'scene': scene_state,
        'simulator': {
            **ai2thor_result,
            'objects': [attach_display_name(o) for o in ai2thor_result.get('objects', [])],
            'visible_objects': [attach_display_name(o) for o in ai2thor_result.get('visible_objects', [])],
        },
    })


@app.route('/api/scene/navigate', methods=['POST'])
def navigate_scene():
    data = request.get_json() or {}
    action_key = data.get('action', '')
    result = get_ai2thor_adapter().navigate(action_key)
    if isinstance(result, dict) and result.get('visible_objects'):
        result['visible_objects'] = [attach_display_name(o) for o in result.get('visible_objects', [])]
    return jsonify(result)


# ==================== 语义通信API ====================

@app.route('/api/semantic/encode', methods=['POST'])
def semantic_encode():
    """语义通信编码 - 优先用AI2-THOR实时帧，回退到静态图片"""
    data = request.get_json() or {}
    snr_db = data.get('snr_db', 20)
    drop_rate = data.get('drop_rate', 0.0)

    system = get_semantic_comm_system()

    # 优先用 AI2-THOR 实时帧
    ai2thor = get_ai2thor_adapter()
    frame_b64 = ai2thor.get_current_frame_base64()
    if frame_b64:
        import io as _io
        frame_bytes = base64.b64decode(frame_b64)
        image_source = Image.open(_io.BytesIO(frame_bytes)).convert('RGB')
    else:
        # 回退到场景静态图片
        manager = get_scene_manager()
        state = manager.get_scene_state()
        scene_image = state.get('scene_image') or 'kitchen_counter.jpg'
        image_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            'static', 'images', 'scenes', scene_image
        )
        if not os.path.exists(image_path):
            # 用任意一张可用的场景图
            scenes_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'images', 'scenes')
            imgs = [f for f in os.listdir(scenes_dir) if f.endswith(('.jpg', '.png'))]
            if not imgs:
                return jsonify({'success': False, 'error': '没有可用的场景图片'})
            image_path = os.path.join(scenes_dir, imgs[0])
        image_source = image_path

    result = system.end_to_end(image_source, snr_db=snr_db, drop_rate=drop_rate)

    profiler = get_peernet_profiler()
    profiler.record_semantic_transmission(
        data_size_bytes=result['compressed_size_bytes'],
        encode_time_ms=result['encode_time_ms'],
        decode_time_ms=result['decode_time_ms'],
        snr_db=snr_db,
        drop_rate=drop_rate
    )
    profiler.record_traditional_transmission(
        data_size_bytes=result['original_size_bytes'],
        snr_db=snr_db,
        drop_rate=drop_rate
    )

    return jsonify({
        'success': True,
        'original_base64': result['original_base64'],
        'reconstructed_base64': result['reconstructed_base64'],
        'encode_time_ms': round(result['encode_time_ms'], 2),
        'decode_time_ms': round(result['decode_time_ms'], 2),
        'total_time_ms': round(result['total_time_ms'], 2),
        'compression_ratio': round(result['compression_ratio'], 1),
        'original_size_bytes': result['original_size_bytes'],
        'compressed_size_bytes': result['compressed_size_bytes'],
        'snr_db': snr_db,
        'drop_rate': drop_rate,
    })


# ==================== 大模型认知决策API ====================

@app.route('/api/llm/decide', methods=['POST'])
def llm_decide():
    """大模型决策 - 根据场景和偏好生成控制指令"""
    data = request.get_json() or {}
    preset = data.get('preset', 'kitchen_tidy')
    llm_model = data.get('llm_model', '')
    user_preferences = data.get('user_preferences', []) or []
    user_preferences = [str(p).strip() for p in user_preferences if str(p).strip()]

    manager = get_scene_manager()
    engine = get_llm_engine()

    if llm_model:
        engine.set_cloud_model(llm_model)

    # 加载偏好规则：优先使用用户实时输入，其次使用预设
    preset_info = PREFERENCE_PRESETS.get(preset, PREFERENCE_PRESETS['kitchen_tidy'])
    available_locs = get_runtime_available_locations()

    if user_preferences:
        polish_summary_result(engine.summarize_preferences(user_preferences, available_locations=available_locs), user_preferences)
    elif preset != 'custom' and preset_info.get('rules'):
        polish_summary_result(engine.summarize_from_preset(preset_info['rules']), [])

    ai2thor = get_ai2thor_adapter()
    ai2thor_status = ai2thor.get_status()
    if ai2thor_status.backend == 'ai2thor':
        frame_data = ai2thor.get_current_frame_data()
        detected = frame_data.get('objects', []) if frame_data else []
        detected_names = [obj.get('name', obj.get('objectType', '')) for obj in detected[:10]]
        scene_desc = f'AI2-THOR 当前视野场景 {ai2thor_status.scene}，可见待整理物品: {", ".join(detected_names) if detected_names else "无"}'
    else:
        scene_desc = manager.get_scene_description()
        detected = manager.get_detected_objects()
        detected_names = [obj['name'] for obj in detected]

    if not detected_names:
        return jsonify({
            'success': True,
            'result': {'reasoning': '当前视野内没有待整理物品，请先移动到能看到物体的位置。', 'commands': []},
            'response_time_ms': 0
        })

    result = engine.make_decision(scene_desc, detected_names, available_locations=available_locs)
    return jsonify(polish_decision_result(result))


@app.route('/api/llm/full_pipeline', methods=['POST'])
def llm_full_pipeline():
    """完整流水线: 偏好加载 -> 语义通信 -> 决策 -> 执行"""
    data = request.get_json() or {}
    preset = data.get('preset', 'kitchen_tidy')
    snr_db = data.get('snr_db', 20)
    drop_rate = data.get('drop_rate', 0.0)
    llm_model = data.get('llm_model', '')
    user_preferences = data.get('user_preferences', []) or []
    user_preferences = [str(p).strip() for p in user_preferences if str(p).strip()]

    manager = get_scene_manager()
    engine = get_llm_engine()
    profiler = get_peernet_profiler()

    if llm_model:
        engine.set_cloud_model(llm_model)

    pipeline_log = []

    # Step 1: 加载偏好规则
    preset_info = PREFERENCE_PRESETS.get(preset, PREFERENCE_PRESETS['kitchen_tidy'])
    available_locs = get_runtime_available_locations()

    if user_preferences:
        summary_result = engine.summarize_preferences(user_preferences, available_locations=available_locs)
    elif preset != 'custom' and preset_info.get('rules'):
        summary_result = engine.summarize_from_preset(preset_info['rules'])
    else:
        summary_result = engine.summarize_preferences([
            "黄色衬衫放抽屉", "深紫色衬衫放衣柜", "洗涤用品放水槽边"
        ], available_locations=available_locs)
    summary_result = polish_summary_result(summary_result, user_preferences)


    pipeline_log.append({
        'step': '认知对齐 (偏好加载)',
        'stage': 'summarization',
        'data': summary_result
    })

    # Step 2: 语义通信编码/重建（区域2）
    semantic_system = get_semantic_comm_system()
    ai2thor = get_ai2thor_adapter()
    frame_b64 = ai2thor.get_current_frame_base64()
    if frame_b64:
        import io as _io
        frame_bytes = base64.b64decode(frame_b64)
        image_source = Image.open(_io.BytesIO(frame_bytes)).convert('RGB')
    else:
        state = manager.get_scene_state()
        scene_image = state.get('scene_image') or 'kitchen_counter.jpg'
        image_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            'static', 'images', 'scenes', scene_image
        )
        if not os.path.exists(image_path):
            scenes_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'images', 'scenes')
            imgs = [f for f in os.listdir(scenes_dir) if f.endswith(('.jpg', '.png'))]
            if imgs:
                image_path = os.path.join(scenes_dir, imgs[0])
        image_source = image_path

    comm_result = semantic_system.end_to_end(image_source, snr_db=snr_db, drop_rate=drop_rate)
    profiler.record_semantic_transmission(
        data_size_bytes=comm_result['compressed_size_bytes'],
        encode_time_ms=comm_result['encode_time_ms'],
        decode_time_ms=comm_result['decode_time_ms'],
        snr_db=snr_db,
        drop_rate=drop_rate
    )
    profiler.record_traditional_transmission(
        data_size_bytes=comm_result['original_size_bytes'],
        snr_db=snr_db,
        drop_rate=drop_rate
    )

    pipeline_log.append({
        'step': '语义通信编码/传输/解码',
        'stage': 'semantic_comm',
        'data': {
            'compression_ratio': round(comm_result['compression_ratio'], 1),
            'encode_time_ms': round(comm_result['encode_time_ms'], 2),
            'decode_time_ms': round(comm_result['decode_time_ms'], 2),
            'total_time_ms': round(comm_result['total_time_ms'], 2),
            'vae_real': comm_result.get('vae_real', False),
            'latent_shape': comm_result.get('latent_shape', []),
            'original_base64': comm_result.get('original_base64', ''),
            'reconstructed_base64': comm_result.get('reconstructed_base64', ''),
            'compressed_size_bytes': comm_result.get('compressed_size_bytes', 0),
            'original_size_bytes': comm_result.get('original_size_bytes', 0),
            'snr_db': snr_db,
            'drop_rate': drop_rate,
        }
    })

    # Step 3: 大模型决策
    ai2thor = get_ai2thor_adapter()
    ai2thor_status = ai2thor.get_status()

    # 只使用当前视野内的 AI2-THOR 可见物体，避免出现不在当前场景里的东西
    if ai2thor_status.backend == 'ai2thor':
        try:
            frame_data = ai2thor.get_current_frame_data()
            visible_objects = frame_data.get('objects', []) if frame_data else []
            detected_names = [obj.get('name', obj.get('objectType', '')) for obj in visible_objects[:10]]
            detected_names = [n for n in detected_names if n]
        except Exception:
            detected_names = [obj.get('name', obj.get('objectType', '')) for obj in ai2thor.list_pickupable_objects(limit=10)]
            detected_names = [n for n in detected_names if n]
        scene_desc = f'AI2-THOR 当前视野场景 {ai2thor_status.scene}，可见待整理物品: {", ".join(detected_names) if detected_names else "无"}'
    else:
        scene_desc = manager.get_scene_description()
        detected = manager.get_detected_objects()
        detected_names = [obj['name'] for obj in detected]

    decision_result = polish_decision_result(engine.make_decision(scene_desc, detected_names, available_locations=available_locs))
    pipeline_log.append({
        'step': '大模型决策生成',
        'stage': 'decision',
        'data': decision_result
    })

    # Step 4: 执行指令
    animations = []
    ai2thor_frames = []
    commands = []
    if decision_result.get('success') and decision_result.get('result', {}).get('commands'):
        commands = decision_result['result']['commands']
        for cmd in commands:
            item = cmd.get('item', '')
            target = cmd.get('target_location')
            if ai2thor_status.backend == 'ai2thor':
                try:
                    live_frame_data = ai2thor.get_current_frame_data()
                    live_visible_names = [obj.get('name', obj.get('objectType', '')) for obj in live_frame_data.get('objects', [])]
                    live_visible_names = [n for n in live_visible_names if n]
                except Exception:
                    live_visible_names = []
            else:
                live_visible_names = []
            if ai2thor_status.backend == 'ai2thor' and item and live_visible_names and not is_visible_item_name(item, live_visible_names):
                animations.append({
                    'object_id': item,
                    'object_name': item,
                    'display_name': humanize_object_name(item),
                    'target_container': target or '未解析目标位置',
                    'target_location': target,
                    'actual_location': None,
                    'explanation': f'跳过执行：{humanize_object_name(item)} 当前不在真实可见物体列表中',
                    'frames': [],
                    'success': False,
                    'error': '物体当前不可见，已跳过以避免误抓取',
                    'pickup_success': False,
                    'place_success': False,
                })
                continue
            if not item or not target:
                animations.append({
                    'object_id': item,
                    'object_name': item,
                    'display_name': humanize_object_name(item),
                    'target_container': target or '未解析目标位置',
                    'actual_location': None,
                    'explanation': f'跳过执行：{humanize_object_name(item)} 未解析到有效放置位置',
                    'frames': [],
                    'success': False,
                    'error': '未解析到有效 target_location',
                    'pickup_success': False,
                    'place_success': False,
                })
                continue
            if ai2thor_status.backend == 'ai2thor':
                # 真实 AI2-THOR 拾取放置
                thor_result = ai2thor.pickup_and_place(item, target)
                if thor_result.get('frames'):
                    ai2thor_frames.extend(thor_result['frames'])
                actual_location = thor_result.get('actual_location')
                animations.append({
                    'object_id': item,
                    'object_name': item,
                    'display_name': humanize_object_name(item),
                    'target_container': target,
                    'target_location': target,
                    'actual_location': actual_location,
                    'matched_receptacle': thor_result.get('matched_receptacle'),
                    'explanation': f'机械臂尝试将 {humanize_object_name(item)} 放置到 {target}' + (f'，实际结果：{actual_location}' if actual_location else ''),
                    'frames': thor_result.get('frames', []),
                    'success': thor_result.get('success', False),
                    'error': thor_result.get('error'),
                    'pickup_success': thor_result.get('pickup_success', False),
                    'place_success': thor_result.get('place_success', False),
                })
            else:
                exec_result = manager.execute_command(cmd)
                if exec_result.get('success') and exec_result.get('animation'):
                    animations.append(exec_result['animation'])

    # 生成 AI2-THOR 导航轨迹帧
    if ai2thor_status.backend == 'ai2thor':
        ai2thor_trace = [{'frame_base64': f, 'action': 'pickup_place'} for f in ai2thor_frames if f]
    else:
        ai2thor_trace = ai2thor.generate_demo_navigation_trace(commands=commands)

    pipeline_log.append({
        'step': '机械臂执行指令',
        'stage': 'execution',
        'data': {
            'animations_count': len(animations),
            'summary_text': f'机械臂已根据决策结果执行 {len(animations)} 项 pick_and_place 任务。',
            'animations': animations,
            'ai2thor_trace': ai2thor_trace,
            'backend': ai2thor_status.backend,
        }
    })

    # 生成更多PEERNet数据
    profiler.simulate_continuous_monitoring(
        semantic_size_bytes=512,
        traditional_size_bytes=196608,
        snr_db=snr_db,
        drop_rate=drop_rate,
        count=5
    )

    return jsonify({
        'success': True,
        'pipeline_log': pipeline_log,
        'animations': animations,
        'ai2thor_trace': ai2thor_trace,
        'reconstructed_base64': comm_result['reconstructed_base64'],
        'original_base64': comm_result['original_base64'],
        'scene_state': manager.get_scene_state(),
        'peernet_data': profiler.get_realtime_data(),
        'peernet_stats': profiler.get_statistics(),
    })


# ==================== 执行控制API ====================

@app.route('/api/execute', methods=['POST'])
def execute_command():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': '请提供控制指令'})

    item = data.get('item', '')
    target_location = data.get('target_location')
    if not target_location:
        return jsonify({'success': False, 'error': 'target_location 不能为空'})

    # 优先调用真实 AI2-THOR PickupObject/PutObject
    ai2thor = get_ai2thor_adapter()
    ai2thor_status = ai2thor.get_status()

    if ai2thor_status.backend == 'ai2thor':
        thor_result = ai2thor.pickup_and_place(item, target_location)
        # 同步更新 2D 场景管理器状态
        manager = get_scene_manager()
        manager.execute_command(data)
        return jsonify({
            'success': thor_result.get('success', False),
            'backend': 'ai2thor',
            'object_name': item,
            'target_location': target_location,
            'actual_location': thor_result.get('actual_location'),
            'pickup_success': thor_result.get('pickup_success'),
            'place_success': thor_result.get('place_success'),
            'frame_base64': thor_result.get('frame_base64'),
            'frames': thor_result.get('frames', []),
            'visible_objects': thor_result.get('visible_objects', []),
            'agent_pose': thor_result.get('agent_pose', {}),
            'placed_count': thor_result.get('placed_count', 0),
            'remaining': thor_result.get('remaining', 0),
            'ai2thor_trace': [],
            'animation': {
                'object_id': item,
                'object_name': item,
                'target_container': target_location,
                'target_location': target_location,
                'actual_location': thor_result.get('actual_location'),
                'frames': thor_result.get('frames', []),
                'success': thor_result.get('success', False),
                'error': thor_result.get('error'),
                'pickup_success': thor_result.get('pickup_success'),
                'place_success': thor_result.get('place_success'),
            },
            'scene_state': get_scene_manager().get_scene_state(),
            'error': thor_result.get('error'),
        })
    else:
        # 2D 演示回退
        manager = get_scene_manager()
        result = manager.execute_command(data)
        if result.get('success'):
            result['ai2thor_trace'] = ai2thor.generate_demo_navigation_trace(commands=[data])
        else:
            result['ai2thor_trace'] = []
        return jsonify(result)


# ==================== PEERNet监控API ====================

@app.route('/api/peernet/data', methods=['GET'])
def peernet_data():
    profiler = get_peernet_profiler()
    return jsonify(profiler.get_realtime_data())


@app.route('/api/peernet/stats', methods=['GET'])
def peernet_stats():
    profiler = get_peernet_profiler()
    return jsonify(profiler.get_statistics())


@app.route('/api/peernet/simulate', methods=['POST'])
def peernet_simulate():
    data = request.get_json() or {}
    snr_db = data.get('snr_db', 20)
    drop_rate = data.get('drop_rate', 0.0)
    count = data.get('count', 5)

    profiler = get_peernet_profiler()
    results = profiler.simulate_continuous_monitoring(
        semantic_size_bytes=512,
        traditional_size_bytes=196608,
        snr_db=snr_db,
        drop_rate=drop_rate,
        count=count
    )

    return jsonify({
        'success': True,
        'results': results,
        'realtime_data': profiler.get_realtime_data(),
        'stats': profiler.get_statistics()
    })


# ==================== LLM状态API ====================

@app.route('/api/llm/models', methods=['GET'])
def llm_models():
    engine = get_llm_engine()
    models = engine.list_cloud_models()
    current_model = engine.model
    return jsonify({'success': True, 'models': models, 'current_model': current_model})


@app.route('/api/llm/select_model', methods=['POST'])
def llm_select_model():
    data = request.get_json() or {}
    model_id = data.get('model_id', '')
    engine = get_llm_engine()
    result = engine.set_openrouter_model(model_id)
    return jsonify(result)


@app.route('/api/llm/check_model', methods=['POST'])
def llm_check_model():
    data = request.get_json() or {}
    model_id = data.get('model_id', '')
    engine = get_llm_engine()
    result = engine.check_openrouter_model_health(model_id)
    return jsonify(result)


@app.route('/api/llm/status', methods=['GET'])
def llm_status():
    engine = get_llm_engine()
    return jsonify(engine.get_llm_status())


# ==================== 系统控制API ====================

@app.route('/api/system/reset', methods=['POST'])
def system_reset():
    get_scene_manager().reset()
    get_llm_engine().reset()
    get_peernet_profiler().reset()
    return jsonify({'success': True, 'message': '系统已重置'})


# ==================== 启动 ====================

if __name__ == '__main__':
    print("=" * 60)
    print("人机协作任务导向的实时网络智能体系统")
    print("=" * 60)
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', '5000'))
    app.run(host=host, port=port, debug=False)
