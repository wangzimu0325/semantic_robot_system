"""
生成厨房场景合理的3D风格物品图片
所有物品都是厨房中常见的物品
"""
from PIL import Image, ImageDraw, ImageFont
import os

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'images', 'objects')
os.makedirs(OUT_DIR, exist_ok=True)

def draw_pan(size=80):
    """平底锅"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 锅体
    d.ellipse([10, 25, 65, 70], fill=(60,60,60), outline=(40,40,40), width=2)
    d.ellipse([15, 30, 60, 65], fill=(80,80,80))
    # 锅柄
    d.rounded_rectangle([55, 38, 78, 48], radius=3, fill=(120,80,40), outline=(80,50,20), width=1)
    return img

def draw_pot(size=80):
    """汤锅"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 锅体
    d.rounded_rectangle([12, 30, 68, 70], radius=5, fill=(180,180,190), outline=(120,120,130), width=2)
    # 锅盖
    d.ellipse([10, 22, 70, 42], fill=(190,190,200), outline=(130,130,140), width=2)
    # 锅盖把手
    d.ellipse([35, 18, 45, 26], fill=(60,60,60), outline=(40,40,40), width=1)
    # 把手
    d.rounded_rectangle([2, 42, 14, 50], radius=2, fill=(60,60,60))
    d.rounded_rectangle([66, 42, 78, 50], radius=2, fill=(60,60,60))
    return img

def draw_bowl(size=80):
    """碗"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 碗体
    d.ellipse([10, 30, 70, 70], fill=(240,240,245), outline=(180,180,190), width=2)
    d.ellipse([15, 25, 65, 50], fill=(250,250,255), outline=(190,190,200), width=1)
    # 碗内
    d.ellipse([20, 30, 60, 48], fill=(235,235,240))
    return img

def draw_knife(size=80):
    """菜刀"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 刀刃
    d.polygon([(15, 25), (55, 20), (55, 45), (15, 50)], fill=(200,200,210), outline=(150,150,160))
    # 刀柄
    d.rounded_rectangle([55, 28, 75, 42], radius=3, fill=(100,60,30), outline=(70,40,15), width=1)
    # 铆钉
    d.ellipse([60, 32, 64, 36], fill=(180,180,180))
    d.ellipse([68, 32, 72, 36], fill=(180,180,180))
    return img

def draw_cutting_board(size=80):
    """砧板"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 砧板主体
    d.rounded_rectangle([8, 20, 72, 65], radius=8, fill=(210,180,140), outline=(170,140,100), width=2)
    # 木纹
    d.line([(15, 30), (65, 30)], fill=(190,160,120), width=1)
    d.line([(15, 42), (65, 42)], fill=(190,160,120), width=1)
    d.line([(15, 54), (65, 54)], fill=(190,160,120), width=1)
    # 把手孔
    d.ellipse([60, 22, 70, 32], fill=(0,0,0,0), outline=(170,140,100), width=2)
    return img

def draw_spice_bottle(size=80):
    """调料瓶"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 瓶身
    d.rounded_rectangle([25, 30, 55, 72], radius=4, fill=(180,220,180), outline=(120,170,120), width=2)
    # 瓶颈
    d.rounded_rectangle([30, 20, 50, 32], radius=2, fill=(190,230,190), outline=(130,180,130), width=1)
    # 瓶盖
    d.rounded_rectangle([28, 14, 52, 22], radius=3, fill=(200,60,60), outline=(160,40,40), width=1)
    # 标签
    d.rounded_rectangle([28, 42, 52, 58], radius=2, fill=(255,255,240), outline=(200,200,180))
    return img

def draw_spatula(size=80):
    """锅铲"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 铲头
    d.rounded_rectangle([10, 15, 40, 35], radius=5, fill=(190,190,200), outline=(140,140,150), width=2)
    # 铲柄
    d.rounded_rectangle([35, 22, 75, 30], radius=3, fill=(100,60,30), outline=(70,40,15), width=1)
    # 铲头开槽
    d.line([(16, 22), (34, 22)], fill=(160,160,170), width=1)
    d.line([(16, 28), (34, 28)], fill=(160,160,170), width=1)
    return img

def draw_dish_cloth(size=80):
    """抹布"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 抹布主体（略有褶皱感）
    d.rounded_rectangle([8, 25, 72, 60], radius=5, fill=(100,160,220), outline=(70,120,180), width=2)
    # 条纹
    d.line([(12, 35), (68, 35)], fill=(80,140,200), width=2)
    d.line([(12, 45), (68, 45)], fill=(120,180,240), width=2)
    d.line([(12, 52), (68, 52)], fill=(80,140,200), width=2)
    return img

def draw_egg(size=80):
    """鸡蛋"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 鸡蛋
    d.ellipse([22, 18, 58, 62], fill=(245,235,220), outline=(220,210,190), width=2)
    # 高光
    d.ellipse([32, 28, 42, 38], fill=(255,250,240))
    return img

def draw_tomato(size=80):
    """番茄"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 番茄体
    d.ellipse([15, 22, 65, 68], fill=(220,50,30), outline=(180,30,15), width=2)
    # 高光
    d.ellipse([25, 30, 38, 42], fill=(240,80,60))
    # 蒂
    d.polygon([(35, 24), (40, 18), (45, 24)], fill=(50,140,50))
    d.polygon([(30, 22), (35, 16), (38, 22)], fill=(60,150,60))
    d.polygon([(42, 22), (45, 16), (50, 22)], fill=(60,150,60))
    return img

def draw_cup(size=80):
    """水杯"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 杯身
    d.rounded_rectangle([20, 20, 52, 68], radius=3, fill=(230,230,240), outline=(180,180,190), width=2)
    # 把手
    d.arc([48, 32, 66, 56], start=-60, end=60, fill=(180,180,190), width=3)
    # 杯口
    d.ellipse([18, 16, 54, 28], fill=(240,240,250), outline=(180,180,190), width=1)
    # 水
    d.rounded_rectangle([22, 30, 50, 66], radius=2, fill=(180,220,250))
    return img

def draw_sponge(size=80):
    """海绵"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 海绵主体
    d.rounded_rectangle([12, 28, 68, 58], radius=6, fill=(240,220,60), outline=(210,190,30), width=2)
    # 气孔
    for x, y in [(22,36),(35,34),(48,38),(28,48),(42,46),(55,44),(20,44),(50,50)]:
        d.ellipse([x, y, x+4, y+4], fill=(220,200,40))
    return img

def draw_ladle(size=80):
    """汤勺"""
    img = Image.new('RGBA', (size, size), (0,0,0,0))
    d = ImageDraw.Draw(img)
    # 勺头
    d.ellipse([10, 20, 40, 48], fill=(190,190,200), outline=(150,150,160), width=2)
    d.ellipse([15, 24, 35, 42], fill=(170,170,180))
    # 勺柄
    d.rounded_rectangle([35, 30, 75, 38], radius=2, fill=(190,190,200), outline=(150,150,160), width=1)
    return img

# 生成所有厨房物品
objects = {
    'pan': draw_pan,
    'pot': draw_pot,
    'bowl': draw_bowl,
    'knife': draw_knife,
    'cutting_board': draw_cutting_board,
    'spice': draw_spice_bottle,
    'spatula': draw_spatula,
    'dish_cloth': draw_dish_cloth,
    'egg': draw_egg,
    'tomato': draw_tomato,
    'cup': draw_cup,
    'sponge': draw_sponge,
    'ladle': draw_ladle,
}

for name, draw_func in objects.items():
    img = draw_func(80)
    path = os.path.join(OUT_DIR, f'{name}.png')
    img.save(path)
    print(f'Generated: {path}')

print(f'\nTotal: {len(objects)} kitchen objects generated')
