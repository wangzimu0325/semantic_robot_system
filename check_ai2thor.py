import os
os.environ['DISPLAY'] = ':99'
try:
    from ai2thor.controller import Controller
    print('Controller import OK')
except Exception as e:
    print('Controller import FAILED:', e)

try:
    import ai2thor
    print('ai2thor version:', ai2thor.__version__)
except Exception as e:
    print('ai2thor import FAILED:', e)
