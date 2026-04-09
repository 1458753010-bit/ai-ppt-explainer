import sys
print(f"Python版本: {sys.version}")
print(f"Python路径: {sys.path}")

try:
    import pptx
    print(f"python-pptx版本: {pptx.__version__}")
except ImportError as e:
    print(f"无法导入pptx模块: {e}")

try:
    import win32com
    print("win32com模块已安装")
except ImportError as e:
    print(f"无法导入win32com模块: {e}")

try:
    import openai
    print("openai模块已安装")
except ImportError as e:
    print(f"无法导入openai模块: {e}")

try:
    import edge_tts
    print("edge_tts模块已安装")
except ImportError as e:
    print(f"无法导入edge_tts模块: {e}")

try:
    from mutagen.mp3 import MP3
    print("mutagen模块已安装")
except ImportError as e:
    print(f"无法导入mutagen模块: {e}")

try:
    import requests
    print("requests模块已安装")
except ImportError as e:
    print(f"无法导入requests模块: {e}")
