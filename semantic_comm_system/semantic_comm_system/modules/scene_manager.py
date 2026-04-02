"""
AI2-THOR仿真场景管理模块
多场景支持：厨房/客厅/书房/卧室，每次初始化随机选择一个场景
"""

import os
import random
import json
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional


# 厨房场景配置 - 容器区域坐标根据真实图片精确设定
SCENE_CONFIG = {
    'name': '厨房 (AI2-THOR FloorPlan3)',
    'floor_plan': 'FloorPlan3',
    'scene_image': 'kitchen_counter.jpg',
    'containers': {
        '灶台上':   {'x': 55, 'y': 55, 'w': 32, 'h': 28},
        '砧板旁':   {'x': 14, 'y': 42, 'w': 30, 'h': 24},
        '水槽边':   {'x': 17, 'y': 24, 'w': 18, 'h': 20},
        '右侧台面': {'x': 38, 'y': 32, 'w': 22, 'h': 22},
        '上层搁架': {'x': 42, 'y': 0,  'w': 34, 'h': 18},
        '橱柜台面': {'x': 0,  'y': 58, 'w': 18, 'h': 22},
    },
    'scatter_zones': [
        {'x_min': 18, 'x_max': 36, 'y_min': 68, 'y_max': 82},
        {'x_min': 36, 'x_max': 54, 'y_min': 56, 'y_max': 72},
        {'x_min': 58, 'x_max': 78, 'y_min': 74, 'y_max': 88},
        {'x_min': 24, 'x_max': 58, 'y_min': 84, 'y_max': 95},
    ],
    'robot_start': {'x': 88, 'y': 50},
}

# 多场景配置列表 - 每次初始化随机选择
ALL_SCENE_CONFIGS = [
    # ---- 场景1: 厨房 ----
    {
        'name': '厨房 (FloorPlan3)',
        'floor_plan': 'FloorPlan3',
        'scene_image': 'kitchen_counter.jpg',
        'containers': {
            '灶台上':   {'x': 55, 'y': 55, 'w': 32, 'h': 28},
            '砧板旁':   {'x': 14, 'y': 42, 'w': 30, 'h': 24},
            '水槽边':   {'x': 17, 'y': 24, 'w': 18, 'h': 20},
            '右侧台面': {'x': 38, 'y': 32, 'w': 22, 'h': 22},
            '左侧台面': {'x': 8,  'y': 32, 'w': 20, 'h': 20},
            '上层搁架': {'x': 42, 'y': 0,  'w': 34, 'h': 18},
            '橱柜台面': {'x': 0,  'y': 58, 'w': 18, 'h': 22},
            '冰箱顶部': {'x': 70, 'y': 15, 'w': 20, 'h': 18},
            '微波炉上': {'x': 65, 'y': 35, 'w': 18, 'h': 16},
            '地板':     {'x': 45, 'y': 70, 'w': 25, 'h': 20},
        },
        'scatter_zones': [
            {'x_min': 18, 'x_max': 36, 'y_min': 68, 'y_max': 82},
            {'x_min': 36, 'x_max': 54, 'y_min': 56, 'y_max': 72},
            {'x_min': 58, 'x_max': 78, 'y_min': 74, 'y_max': 88},
            {'x_min': 24, 'x_max': 58, 'y_min': 84, 'y_max': 95},
        ],
        'robot_start': {'x': 88, 'y': 50},
        'objects_pool': 'kitchen',
    },
    # ---- 场景2: 客厅 ----
    {
        'name': '客厅 (FloorPlan201)',
        'floor_plan': 'FloorPlan201',
        'scene_image': 'manipulathor.jpg',
        'containers': {
            '茶几上':   {'x': 28, 'y': 44, 'w': 32, 'h': 24},
            '沙发旁':   {'x': 8,  'y': 30, 'w': 20, 'h': 28},
            '沙发上':   {'x': 15, 'y': 20, 'w': 25, 'h': 22},
            '电视柜':   {'x': 62, 'y': 20, 'w': 28, 'h': 20},
            '电视柜下': {'x': 62, 'y': 42, 'w': 28, 'h': 18},
            '书架':     {'x': 72, 'y': 45, 'w': 22, 'h': 30},
            '窗台':     {'x': 20, 'y': 10, 'w': 26, 'h': 16},
            '角落':     {'x': 5,  'y': 60, 'w': 18, 'h': 20},
            '地板':     {'x': 45, 'y': 70, 'w': 25, 'h': 20},
            '茶几下':   {'x': 28, 'y': 65, 'w': 30, 'h': 18},
        },
        'scatter_zones': [
            {'x_min': 10, 'x_max': 40, 'y_min': 70, 'y_max': 88},
            {'x_min': 40, 'x_max': 70, 'y_min': 65, 'y_max': 85},
            {'x_min': 55, 'x_max': 80, 'y_min': 75, 'y_max': 92},
            {'x_min': 20, 'x_max': 55, 'y_min': 80, 'y_max': 95},
        ],
        'robot_start': {'x': 88, 'y': 50},
        'objects_pool': 'living_room',
    },
    # ---- 场景3: 书房 ----
    {
        'name': '书房 (FloorPlan301)',
        'floor_plan': 'FloorPlan301',
        'scene_image': 'kitchen_views.jpg',
        'containers': {
            '书桌':     {'x': 20, 'y': 38, 'w': 38, 'h': 26},
            '书桌抽屉': {'x': 20, 'y': 65, 'w': 38, 'h': 18},
            '书架':     {'x': 65, 'y': 10, 'w': 28, 'h': 36},
            '书架下层': {'x': 65, 'y': 45, 'w': 28, 'h': 20},
            '抽屉':     {'x': 8,  'y': 55, 'w': 20, 'h': 22},
            '窗台':     {'x': 30, 'y': 8,  'w': 30, 'h': 18},
            '垃圾桶旁': {'x': 72, 'y': 65, 'w': 18, 'h': 20},
            '地板':     {'x': 45, 'y': 75, 'w': 25, 'h': 18},
            '柜子顶部': {'x': 8,  'y': 20, 'w': 18, 'h': 16},
            '角落':     {'x': 75, 'y': 30, 'w': 18, 'h': 20},
        },
        'scatter_zones': [
            {'x_min': 12, 'x_max': 38, 'y_min': 68, 'y_max': 86},
            {'x_min': 38, 'x_max': 64, 'y_min': 65, 'y_max': 82},
            {'x_min': 60, 'x_max': 82, 'y_min': 72, 'y_max': 90},
            {'x_min': 22, 'x_max': 60, 'y_min': 82, 'y_max': 95},
        ],
        'robot_start': {'x': 88, 'y': 50},
        'objects_pool': 'study',
    },
    # ---- 场景4: 卧室 ----
    {
        'name': '卧室 (FloorPlan401)',
        'floor_plan': 'FloorPlan401',
        'scene_image': 'bedroom.png',
        'containers': {
            '床头柜':   {'x': 10, 'y': 35, 'w': 22, 'h': 24},
            '床头柜上': {'x': 10, 'y': 20, 'w': 22, 'h': 18},
            '衣柜':     {'x': 68, 'y': 15, 'w': 26, 'h': 40},
            '衣柜下':   {'x': 68, 'y': 55, 'w': 26, 'h': 18},
            '梳妆台':   {'x': 35, 'y': 20, 'w': 28, 'h': 24},
            '梳妆台下': {'x': 35, 'y': 45, 'w': 28, 'h': 18},
            '床上':     {'x': 15, 'y': 50, 'w': 40, 'h': 28},
            '床下':     {'x': 15, 'y': 78, 'w': 40, 'h': 16},
            '地板':     {'x': 55, 'y': 62, 'w': 30, 'h': 22},
            '窗台':     {'x': 50, 'y': 10, 'w': 25, 'h': 16},
        },
        'scatter_zones': [
            {'x_min': 8,  'x_max': 36, 'y_min': 70, 'y_max': 88},
            {'x_min': 36, 'x_max': 62, 'y_min': 68, 'y_max': 85},
            {'x_min': 58, 'x_max': 82, 'y_min': 72, 'y_max': 90},
            {'x_min': 22, 'x_max': 58, 'y_min': 82, 'y_max': 95},
        ],
        'robot_start': {'x': 88, 'y': 50},
        'objects_pool': 'bedroom',
    },
]

# 客厅物品
LIVING_ROOM_OBJECTS = [
    {'type': 'RemoteControl', 'name': '遥控器', 'color': '黑色', 'category': '电器', 'image': 'mug.png', 'size': {'w': 28, 'h': 32}},
    {'type': 'Book', 'name': '书', 'color': '彩色', 'category': '书籍', 'image': 'book.png', 'size': {'w': 34, 'h': 36}},
    {'type': 'Pillow', 'name': '枕头', 'color': '白色', 'category': '家居', 'image': 'pillow.png', 'size': {'w': 42, 'h': 36}},
    {'type': 'Cup', 'name': '水杯', 'color': '透明', 'category': '餐具', 'image': 'cup.png', 'size': {'w': 30, 'h': 34}},
    {'type': 'Newspaper', 'name': '报纸', 'color': '米色', 'category': '书籍', 'image': 'newspaper.png', 'size': {'w': 40, 'h': 32}},
    {'type': 'Laptop', 'name': '笔记本电脑', 'color': '银色', 'category': '电器', 'image': 'laptop.png', 'size': {'w': 44, 'h': 34}},
    {'type': 'Bottle', 'name': '饮料瓶', 'color': '绿色', 'category': '饮品', 'image': 'bottle.png', 'size': {'w': 26, 'h': 36}},
    {'type': 'Vase', 'name': '花瓶', 'color': '蓝色', 'category': '装饰', 'image': 'vase.png', 'size': {'w': 32, 'h': 42}},
    {'type': 'CreditCard', 'name': '卡片', 'color': '彩色', 'category': '杂物', 'image': 'card.png', 'size': {'w': 26, 'h': 24}},
    {'type': 'Statue', 'name': '摆件', 'color': '金色', 'category': '装饰', 'image': 'statue.png', 'size': {'w': 30, 'h': 38}},
    {'type': 'KeyChain', 'name': '钥匙串', 'color': '银色', 'category': '杂物', 'image': 'keychain.png', 'size': {'w': 24, 'h': 28}},
    {'type': 'Watch', 'name': '手表', 'color': '黑色', 'category': '杂物', 'image': 'watch.png', 'size': {'w': 28, 'h': 30}},
]

# 书房物品
STUDY_OBJECTS = [
    {'type': 'Book', 'name': '书', 'color': '彩色', 'category': '书籍', 'image': 'book.png', 'size': {'w': 34, 'h': 36}},
    {'type': 'Laptop', 'name': '笔记本电脑', 'color': '银色', 'category': '电器', 'image': 'laptop.png', 'size': {'w': 44, 'h': 34}},
    {'type': 'Cup', 'name': '水杯', 'color': '白色', 'category': '餐具', 'image': 'cup.png', 'size': {'w': 30, 'h': 34}},
    {'type': 'Pen', 'name': '钢笔', 'color': '黑色', 'category': '文具', 'image': 'knife.png', 'size': {'w': 22, 'h': 30}},
    {'type': 'Notebook', 'name': '笔记本', 'color': '蓝色', 'category': '文具', 'image': 'newspaper.png', 'size': {'w': 36, 'h': 32}},
    {'type': 'RemoteControl', 'name': '遥控器', 'color': '黑色', 'category': '电器', 'image': 'mug.png', 'size': {'w': 28, 'h': 32}},
    {'type': 'Watch', 'name': '手表', 'color': '黑色', 'category': '杂物', 'image': 'watch.png', 'size': {'w': 28, 'h': 30}},
    {'type': 'KeyChain', 'name': '钥匙串', 'color': '银色', 'category': '杂物', 'image': 'keychain.png', 'size': {'w': 24, 'h': 28}},
    {'type': 'Bottle', 'name': '水瓶', 'color': '透明', 'category': '饮品', 'image': 'bottle.png', 'size': {'w': 26, 'h': 36}},
    {'type': 'TissueBox', 'name': '纸巾盒', 'color': '白色', 'category': '杂物', 'image': 'tissuebox.png', 'size': {'w': 34, 'h': 30}},
]

# 卧室物品
BEDROOM_OBJECTS = [
    {'type': 'Pillow', 'name': '枕头', 'color': '白色', 'category': '家居', 'image': 'pillow.png', 'size': {'w': 42, 'h': 36}},
    {'type': 'Watch', 'name': '手表', 'color': '黑色', 'category': '杂物', 'image': 'watch.png', 'size': {'w': 28, 'h': 30}},
    {'type': 'Book', 'name': '书', 'color': '彩色', 'category': '书籍', 'image': 'book.png', 'size': {'w': 34, 'h': 36}},
    {'type': 'Boots', 'name': '靴子', 'color': '棕色', 'category': '衣物', 'image': 'boots.png', 'size': {'w': 40, 'h': 38}},
    {'type': 'KeyChain', 'name': '钥匙串', 'color': '银色', 'category': '杂物', 'image': 'keychain.png', 'size': {'w': 24, 'h': 28}},
    {'type': 'Laptop', 'name': '笔记本电脑', 'color': '银色', 'category': '电器', 'image': 'laptop.png', 'size': {'w': 44, 'h': 34}},
    {'type': 'TissueBox', 'name': '纸巾盒', 'color': '白色', 'category': '杂物', 'image': 'tissuebox.png', 'size': {'w': 34, 'h': 30}},
    {'type': 'Cup', 'name': '水杯', 'color': '白色', 'category': '餐具', 'image': 'cup.png', 'size': {'w': 30, 'h': 34}},
    {'type': 'Vase', 'name': '花瓶', 'color': '蓝色', 'category': '装饰', 'image': 'vase.png', 'size': {'w': 32, 'h': 42}},
    {'type': 'CreditCard', 'name': '卡片', 'color': '彩色', 'category': '杂物', 'image': 'card.png', 'size': {'w': 26, 'h': 24}},
]

OBJECTS_POOL_MAP = {
    'kitchen': None,        # 用原有 KITCHEN_OBJECTS
    'living_room': None,    # 下面赋值
    'study': None,
    'bedroom': None,
}

# 赋值（避免在定义前引用）
OBJECTS_POOL_MAP['kitchen'] = None       # 在 initialize_scene 内用 KITCHEN_OBJECTS
OBJECTS_POOL_MAP['living_room'] = 'LIVING_ROOM'
OBJECTS_POOL_MAP['study'] = 'STUDY'
OBJECTS_POOL_MAP['bedroom'] = 'BEDROOM'


# 厨房场景合理物品 - 只包含厨房中常见的物品
KITCHEN_OBJECTS = [
    {
        'type': 'Mug', 'name': '马克杯', 'color': '白色',
        'category': '餐具', 'image': 'mug.png',
        'size': {'w': 36, 'h': 36},
    },
    {
        'type': 'Apple', 'name': '红苹果', 'color': '红色',
        'category': '食材', 'image': 'apple.png',
        'size': {'w': 32, 'h': 32},
    },
    {
        'type': 'Plate', 'name': '白色盘子', 'color': '白色',
        'category': '餐具', 'image': 'plate.png',
        'size': {'w': 38, 'h': 38},
    },
    {
        'type': 'Bottle', 'name': '水瓶', 'color': '绿色',
        'category': '饮品', 'image': 'bottle.png',
        'size': {'w': 28, 'h': 36},
    },
    {
        'type': 'Pan', 'name': '平底锅', 'color': '黑色',
        'category': '炂具', 'image': 'pan.png',
        'size': {'w': 42, 'h': 42},
    },
    {
        'type': 'Pot', 'name': '汤锅', 'color': '银色',
        'category': '炂具', 'image': 'pot.png',
        'size': {'w': 42, 'h': 42},
    },
    {
        'type': 'Bowl', 'name': '碗', 'color': '白色',
        'category': '餐具', 'image': 'bowl.png',
        'size': {'w': 36, 'h': 36},
    },
    {
        'type': 'Knife', 'name': '菜刀', 'color': '银色',
        'category': '厨具', 'image': 'knife.png',
        'size': {'w': 38, 'h': 34},
    },
    {
        'type': 'CuttingBoard', 'name': '砧板', 'color': '木色',
        'category': '厨具', 'image': 'cutting_board.png',
        'size': {'w': 42, 'h': 38},
    },
    {
        'type': 'SpiceBottle', 'name': '调料瓶', 'color': '绿色',
        'category': '调料', 'image': 'spice.png',
        'size': {'w': 28, 'h': 36},
    },
    {
        'type': 'Spatula', 'name': '锅铲', 'color': '银色',
        'category': '厨具', 'image': 'spatula.png',
        'size': {'w': 38, 'h': 34},
    },
    {
        'type': 'DishCloth', 'name': '抹布', 'color': '蓝色',
        'category': '清洁用品', 'image': 'dish_cloth.png',
        'size': {'w': 40, 'h': 32},
    },
    {
        'type': 'Egg', 'name': '鸡蛋', 'color': '白色',
        'category': '食材', 'image': 'egg.png',
        'size': {'w': 28, 'h': 32},
    },
    {
        'type': 'Tomato', 'name': '番茄', 'color': '红色',
        'category': '食材', 'image': 'tomato.png',
        'size': {'w': 32, 'h': 34},
    },
    {
        'type': 'Cup', 'name': '水杯', 'color': '透明',
        'category': '餐具', 'image': 'cup.png',
        'size': {'w': 32, 'h': 36},
    },
    {
        'type': 'Sponge', 'name': '海绵', 'color': '黄色',
        'category': '清洁用品', 'image': 'sponge.png',
        'size': {'w': 34, 'h': 30},
    },
    {
        'type': 'Ladle', 'name': '汤勺', 'color': '银色',
        'category': '厨具', 'image': 'ladle.png',
        'size': {'w': 38, 'h': 34},
    },
]


# 偏好预设 - 厨房场景合理的分类规则
PREFERENCE_PRESETS = {
    'kitchen_tidy': {
        'name': '厨房整理模式',
        'description': '食材放砧板旁，炊具放灶台上，餐具放右侧台面，清洁用品放水槽边',
        'rules': [
            {'category': '食材', 'target': '砧板旁', 'action': 'pick_and_place'},
            {'category': '炊具', 'target': '灶台上', 'action': 'pick_and_place'},
            {'category': '餐具', 'target': '右侧台面', 'action': 'pick_and_place'},
            {'category': '厨具', 'target': '砧板旁', 'action': 'pick_and_place'},
            {'category': '饮品', 'target': '右侧台面', 'action': 'pick_and_place'},
            {'category': '调料', 'target': '上层搁架', 'action': 'pick_and_place'},
            {'category': '清洁用品', 'target': '水槽边', 'action': 'pick_and_place'},
        ],
    },
    'cooking_prep': {
        'name': '烹饪准备模式',
        'description': '食材和厨具放砧板旁备用，炊具放灶台上，调料放灶台旁，餐具收纳',
        'rules': [
            {'category': '食材', 'target': '砧板旁', 'action': 'pick_and_place'},
            {'category': '炊具', 'target': '灶台上', 'action': 'pick_and_place'},
            {'category': '厨具', 'target': '砧板旁', 'action': 'pick_and_place'},
            {'category': '调料', 'target': '灶台上', 'action': 'pick_and_place'},
            {'category': '餐具', 'target': '橱柜台面', 'action': 'pick_and_place'},
            {'category': '饮品', 'target': '橱柜台面', 'action': 'pick_and_place'},
            {'category': '清洁用品', 'target': '水槽边', 'action': 'pick_and_place'},
        ],
    },
    'clean_mode': {
        'name': '清洁整理模式',
        'description': '餐具和清洁用品放水槽边清洗，食材放上层搁架保存，炊具放橱柜台面',
        'rules': [
            {'category': '餐具', 'target': '水槽边', 'action': 'pick_and_place'},
            {'category': '清洁用品', 'target': '水槽边', 'action': 'pick_and_place'},
            {'category': '食材', 'target': '上层搁架', 'action': 'pick_and_place'},
            {'category': '炊具', 'target': '橱柜台面', 'action': 'pick_and_place'},
            {'category': '厨具', 'target': '橱柜台面', 'action': 'pick_and_place'},
            {'category': '调料', 'target': '上层搁架', 'action': 'pick_and_place'},
            {'category': '饮品', 'target': '右侧台面', 'action': 'pick_and_place'},
        ],
    },
    'custom': {
        'name': '自定义偏好',
        'description': '由大模型根据场景自动决策物品放置位置',
        'rules': [],
    },
}


@dataclass
class ObjectState:
    obj_id: str
    obj_type: str
    name: str
    color: str
    category: str
    image: str
    size: Dict[str, int]
    position: Dict[str, float]
    target_container: Optional[str] = None
    is_placed: bool = False
    is_held: bool = False


@dataclass
class RobotState:
    position: Dict[str, float] = field(default_factory=lambda: {'x': 50, 'y': 92})
    holding_object: Optional[str] = None
    is_moving: bool = False
    arm_state: str = 'idle'


@dataclass
class SceneState:
    room_name: str = ''
    floor_plan: str = ''
    scene_image: str = ''
    containers: Dict = field(default_factory=dict)
    objects: List[ObjectState] = field(default_factory=list)
    robot: RobotState = field(default_factory=RobotState)
    step_count: int = 0
    start_time: float = 0
    current_preset: str = 'kitchen_tidy'
    action_log: List[Dict] = field(default_factory=list)


class SceneManager:
    def __init__(self):
        self.scene = SceneState()
        self.is_initialized = False

    def initialize_scene(self, num_objects=10, scene_type='random'):
        # 根据 scene_type 选择场景
        scene_map = {
            'kitchen':     next((s for s in ALL_SCENE_CONFIGS if 'FloorPlan3)' in s['name']), ALL_SCENE_CONFIGS[0]),
            'living_room': next((s for s in ALL_SCENE_CONFIGS if '客厅' in s['name']), ALL_SCENE_CONFIGS[1]),
            'study':       next((s for s in ALL_SCENE_CONFIGS if '书房' in s['name']), ALL_SCENE_CONFIGS[2]),
            'bedroom':     next((s for s in ALL_SCENE_CONFIGS if '卧室' in s['name']), ALL_SCENE_CONFIGS[3]),
        }
        if scene_type in scene_map:
            config = scene_map[scene_type]
        else:
            config = random.choice(ALL_SCENE_CONFIGS)
        pool_key = config.get('objects_pool', 'kitchen')
        if pool_key == 'living_room':
            pool = LIVING_ROOM_OBJECTS
        elif pool_key == 'study':
            pool = STUDY_OBJECTS
        elif pool_key == 'bedroom':
            pool = BEDROOM_OBJECTS
        else:
            pool = KITCHEN_OBJECTS

        self.scene = SceneState(
            room_name=config['name'],
            floor_plan=config['floor_plan'],
            scene_image=config['scene_image'],
            containers=config['containers'],
            start_time=time.time(),
        )

        selected = random.sample(pool, min(num_objects, len(pool)))
        zones = config['scatter_zones']

        for i, obj_tmpl in enumerate(selected):
            zone = zones[i % len(zones)]
            pos_x = random.uniform(zone['x_min'], zone['x_max'])
            pos_y = random.uniform(zone['y_min'], zone['y_max'])

            obj = ObjectState(
                obj_id=f"obj_{i}",
                obj_type=obj_tmpl['type'],
                name=obj_tmpl['name'],
                color=obj_tmpl['color'],
                category=obj_tmpl['category'],
                image=obj_tmpl['image'],
                size=obj_tmpl['size'],
                position={'x': round(pos_x, 1), 'y': round(pos_y, 1)},
            )
            self.scene.objects.append(obj)

        self.scene.robot = RobotState(position=dict(config['robot_start']))
        self.is_initialized = True
        self._log_action('initialize', f'初始化: {config["name"]}, {len(self.scene.objects)} 个物品')
        return self.get_scene_state()

    def get_scene_state(self):
        objects_data = []
        for obj in self.scene.objects:
            objects_data.append({
                'id': obj.obj_id,
                'type': obj.obj_type,
                'name': obj.name,
                'color': obj.color,
                'category': obj.category,
                'image': obj.image,
                'size': obj.size,
                'position': obj.position,
                'target_container': obj.target_container,
                'is_placed': obj.is_placed,
                'is_held': obj.is_held,
            })

        return {
            'room_name': self.scene.room_name,
            'floor_plan': self.scene.floor_plan,
            'scene_image': self.scene.scene_image,
            'containers': self.scene.containers,
            'objects': objects_data,
            'robot': {
                'position': self.scene.robot.position,
                'holding_object': self.scene.robot.holding_object,
                'is_moving': self.scene.robot.is_moving,
                'arm_state': self.scene.robot.arm_state,
            },
            'step_count': self.scene.step_count,
            'total_objects': len(self.scene.objects),
            'placed_objects': sum(1 for o in self.scene.objects if o.is_placed),
            'remaining_objects': sum(1 for o in self.scene.objects if not o.is_placed),
            'is_initialized': self.is_initialized,
            'current_preset': self.scene.current_preset,
        }

    def get_preference_presets(self):
        result = {}
        for key, preset in PREFERENCE_PRESETS.items():
            result[key] = {
                'name': preset['name'],
                'description': preset['description'],
            }
        return result

    def set_preset(self, preset_key):
        self.scene.current_preset = preset_key

    def get_detected_objects(self):
        return [
            {'name': obj.name, 'color': obj.color, 'category': obj.category, 'position': obj.position}
            for obj in self.scene.objects if not obj.is_placed
        ]

    def get_scene_description(self):
        unplaced = [obj for obj in self.scene.objects if not obj.is_placed]
        placed = [obj for obj in self.scene.objects if obj.is_placed]
        desc = f"当前在{self.scene.room_name}中，"
        if unplaced:
            items = ", ".join([f"{o.name}" for o in unplaced])
            desc += f"待整理物品: {items}。"
        if placed:
            items = ", ".join([f"{o.name}已放到{o.target_container}" for o in placed])
            desc += f"已整理: {items}。"
        containers = ", ".join(self.scene.containers.keys())
        desc += f"可用放置位置: {containers}。"
        return desc

    def execute_command(self, command):
        """执行控制指令 - 物品精准落在目标容器区域内"""
        item_name = command.get('item', '')
        target_location = command.get('target_location', '')

        target_obj = None
        for obj in self.scene.objects:
            if obj.name == item_name and not obj.is_placed:
                target_obj = obj
                break

        if target_obj is None:
            return {'success': False, 'message': f'未找到物品: {item_name}', 'animation': None}

        container_info = self.scene.containers.get(target_location)
        if container_info:
            # 在容器矩形区域内精准落位
            cx = container_info['x']
            cy = container_info['y']
            cw = container_info['w']
            ch = container_info['h']
            # 在容器区域内随机偏移（保证在区域内，留边距）
            margin = 3
            target_pos = {
                'x': round(cx + random.uniform(margin, cw - margin), 1),
                'y': round(cy + random.uniform(margin, ch - margin), 1),
            }
        else:
            target_pos = {'x': 50, 'y': 30}

        animation = {
            'object_id': target_obj.obj_id,
            'object_name': target_obj.name,
            'object_image': target_obj.image,
            'from_position': dict(target_obj.position),
            'to_position': target_pos,
            'target_container': target_location,
            'container_rect': container_info,
            'robot_path': [
                dict(self.scene.robot.position),
                dict(target_obj.position),
                target_pos,
            ],
            'duration_ms': 2500,
        }

        target_obj.position = target_pos
        target_obj.target_container = target_location
        target_obj.is_placed = True
        self.scene.step_count += 1
        self.scene.robot.position = target_pos

        self._log_action('place', f'将 {target_obj.name} 放到 {target_location}')

        return {
            'success': True,
            'message': f'将 {target_obj.name} 放到 {target_location}',
            'animation': animation,
            'scene_state': self.get_scene_state()
        }

    def get_action_log(self):
        return self.scene.action_log

    def _log_action(self, action_type, description):
        self.scene.action_log.append({
            'type': action_type,
            'description': description,
            'timestamp': time.time(),
            'step': self.scene.step_count
        })

    def reset(self):
        self.scene = SceneState()
        self.is_initialized = False


_manager_instance = None

def get_scene_manager():
    global _manager_instance
    if _manager_instance is None:
        _manager_instance = SceneManager()
    return _manager_instance
