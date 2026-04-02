"""
生成AI2-THOR风格的3D物体渲染图
使用PIL绘制带阴影和高光的仿真物体
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

OUTPUT_DIR = "static/images/objects"
os.makedirs(OUTPUT_DIR, exist_ok=True)

SIZE = 80  # 物体图片尺寸

def create_object_image(name, draw_func, filename):
    """创建带透明背景的物体图片"""
    img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_func(draw, img)
    img.save(os.path.join(OUTPUT_DIR, filename))
    print(f"Generated: {filename}")

def draw_mug(draw, img):
    """红色马克杯"""
    # 杯身
    draw.ellipse([18, 55, 52, 68], fill=(180, 40, 40), outline=(140, 30, 30))
    draw.rectangle([18, 25, 52, 60], fill=(200, 50, 50), outline=(160, 40, 40))
    draw.ellipse([18, 20, 52, 33], fill=(220, 70, 70), outline=(160, 40, 40))
    # 杯把
    draw.arc([48, 30, 68, 55], 270, 90, fill=(160, 40, 40), width=4)
    # 高光
    draw.line([25, 28, 25, 55], fill=(240, 120, 120), width=2)

def draw_apple(draw, img):
    """红苹果"""
    # 苹果身体
    draw.ellipse([15, 22, 65, 70], fill=(200, 30, 30), outline=(160, 20, 20))
    # 高光
    draw.ellipse([25, 30, 40, 42], fill=(230, 80, 80, 150))
    # 茎
    draw.line([40, 22, 42, 12], fill=(100, 70, 30), width=3)
    # 叶子
    draw.ellipse([42, 10, 56, 22], fill=(60, 140, 40))

def draw_book(draw, img):
    """蓝色书本"""
    # 书脊
    draw.rectangle([15, 18, 22, 65], fill=(30, 60, 140))
    # 书面
    draw.polygon([(22, 18), (62, 22), (62, 68), (22, 65)], fill=(40, 80, 180), outline=(30, 60, 140))
    # 书页
    draw.polygon([(22, 20), (60, 24), (60, 66), (22, 63)], fill=(245, 240, 230))
    # 封面装饰
    draw.rectangle([28, 30, 55, 34], fill=(40, 80, 180))
    draw.rectangle([28, 38, 50, 41], fill=(40, 80, 180))

def draw_plate(draw, img):
    """白色盘子"""
    # 盘子外圈
    draw.ellipse([10, 25, 70, 65], fill=(230, 230, 235), outline=(200, 200, 205))
    # 盘子内圈
    draw.ellipse([18, 30, 62, 60], fill=(245, 245, 248), outline=(215, 215, 220))
    # 高光
    draw.arc([22, 33, 50, 50], 200, 320, fill=(255, 255, 255), width=2)

def draw_bottle(draw, img):
    """绿色水瓶"""
    # 瓶身
    draw.rectangle([28, 30, 52, 68], fill=(40, 150, 80), outline=(30, 120, 60))
    draw.ellipse([28, 62, 52, 72], fill=(35, 130, 70))
    # 瓶颈
    draw.rectangle([34, 12, 46, 32], fill=(45, 160, 85), outline=(30, 120, 60))
    # 瓶盖
    draw.rectangle([32, 8, 48, 14], fill=(60, 60, 60))
    # 高光
    draw.line([33, 32, 33, 65], fill=(80, 200, 120), width=2)
    # 标签
    draw.rectangle([30, 40, 50, 55], fill=(240, 240, 240))

def draw_remote(draw, img):
    """电视遥控器"""
    # 遥控器身体
    draw.rounded_rectangle([25, 10, 55, 70], radius=6, fill=(50, 50, 55), outline=(30, 30, 35))
    # 按钮
    draw.ellipse([35, 16, 45, 26], fill=(200, 40, 40))  # 电源键
    draw.rectangle([30, 32, 38, 38], fill=(80, 80, 85))
    draw.rectangle([42, 32, 50, 38], fill=(80, 80, 85))
    draw.rectangle([30, 42, 38, 48], fill=(80, 80, 85))
    draw.rectangle([42, 42, 50, 48], fill=(80, 80, 85))
    draw.rectangle([30, 52, 50, 56], fill=(80, 80, 85))

def draw_pen(draw, img):
    """钢笔"""
    # 笔身
    draw.polygon([(30, 65), (35, 15), (45, 15), (50, 65)], fill=(25, 25, 80), outline=(15, 15, 60))
    # 笔尖
    draw.polygon([(35, 15), (40, 5), (45, 15)], fill=(200, 180, 50))
    # 笔夹
    draw.rectangle([48, 20, 52, 45], fill=(180, 170, 50), outline=(150, 140, 40))
    # 高光
    draw.line([36, 20, 38, 60], fill=(50, 50, 120), width=1)

def draw_towel(draw, img):
    """毛巾"""
    # 折叠的毛巾
    draw.rounded_rectangle([10, 30, 70, 55], radius=3, fill=(180, 210, 230), outline=(150, 180, 200))
    draw.rounded_rectangle([12, 35, 68, 50], radius=2, fill=(190, 220, 240))
    # 条纹
    for y in range(37, 49, 4):
        draw.line([15, y, 65, y], fill=(160, 195, 220), width=1)
    # 折叠线
    draw.line([40, 30, 40, 55], fill=(160, 190, 210), width=1)

def draw_watch(draw, img):
    """手表"""
    # 表带
    draw.rounded_rectangle([30, 8, 50, 28], radius=3, fill=(60, 50, 40))
    draw.rounded_rectangle([30, 52, 50, 72], radius=3, fill=(60, 50, 40))
    # 表盘
    draw.ellipse([22, 25, 58, 58], fill=(220, 220, 225), outline=(180, 175, 160))
    draw.ellipse([25, 28, 55, 55], fill=(240, 240, 245), outline=(200, 195, 185))
    # 表针
    draw.line([40, 42, 40, 32], fill=(30, 30, 30), width=2)
    draw.line([40, 42, 48, 42], fill=(30, 30, 30), width=1)
    # 表冠
    draw.rectangle([56, 38, 62, 44], fill=(180, 175, 160))

def draw_shirt(draw, img):
    """浅色衬衫"""
    # 衬衫身体
    draw.polygon([(20, 25), (35, 18), (45, 18), (60, 25), (58, 68), (22, 68)], 
                 fill=(220, 230, 240), outline=(190, 200, 210))
    # 领子
    draw.polygon([(35, 18), (40, 25), (45, 18)], fill=(230, 240, 248), outline=(190, 200, 210))
    # 袖子
    draw.polygon([(20, 25), (8, 38), (15, 42), (24, 32)], fill=(215, 225, 235), outline=(190, 200, 210))
    draw.polygon([(60, 25), (72, 38), (65, 42), (56, 32)], fill=(215, 225, 235), outline=(190, 200, 210))
    # 纽扣
    for y in range(30, 65, 10):
        draw.ellipse([38, y, 42, y+4], fill=(180, 185, 190))

def draw_keys(draw, img):
    """钥匙串"""
    # 钥匙环
    draw.ellipse([28, 12, 52, 35], outline=(200, 180, 50), width=3)
    # 钥匙1
    draw.rectangle([35, 33, 39, 58], fill=(200, 180, 50))
    draw.rectangle([32, 55, 42, 60], fill=(200, 180, 50))
    draw.rectangle([32, 48, 40, 52], fill=(200, 180, 50))
    # 钥匙2
    draw.rectangle([43, 33, 47, 55], fill=(180, 180, 185))
    draw.rectangle([40, 52, 50, 56], fill=(180, 180, 185))

def draw_tissue(draw, img):
    """纸巾盒"""
    # 盒身
    draw.polygon([(10, 35), (20, 28), (70, 28), (60, 35)], fill=(100, 170, 210))
    draw.rectangle([10, 35, 60, 65], fill=(80, 150, 200), outline=(60, 130, 180))
    draw.polygon([(60, 35), (70, 28), (70, 58), (60, 65)], fill=(70, 140, 190))
    # 纸巾口
    draw.ellipse([22, 30, 48, 42], fill=(245, 245, 245))
    # 纸巾
    draw.polygon([(30, 32), (35, 18), (40, 32)], fill=(250, 250, 250))

def draw_robot_arm(draw, img):
    """机械臂"""
    # 基座
    draw.ellipse([25, 58, 55, 72], fill=(100, 100, 105), outline=(70, 70, 75))
    # 第一关节
    draw.rectangle([35, 40, 45, 62], fill=(200, 200, 205), outline=(170, 170, 175))
    draw.ellipse([32, 37, 48, 47], fill=(180, 180, 185), outline=(150, 150, 155))
    # 第二关节
    draw.polygon([(38, 40), (30, 18), (36, 16), (44, 38)], fill=(200, 200, 205), outline=(170, 170, 175))
    draw.ellipse([27, 12, 39, 22], fill=(180, 180, 185), outline=(150, 150, 155))
    # 夹爪
    draw.line([30, 14, 22, 6], fill=(160, 160, 165), width=3)
    draw.line([36, 14, 28, 6], fill=(160, 160, 165), width=3)
    # 关节点
    draw.ellipse([37, 42, 43, 48], fill=(60, 130, 200))
    draw.ellipse([30, 15, 36, 21], fill=(60, 130, 200))

# 生成所有物体
objects = [
    ("红色马克杯", draw_mug, "mug.png"),
    ("红苹果", draw_apple, "apple.png"),
    ("蓝色书本", draw_book, "book.png"),
    ("白色盘子", draw_plate, "plate.png"),
    ("绿色水瓶", draw_bottle, "bottle.png"),
    ("遥控器", draw_remote, "remote.png"),
    ("钢笔", draw_pen, "pen.png"),
    ("蓝色毛巾", draw_towel, "towel.png"),
    ("手表", draw_watch, "watch.png"),
    ("浅色衬衫", draw_shirt, "shirt.png"),
    ("钥匙串", draw_keys, "keys.png"),
    ("纸巾盒", draw_tissue, "tissue.png"),
    ("机械臂", draw_robot_arm, "robot_arm.png"),
]

for name, func, filename in objects:
    create_object_image(name, func, filename)

print(f"\nAll {len(objects)} objects generated successfully!")
