"""生成一个简洁的机器人夹爪/手图标"""
from PIL import Image, ImageDraw, ImageFilter
import os

SIZE = 80
img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
d = ImageDraw.Draw(img, 'RGBA')

# 夹爪主体 - 银灰色
# 中心连接部分
d.rounded_rectangle([28, 10, 52, 35], radius=4, fill=(180, 185, 195, 255))
d.rounded_rectangle([30, 12, 50, 33], radius=3, fill=(200, 205, 215, 255))

# 顶部连接杆
d.rounded_rectangle([35, 0, 45, 14], radius=3, fill=(150, 155, 165, 255))
d.rounded_rectangle([37, 2, 43, 12], radius=2, fill=(170, 175, 185, 255))

# 左手指
d.polygon([(28, 32), (18, 65), (10, 75), (16, 78), (26, 68), (34, 38)], fill=(170, 175, 185, 255))
d.polygon([(30, 34), (20, 63), (14, 72), (18, 74), (27, 65), (33, 37)], fill=(190, 195, 205, 255))
# 左指尖
d.ellipse([8, 70, 20, 80], fill=(160, 165, 175, 255))

# 右手指
d.polygon([(52, 32), (62, 65), (70, 75), (64, 78), (54, 68), (46, 38)], fill=(170, 175, 185, 255))
d.polygon([(50, 34), (60, 63), (66, 72), (62, 74), (53, 65), (47, 37)], fill=(190, 195, 205, 255))
# 右指尖
d.ellipse([60, 70, 72, 80], fill=(160, 165, 175, 255))

# 中心高光
d.ellipse([34, 16, 46, 28], fill=(210, 215, 225, 200))

# 关节铆钉
d.ellipse([36, 20, 44, 28], fill=(140, 145, 155, 255))
d.ellipse([37, 21, 43, 27], fill=(160, 165, 175, 255))

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'images', 'objects', 'gripper.png')
img.save(out, 'PNG')
print(f"Generated gripper.png at {out}")
