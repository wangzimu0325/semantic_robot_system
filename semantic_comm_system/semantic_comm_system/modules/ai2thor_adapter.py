"""
AI2-THOR 适配层 - 真实实现
实现真实 PickupObject / PutObject 物理操作
"""

from __future__ import annotations
import base64
import io
import os
import platform
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import numpy as np
from PIL import Image

DEFAULT_SCENES = [f'FloorPlan{i}' for i in range(1, 11)]
SCENE_TYPE_MAP = {
    'kitchen':     [f'FloorPlan{i}' for i in range(1, 11)],
    'living_room': [f'FloorPlan{i}' for i in range(201, 211)],
    'bedroom':     [f'FloorPlan{i}' for i in range(301, 311)],
    'study':       [f'FloorPlan{i}' for i in range(401, 411)],
}
NAV_ACTIONS = {
    'move_ahead': 'MoveAhead', 'move_back': 'MoveBack',
    'rotate_left': 'RotateLeft', 'rotate_right': 'RotateRight',
    'look_up': 'LookUp', 'look_down': 'LookDown',
}
# 更细腻的导航参数，避免默认90°大转向
NAV_ACTION_PARAMS = {
    'move_ahead': {'moveMagnitude': 0.15},
    'move_back': {'moveMagnitude': 0.15},
    'rotate_left': {'degrees': 15},
    'rotate_right': {'degrees': 15},
    'look_up': {'degrees': 10},
    'look_down': {'degrees': 10},
}
OBJECT_NAME_ALIASES = {
    '苹果': ['apple'], '番茄': ['tomato'], '西红柿': ['tomato'], '生菜': ['lettuce'],
    '香蕉': ['banana'], '橙子': ['orange'], '面包': ['bread'], '鸡蛋': ['egg'],
    '碗': ['bowl'], '盘子': ['plate'], '杯子': ['cup'], '马克杯': ['mug'], '水杯': ['cup', 'mug'],
    '勺': ['spoon'], '汤勺': ['ladle', 'spoon'], '叉': ['fork'], '刀': ['knife', 'butterknife'],
    '菜刀': ['knife'], '黄油刀': ['butterknife'], '锅': ['pot', 'pan'], '平底锅': ['pan'], '汤锅': ['pot'],
    '水瓶': ['bottle'], '瓶子': ['bottle'], '盐': ['saltshaker'], '胡椒': ['peppershaker'],
    '书': ['book'], '花瓶': ['vase'], '遥控器': ['remotecontrol'], '纸巾盒': ['tissuebox'],
    '钥匙': ['keychain'], '箱子': ['box'], '电脑': ['laptop'], '靴子': ['boots'],
}


@dataclass
class AI2THORStatus:
    available: bool
    enabled: bool
    backend: str
    scene: Optional[str] = None
    error: Optional[str] = None
    placed_count: int = 0
    total_objects: int = 0


class AI2THORAdapter:
    def __init__(self):
        self.controller = None
        self.last_error: Optional[str] = None
        self.current_scene: Optional[str] = None
        self.available = False
        self.enabled = os.getenv('ENABLE_AI2THOR', '1').lower() in {'1', 'true', 'yes'}
        self.width = int(os.getenv('AI2THOR_WIDTH', '960'))
        self.height = int(os.getenv('AI2THOR_HEIGHT', '540'))
        self._Controller = None
        self._lazy_done = False
        self._placed_objects: Dict[str, str] = {}
        self._initial_objects: List[Dict] = []

    def _lazy_import(self):
        if self._lazy_done:
            return
        self._lazy_done = True
        try:
            from ai2thor.controller import Controller
            self._Controller = Controller
            self.available = True
        except Exception as e:
            self.available = False
            self.last_error = str(e)

    def initialize(self, scene_name: Optional[str] = None, scene_type: str = 'random') -> Dict[str, Any]:
        self._lazy_import()
        if not self.enabled:
            return {'success': False, 'backend': '2d-fallback', 'error': 'AI2-THOR 未启用'}
        if platform.system() == 'Windows':
            self.last_error = 'AI2-THOR 不支持 Windows，请在 WSL 运行'
            return {'success': False, 'backend': '2d-fallback', 'error': self.last_error}
        if not self.available or self._Controller is None:
            return {'success': False, 'backend': '2d-fallback', 'error': self.last_error or 'AI2-THOR 不可用'}
        try:
            if self.controller is not None:
                try:
                    self.controller.stop()
                except Exception:
                    pass
            if scene_name:
                self.current_scene = scene_name
            elif scene_type in SCENE_TYPE_MAP:
                self.current_scene = random.choice(SCENE_TYPE_MAP[scene_type])
            else:
                all_scenes = [s for scenes in SCENE_TYPE_MAP.values() for s in scenes]
                self.current_scene = random.choice(all_scenes)
            self.controller = self._Controller(
                scene=self.current_scene, width=self.width, height=self.height,
                agentMode='default', visibilityDistance=1.5, fieldOfView=90, snapToGrid=True,
            )
            self._placed_objects = {}
            self._scatter_objects()
            event = self.controller.last_event
            if event is None:
                event = self.controller.step('Pass')
            objects = self._get_pickupable_objects()
            self._initial_objects = objects[:10]
            return {
                'success': True, 'backend': 'ai2thor', 'scene': self.current_scene,
                'frame_base64': self.get_current_frame_base64(),
                'objects': self._initial_objects,
                'visible_objects': self.list_pickupable_objects(12),
                'agent_pose': self.get_agent_pose(),
                'placed_count': 0, 'total_objects': len(self._initial_objects),
            }
        except Exception as e:
            self.last_error = str(e)
            self.controller = None
            return {'success': False, 'backend': '2d-fallback', 'error': str(e)}

    def _scatter_objects(self):
        if self.controller is None:
            return
        try:
            self.controller.step(
                action='InitialRandomSpawn',
                randomSeed=random.randint(0, 9999),
                forceVisible=True,
                numPlacementAttempts=5,
            )
        except Exception:
            pass

    def get_status(self) -> AI2THORStatus:
        self._lazy_import()
        backend = 'ai2thor' if (self.enabled and self.available and self.controller is not None) else '2d-fallback'
        return AI2THORStatus(
            available=self.available, enabled=self.enabled, backend=backend,
            scene=self.current_scene, error=self.last_error,
            placed_count=len(self._placed_objects), total_objects=len(self._initial_objects),
        )

    def get_current_frame_base64(self) -> Optional[str]:
        if self.controller is None or self.controller.last_event is None:
            return None
        frame = getattr(self.controller.last_event, 'frame', None)
        if frame is None or not isinstance(frame, np.ndarray):
            return None
        img = Image.fromarray(frame)
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=85)
        return base64.b64encode(buf.getvalue()).decode()

    def get_agent_pose(self) -> Dict[str, Any]:
        if self.controller is None or self.controller.last_event is None:
            return {}
        meta = self.controller.last_event.metadata or {}
        agent = meta.get('agent', {})
        return {
            'position': agent.get('position', {}),
            'rotation': agent.get('rotation', {}),
            'cameraHorizon': agent.get('cameraHorizon'),
            'isStanding': agent.get('isStanding'),
        }

    def _normalize_text(self, text: Any) -> str:
        return str(text or '').strip()

    def _get_receptacle_objects(self) -> List[Dict[str, Any]]:
        if self.controller is None or self.controller.last_event is None:
            return []
        meta = self.controller.last_event.metadata or {}
        receptacles = []
        for obj in meta.get('objects', []):
            if not obj.get('receptacle'):
                continue
            receptacles.append({
                'objectId': obj.get('objectId'),
                'objectType': obj.get('objectType'),
                'name': obj.get('name') or obj.get('objectType'),
                'visible': obj.get('visible', False),
                'distance': obj.get('distance'),
                'position': obj.get('position', {}),
                'parentReceptacles': obj.get('parentReceptacles') or [],
                'receptacleObjectIds': obj.get('receptacleObjectIds') or [],
                'openable': obj.get('openable', False),
                'isOpen': obj.get('isOpen', False),
            })
        receptacles.sort(key=lambda x: (x['distance'] is None, x['distance'] or 999))
        return receptacles

    def _build_spatial_aliases(self, receptacles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not receptacles:
            return []

        groups: Dict[str, List[Dict[str, Any]]] = {}
        for rec in receptacles:
            groups.setdefault(self._normalize_text(rec.get('objectType')), []).append(rec)

        sink_positions = [r.get('position', {}) for r in receptacles if self._normalize_text(r.get('objectType')).lower().startswith('sink')]
        stove_positions = [r.get('position', {}) for r in receptacles if 'stove' in self._normalize_text(r.get('objectType')).lower() or 'burner' in self._normalize_text(r.get('objectType')).lower()]
        microwave_positions = [r.get('position', {}) for r in receptacles if 'microwave' in self._normalize_text(r.get('objectType')).lower()]
        fridge_positions = [r.get('position', {}) for r in receptacles if 'fridge' in self._normalize_text(r.get('objectType')).lower()]

        enriched = []
        for _, items in groups.items():
            sorted_by_x = sorted(items, key=lambda x: (x.get('position', {}) or {}).get('x', 0))
            sorted_by_z = sorted(items, key=lambda x: (x.get('position', {}) or {}).get('z', 0))
            total = len(items)
            for rec in items:
                aliases = set()
                name = self._normalize_text(rec.get('name'))
                obj_type = self._normalize_text(rec.get('objectType'))
                object_id = self._normalize_text(rec.get('objectId'))
                if name:
                    aliases.add(name)
                if obj_type:
                    aliases.add(obj_type)
                    aliases.add(obj_type.lower())
                if object_id:
                    aliases.add(object_id)
                if total > 1:
                    x_rank = sorted_by_x.index(rec)
                    z_rank = sorted_by_z.index(rec)
                    if x_rank == 0:
                        aliases.add(f'left {obj_type}')
                    if x_rank == total - 1:
                        aliases.add(f'right {obj_type}')
                    if z_rank == 0:
                        aliases.add(f'front {obj_type}')
                    if z_rank == total - 1:
                        aliases.add(f'back {obj_type}')
                    aliases.add(f'{obj_type} #{x_rank + 1}')
                pos = rec.get('position', {}) or {}
                x = pos.get('x', 0)
                z = pos.get('z', 0)
                if sink_positions and ('countertop' in obj_type.lower() or 'table' in obj_type.lower()):
                    sink_x = min(sink_positions, key=lambda p: abs((p or {}).get('x', 0) - x)).get('x', 0)
                    if abs(x - sink_x) < 1.2:
                        aliases.add(f'{obj_type} near sink')
                if stove_positions and ('countertop' in obj_type.lower() or 'table' in obj_type.lower()):
                    stove_x = min(stove_positions, key=lambda p: abs((p or {}).get('x', 0) - x)).get('x', 0)
                    if abs(x - stove_x) < 1.2:
                        aliases.add(f'{obj_type} near stove')
                if microwave_positions and z < min((p or {}).get('z', 0) for p in microwave_positions) + 0.8:
                    aliases.add(f'{obj_type} near microwave')
                if fridge_positions and abs(x - min(fridge_positions, key=lambda p: abs((p or {}).get('x', 0) - x)).get('x', 0)) < 1.2:
                    aliases.add(f'{obj_type} near fridge')

                primary_label = next((label for label in aliases if 'left ' in label or 'right ' in label or 'near ' in label), None)
                if not primary_label:
                    primary_label = obj_type or name or object_id
                enriched.append({
                    **rec,
                    'label': primary_label,
                    'aliases': sorted([a for a in aliases if a]),
                })
        return enriched

    def get_dynamic_receptacles(self) -> List[Dict[str, Any]]:
        raw = []
        for obj in self._get_receptacle_objects():
            raw.append({
                'id': obj.get('objectId'),
                'objectId': obj.get('objectId'),
                'objectType': obj.get('objectType'),
                'name': obj.get('name') or obj.get('objectType'),
                'visible': obj.get('visible', False),
                'distance': obj.get('distance'),
                'position': obj.get('position', {}),
            })
        return self._build_spatial_aliases(raw)

    def _score_receptacle_match(self, target_label: str, receptacle: Dict[str, Any]) -> int:
        target_norm = self._normalize_text(target_label).lower()
        if not target_norm:
            return -1
        values = [
            self._normalize_text(receptacle.get('name')).lower(),
            self._normalize_text(receptacle.get('objectType')).lower(),
            self._normalize_text(receptacle.get('objectId')).lower(),
            self._normalize_text(receptacle.get('label')).lower(),
        ]
        values.extend([self._normalize_text(alias).lower() for alias in receptacle.get('aliases', [])])
        score = 0
        if target_norm in values:
            score += 25
        for value in values:
            if not value:
                continue
            if target_norm == value:
                score += 20
            if target_norm in value or value in target_norm:
                score += 10
        for token in [t for t in target_norm.replace('-', ' ').replace('_', ' ').split(' ') if t]:
            for value in values:
                if token and token in value:
                    score += 3
                    break
        if receptacle.get('visible'):
            score += 2
        return score

    def get_current_frame_data(self) -> Dict[str, Any]:
        if self.controller is None or self.controller.last_event is None:
            return {}
        meta = self.controller.last_event.metadata or {}
        objects = []
        for obj in meta.get('objects', []):
            if not obj.get('pickupable'):
                continue
            if obj.get('objectId') in self._placed_objects:
                continue
            if not obj.get('visible', False):
                continue
            objects.append({
                'objectId': obj.get('objectId'),
                'objectType': obj.get('objectType'),
                'name': obj.get('name') or obj.get('objectType'),
                'visible': obj.get('visible', False),
                'distance': obj.get('distance'),
                'position': obj.get('position', {}),
                'receptacle': obj.get('receptacle', False),
            })
        objects.sort(key=lambda x: (x['distance'] is None, x['distance'] or 999))
        return {
            'scene': self.current_scene,
            'objects': objects,
            'agent_pose': self.get_agent_pose(),
            'receptacles': self.get_dynamic_receptacles(),
        }

    def _get_pickupable_objects(self) -> List[Dict[str, Any]]:
        if self.controller is None or self.controller.last_event is None:
            return []
        meta = self.controller.last_event.metadata or {}
        result = []
        for obj in meta.get('objects', []):
            if not obj.get('pickupable'):
                continue
            if obj.get('objectId') in self._placed_objects:
                continue
            if not obj.get('visible', False):
                continue
            result.append({
                'objectId': obj.get('objectId'), 'objectType': obj.get('objectType'),
                'name': obj.get('name') or obj.get('objectType'),
                'visible': obj.get('visible', False), 'distance': obj.get('distance'),
                'position': obj.get('position', {}), 'receptacle': obj.get('receptacle', False),
            })
        result.sort(key=lambda x: (x['distance'] is None, x['distance'] or 999))
        return result

    def list_pickupable_objects(self, limit: int = 12) -> List[Dict[str, Any]]:
        return self._get_pickupable_objects()[:limit]


    def pickup_and_place(self, object_name, target_location_cn):
        if self.controller is None:
            return {"success": False, "error": "AI2-THOR 未初始化"}
        obj = self._find_object_by_name(object_name)
        if obj is None:
            return {"success": False, "error": "找不到物品: " + object_name}
        object_id = obj["objectId"]
        frames = []
        try:
            pos = obj.get("position", {})
            if pos:
                self.controller.step(
                    action="Teleport",
                    position={"x": pos["x"], "y": pos.get("y", 0.9), "z": pos["z"] + 1.0},
                    rotation={"x": 0, "y": 0, "z": 0}, horizon=30)
                frames.append(self.get_current_frame_base64())
            event = self.controller.step(action="PickupObject", objectId=object_id, forceAction=True)
            pickup_ok = event.metadata.get("lastActionSuccess", False)
            frames.append(self.get_current_frame_base64())
            receptacle = self._find_receptacle(target_location_cn)
            place_ok = False
            actual_location = None
            error_message = None

            if receptacle and pickup_ok:
                rec_pos = receptacle.get("position", {})
                if rec_pos:
                    self.controller.step(
                        action="Teleport",
                        position={"x": rec_pos["x"], "y": rec_pos.get("y", 0.9), "z": rec_pos["z"] + 1.0},
                        rotation={"x": 0, "y": 0, "z": 0}, horizon=30)
                    frames.append(self.get_current_frame_base64())
                event = self.controller.step(
                    action="PutObject", objectId=receptacle["objectId"],
                    forceAction=True, placeStationary=True)
                place_ok = event.metadata.get("lastActionSuccess", False)
                if place_ok:
                    actual_location = target_location_cn
                else:
                    error_message = event.metadata.get("errorMessage") or f"放置失败: {target_location_cn}"
            elif pickup_ok:
                error_message = f"未找到与“{target_location_cn}”对应的 AI2-THOR receptacle，已阻止默认掉落到地板"

            matched_receptacle = None
            if receptacle:
                matched_receptacle = {
                    "objectId": receptacle.get("objectId"),
                    "objectType": receptacle.get("objectType"),
                    "name": receptacle.get("name"),
                    "label": receptacle.get("label") or receptacle.get("name") or receptacle.get("objectType"),
                    "aliases": receptacle.get("aliases", []),
                    "position": receptacle.get("position", {}),
                    "visible": receptacle.get("visible", False),
                }

            frames.append(self.get_current_frame_base64())
            if pickup_ok and place_ok:
                self._placed_objects[object_id] = actual_location or target_location_cn
            return {
                "success": pickup_ok and place_ok, "object_id": object_id, "object_name": object_name,
                "target_location": target_location_cn, "actual_location": actual_location,
                "matched_receptacle": matched_receptacle,
                "pickup_success": pickup_ok,
                "place_success": place_ok, "frames": [f for f in frames if f],
                "frame_base64": self.get_current_frame_base64(),
                "visible_objects": self.list_pickupable_objects(12),
                "agent_pose": self.get_agent_pose(),
                "placed_count": len(self._placed_objects),
                "remaining": len(self._get_pickupable_objects()),
                "error": error_message,
            }
        except Exception as e:
            self.last_error = str(e)
            return {"success": False, "error": str(e), "frame_base64": self.get_current_frame_base64()}

    def _find_object_by_name(self, name):
        if self.controller is None or self.controller.last_event is None:
            return None
        meta = self.controller.last_event.metadata or {}
        query = (name or '').lower().strip()

        alias_tokens = []
        for zh, aliases in OBJECT_NAME_ALIASES.items():
            if zh in query:
                alias_tokens.extend(aliases)
        if not alias_tokens:
            alias_tokens = [t for t in query.replace('-', '_').split('_') if t]

        candidates = []
        for obj in meta.get("objects", []):
            if obj.get("objectId") in self._placed_objects or not obj.get("pickupable"):
                continue
            haystack = ((obj.get("name", "") + " " + obj.get("objectType", "")).lower())
            score = 0
            if query and query in haystack:
                score += 10
            for token in alias_tokens:
                token = token.lower()
                if token and token in haystack:
                    score += 3
            if obj.get("visible"):
                score += 2
            dist = obj.get("distance") or 999
            if score > 0:
                candidates.append((score, -dist, obj))

        if candidates:
            candidates.sort(reverse=True)
            return candidates[0][2]
        return None

    def _find_receptacle(self, target_cn):
        """根据 LLM 输出的英文/中文位置文本，动态查找当前场景真实 receptacle"""
        if self.controller is None or self.controller.last_event is None:
            return None
        if not target_cn:
            return None

        candidates = []
        for obj in self._get_receptacle_objects():
            score = self._score_receptacle_match(target_cn, obj)
            if score > 0:
                dist = obj.get('distance') or 999
                candidates.append((score, -dist, obj))

        if not candidates:
            return None

        candidates.sort(reverse=True)
        return candidates[0][2]

    def navigate(self, action_key):
        if self.controller is None:
            return {"success": False, "error": "AI2-THOR 未初始化"}
        thor_action = NAV_ACTIONS.get(action_key)
        if not thor_action:
            return {"success": False, "error": "不支持的导航动作: " + action_key}
        try:
            params = NAV_ACTION_PARAMS.get(action_key, {})
            event = self.controller.step(action=thor_action, **params)
            meta = event.metadata or {}
            success = bool(meta.get("lastActionSuccess", False))
            return {
                "success": success, "backend": "ai2thor",
                "action": action_key, "thor_action": thor_action,
                "frame_base64": self.get_current_frame_base64(),
                "agent_pose": self.get_agent_pose(),
                "visible_objects": self.list_pickupable_objects(12),
                "error": meta.get("errorMessage") if not success else None,
            }
        except Exception as e:
            self.last_error = str(e)
            return {"success": False, "error": str(e)}

    def generate_demo_navigation_trace(self, commands=None):
        if self.controller is None:
            return []
        trace = []
        for action_key in ["rotate_right", "move_ahead", "rotate_left", "move_ahead"]:
            result = self.navigate(action_key)
            result["demo_reason"] = "探索导航 " + action_key
            trace.append(result)
            if not result.get("success"):
                break
        return trace


_adapter_instance = None

def get_ai2thor_adapter():
    global _adapter_instance
    if _adapter_instance is None:
        _adapter_instance = AI2THORAdapter()
    return _adapter_instance
