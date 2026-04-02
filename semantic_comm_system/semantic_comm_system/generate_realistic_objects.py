"""
生成更真实的3D风格厨房物品图片
使用PIL绘制更精细的3D效果物品
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import math

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'images', 'objects')
os.makedirs(OUT_DIR, exist_ok=True)

SIZE = 128  # 更大的尺寸以获得更好的细节


def create_gradient(draw, bbox, color_top, color_bottom, direction='vertical'):
    """创建渐变效果"""
    x0, y0, x1, y1 = bbox
    if direction == 'vertical':
        for y in range(y0, y1):
            ratio = (y - y0) / max(1, (y1 - y0))
            r = int(color_top[0] + (color_bottom[0] - color_top[0]) * ratio)
            g = int(color_top[1] + (color_bottom[1] - color_top[1]) * ratio)
            b = int(color_top[2] + (color_bottom[2] - color_top[2]) * ratio)
            draw.line([(x0, y), (x1, y)], fill=(r, g, b, 255))


def draw_pan(img, draw):
    """平底锅 - 3D效果"""
    # 锅身 - 椭圆形
    draw.ellipse([20, 40, 108, 95], fill=(60, 60, 65, 255))
    draw.ellipse([22, 42, 106, 90], fill=(75, 75, 80, 255))
    # 高光
    draw.ellipse([35, 48, 85, 72], fill=(90, 90, 95, 255))
    draw.ellipse([40, 52, 70, 62], fill=(110, 110, 115, 200))
    # 手柄
    draw.rounded_rectangle([85, 58, 125, 70], radius=3, fill=(50, 45, 40, 255))
    draw.rounded_rectangle([87, 60, 123, 68], radius=2, fill=(65, 58, 52, 255))
    # 手柄高光
    draw.line([(90, 62), (120, 62)], fill=(80, 72, 65, 200), width=1)


def draw_pot(img, draw):
    """汤锅 - 3D效果"""
    # 锅身
    draw.rounded_rectangle([25, 45, 103, 105], radius=5, fill=(180, 185, 190, 255))
    draw.rounded_rectangle([28, 48, 100, 102], radius=4, fill=(195, 200, 205, 255))
    # 高光条
    draw.rounded_rectangle([35, 50, 42, 98], radius=2, fill=(215, 220, 225, 180))
    # 锅盖
    draw.ellipse([22, 35, 106, 55], fill=(190, 195, 200, 255))
    draw.ellipse([25, 37, 103, 52], fill=(205, 210, 215, 255))
    # 锅盖把手
    draw.ellipse([56, 28, 72, 40], fill=(60, 55, 50, 255))
    draw.ellipse([58, 30, 70, 38], fill=(75, 70, 65, 255))
    # 手柄
    draw.rounded_rectangle([5, 65, 25, 75], radius=3, fill=(170, 175, 180, 255))
    draw.rounded_rectangle([103, 65, 123, 75], radius=3, fill=(170, 175, 180, 255))


def draw_bowl(img, draw):
    """碗 - 3D效果"""
    # 碗身外部
    draw.ellipse([20, 50, 108, 105], fill=(230, 225, 215, 255))
    # 碗身内部（深色）
    draw.ellipse([25, 40, 103, 75], fill=(240, 235, 225, 255))
    draw.ellipse([30, 43, 98, 70], fill=(250, 248, 240, 255))
    # 碗底阴影
    draw.ellipse([45, 98, 83, 108], fill=(200, 195, 185, 255))
    # 碗边高光
    draw.arc([23, 42, 105, 73], 200, 340, fill=(255, 255, 255, 200), width=2)


def draw_knife(img, draw):
    """菜刀 - 3D效果"""
    # 刀刃 - 梯形
    points = [(20, 40), (95, 35), (95, 75), (20, 80)]
    draw.polygon(points, fill=(200, 205, 210, 255))
    # 刀刃高光
    points_hl = [(25, 42), (90, 38), (90, 55), (25, 58)]
    draw.polygon(points_hl, fill=(220, 225, 230, 200))
    # 刀刃边缘
    draw.line([(20, 80), (95, 75)], fill=(150, 155, 160, 255), width=2)
    # 刀柄
    draw.rounded_rectangle([95, 42, 125, 72], radius=4, fill=(100, 65, 35, 255))
    draw.rounded_rectangle([97, 44, 123, 70], radius=3, fill=(120, 80, 45, 255))
    # 刀柄铆钉
    draw.ellipse([104, 53, 110, 59], fill=(180, 185, 190, 255))
    draw.ellipse([114, 53, 120, 59], fill=(180, 185, 190, 255))


def draw_cutting_board(img, draw):
    """砧板 - 3D效果"""
    # 主体
    draw.rounded_rectangle([15, 35, 110, 100], radius=8, fill=(190, 155, 110, 255))
    draw.rounded_rectangle([18, 38, 107, 97], radius=6, fill=(210, 175, 130, 255))
    # 木纹
    for y in range(42, 94, 8):
        draw.line([(22, y), (104, y)], fill=(195, 160, 115, 150), width=1)
    # 高光
    draw.rounded_rectangle([22, 40, 50, 95], radius=4, fill=(220, 185, 140, 100))
    # 手柄孔
    draw.ellipse([95, 60, 105, 75], fill=(170, 135, 90, 255))
    draw.ellipse([97, 62, 103, 73], fill=(150, 115, 70, 255))


def draw_spice(img, draw):
    """调料瓶 - 3D效果"""
    # 瓶身
    draw.rounded_rectangle([40, 40, 88, 105], radius=5, fill=(200, 160, 100, 255))
    draw.rounded_rectangle([43, 43, 85, 102], radius=4, fill=(220, 180, 120, 255))
    # 标签
    draw.rounded_rectangle([45, 60, 83, 85], radius=3, fill=(255, 250, 240, 255))
    draw.rounded_rectangle([50, 65, 78, 80], radius=2, fill=(200, 160, 100, 200))
    # 瓶盖
    draw.rounded_rectangle([42, 30, 86, 42], radius=4, fill=(80, 60, 40, 255))
    draw.rounded_rectangle([44, 32, 84, 40], radius=3, fill=(100, 75, 50, 255))
    # 高光
    draw.rounded_rectangle([48, 45, 55, 95], radius=2, fill=(235, 195, 135, 150))


def draw_spatula(img, draw):
    """锅铲 - 3D效果"""
    # 铲面
    draw.rounded_rectangle([20, 25, 65, 60], radius=8, fill=(180, 185, 190, 255))
    draw.rounded_rectangle([23, 28, 62, 57], radius=6, fill=(195, 200, 205, 255))
    # 铲面开槽
    for i in range(3):
        x = 30 + i * 10
        draw.rounded_rectangle([x, 35, x+5, 50], radius=2, fill=(160, 165, 170, 255))
    # 手柄
    draw.rounded_rectangle([38, 58, 52, 115], radius=3, fill=(100, 70, 40, 255))
    draw.rounded_rectangle([40, 60, 50, 113], radius=2, fill=(120, 85, 50, 255))
    # 高光
    draw.line([(42, 62), (42, 110)], fill=(140, 100, 65, 200), width=1)


def draw_dish_cloth(img, draw):
    """抹布 - 3D效果"""
    # 折叠的抹布
    draw.rounded_rectangle([18, 45, 110, 95], radius=6, fill=(180, 210, 230, 255))
    draw.rounded_rectangle([20, 47, 108, 93], radius=5, fill=(195, 225, 245, 255))
    # 条纹
    for x in range(25, 105, 12):
        draw.rounded_rectangle([x, 50, x+5, 90], radius=2, fill=(160, 195, 220, 200))
    # 褶皱阴影
    draw.rounded_rectangle([55, 48, 75, 92], radius=3, fill=(175, 210, 235, 150))
    # 高光
    draw.rounded_rectangle([25, 50, 50, 65], radius=3, fill=(210, 238, 255, 120))


def draw_egg(img, draw):
    """鸡蛋 - 3D效果"""
    # 蛋体
    draw.ellipse([35, 28, 93, 100], fill=(240, 230, 215, 255))
    # 高光
    draw.ellipse([45, 38, 72, 65], fill=(250, 242, 230, 255))
    draw.ellipse([50, 42, 62, 55], fill=(255, 250, 242, 200))
    # 阴影
    draw.ellipse([40, 80, 88, 102], fill=(225, 215, 200, 150))


def draw_tomato(img, draw):
    """番茄 - 3D效果"""
    # 主体
    draw.ellipse([25, 35, 103, 105], fill=(210, 45, 35, 255))
    # 高光
    draw.ellipse([35, 42, 70, 70], fill=(230, 70, 55, 255))
    draw.ellipse([42, 48, 58, 60], fill=(245, 100, 85, 200))
    # 顶部凹陷
    draw.ellipse([50, 30, 78, 42], fill=(195, 40, 30, 255))
    # 叶子
    points = [(64, 30), (55, 22), (64, 28), (72, 20), (64, 28)]
    draw.polygon([(58, 28), (50, 18), (64, 25), (78, 18), (70, 28)], fill=(60, 140, 45, 255))
    draw.polygon([(60, 30), (54, 22), (64, 27), (74, 22), (68, 30)], fill=(75, 160, 55, 255))


def draw_cup(img, draw):
    """马克杯 - 3D效果"""
    # 杯身
    draw.rounded_rectangle([30, 30, 85, 100], radius=5, fill=(230, 235, 240, 255))
    draw.rounded_rectangle([33, 33, 82, 97], radius=4, fill=(240, 245, 250, 255))
    # 杯口内部
    draw.ellipse([32, 25, 84, 42], fill=(220, 225, 230, 255))
    draw.ellipse([35, 27, 81, 40], fill=(180, 140, 100, 255))  # 咖啡色液面
    # 手柄
    draw.arc([78, 45, 108, 85], -60, 60, fill=(220, 225, 230, 255), width=8)
    draw.arc([80, 47, 106, 83], -55, 55, fill=(235, 240, 245, 255), width=4)
    # 高光
    draw.rounded_rectangle([38, 35, 48, 90], radius=2, fill=(248, 252, 255, 130))


def draw_sponge(img, draw):
    """海绵 - 3D效果"""
    # 主体
    draw.rounded_rectangle([25, 45, 103, 95], radius=10, fill=(240, 210, 60, 255))
    draw.rounded_rectangle([28, 48, 100, 92], radius=8, fill=(250, 225, 80, 255))
    # 气孔纹理
    for i in range(8):
        x = 35 + (i % 4) * 16
        y = 55 + (i // 4) * 18
        draw.ellipse([x, y, x+6, y+6], fill=(230, 200, 50, 200))
    # 绿色底部
    draw.rounded_rectangle([25, 82, 103, 95], radius=5, fill=(60, 160, 80, 255))
    draw.rounded_rectangle([28, 84, 100, 93], radius=4, fill=(75, 180, 95, 255))
    # 高光
    draw.rounded_rectangle([32, 50, 55, 60], radius=3, fill=(255, 240, 110, 150))


def draw_ladle(img, draw):
    """汤勺 - 3D效果"""
    # 勺头
    draw.ellipse([20, 25, 75, 70], fill=(180, 185, 190, 255))
    draw.ellipse([25, 30, 70, 65], fill=(195, 200, 205, 255))
    # 勺内凹陷
    draw.ellipse([30, 33, 65, 60], fill=(170, 175, 180, 255))
    draw.ellipse([35, 38, 58, 52], fill=(185, 190, 195, 200))
    # 手柄
    draw.rounded_rectangle([42, 65, 56, 120], radius=3, fill=(175, 180, 185, 255))
    draw.rounded_rectangle([44, 67, 54, 118], radius=2, fill=(190, 195, 200, 255))
    # 高光
    draw.line([(46, 70), (46, 115)], fill=(210, 215, 220, 200), width=1)


def draw_apple(img, draw):
    """苹果 - 3D效果"""
    # 主体
    draw.ellipse([28, 35, 100, 105], fill=(195, 30, 25, 255))
    # 高光
    draw.ellipse([38, 42, 72, 72], fill=(220, 55, 45, 255))
    draw.ellipse([45, 48, 60, 60], fill=(240, 90, 75, 200))
    # 顶部凹陷
    draw.ellipse([52, 32, 76, 42], fill=(180, 25, 20, 255))
    # 茎
    draw.rounded_rectangle([60, 20, 66, 36], radius=2, fill=(100, 70, 40, 255))
    # 叶子
    draw.polygon([(66, 25), (85, 15), (80, 28)], fill=(60, 140, 45, 255))
    draw.polygon([(67, 26), (82, 18), (78, 27)], fill=(75, 160, 55, 255))


def draw_plate(img, draw):
    """盘子 - 3D效果"""
    # 盘子外圈
    draw.ellipse([15, 40, 113, 100], fill=(230, 230, 235, 255))
    # 盘子内圈
    draw.ellipse([25, 48, 103, 92], fill=(240, 240, 245, 255))
    # 盘子中心
    draw.ellipse([35, 55, 93, 85], fill=(248, 248, 252, 255))
    # 高光
    draw.arc([20, 43, 108, 95], 200, 340, fill=(255, 255, 255, 200), width=2)
    # 边缘阴影
    draw.arc([15, 40, 113, 100], 20, 160, fill=(210, 210, 215, 200), width=1)


# 生成所有物品
objects = {
    'pan': draw_pan,
    'pot': draw_pot,
    'bowl': draw_bowl,
    'knife': draw_knife,
    'cutting_board': draw_cutting_board,
    'spice': draw_spice,
    'spatula': draw_spatula,
    'dish_cloth': draw_dish_cloth,
    'egg': draw_egg,
    'tomato': draw_tomato,
    'cup': draw_cup,
    'sponge': draw_sponge,
    'ladle': draw_ladle,
    'apple': draw_apple,
    'plate': draw_plate,
}

for name, draw_func in objects.items():
    img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, 'RGBA')
    draw_func(img, d)
    
    # 添加轻微阴影效果
    shadow = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow, 'RGBA')
    shadow_draw.ellipse([25, 95, 103, 115], fill=(0, 0, 0, 40))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=4))
    
    # 合成
    final = Image.alpha_composite(shadow, img)
    final.save(os.path.join(OUT_DIR, f'{name}.png'), 'PNG')
    print(f"Generated: {name}.png ({SIZE}x{SIZE})")

print(f"\nAll {len(objects)} objects generated in {OUT_DIR}")
