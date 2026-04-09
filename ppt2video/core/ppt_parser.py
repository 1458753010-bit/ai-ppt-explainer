import os
import shutil
import subprocess
import time
from pptx import Presentation
# from pdf2image import convert_from_path # 不需要了
# from PIL import Image # 不需要了

class PPTParser:
    def __init__(self, ppt_path):
        self.ppt_path = os.path.abspath(ppt_path) # 确保绝对路径
        self.ppt_name = os.path.splitext(os.path.basename(ppt_path))[0]
        self.prs = Presentation(ppt_path)
        
    def extract_text(self):
        """
        提取PPT每页的文字内容
        返回: list of dict, 每个元素包含 'page', 'title', 'content'
        """
        slides_content = []
        for i, slide in enumerate(self.prs.slides):
            text_content = []
            title = ""
            
            # 尝试获取标题
            if slide.shapes.title:
                title = slide.shapes.title.text
            
            # 获取所有文本框内容
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    # 避免重复添加标题
                    if shape == slide.shapes.title:
                        continue
                    text_content.append(shape.text)
            
            slides_content.append({
                "page": i + 1,
                "title": title,
                "content": "\n".join(text_content)
            })
        return slides_content

    @staticmethod
    def check_dependencies():
        """检查依赖是否安装"""
        missing = []
        
        # 检查是否安装了 PowerPoint (通过 win32com)
        try:
            import win32com.client
            try:
                # 尝试初始化 PowerPoint 应用对象
                # 只要没报错就说明 COM 接口可用
                # 不需要真的启动可见窗口
                pass
            except Exception:
                # 这种情况比较少见，通常 import 成功就差不多了
                pass
        except ImportError:
            missing.append("pywin32 (Python库) - 用于调用 PowerPoint")

        # 简单的检查 PowerPoint 进程是否存在可能不准确，主要依赖 pywin32 调用结果
        # 但我们可以在 convert_to_images 里捕获错误

        return missing

    def convert_to_images(self, output_dir):
        """
        将PPT转换为图片 (使用 Microsoft PowerPoint)
        """
        import win32com.client
        
        print(f"正在使用 PowerPoint 将 {self.ppt_path} 转换为图片...")
        
        # 确保输出目录存在
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        powerpoint = None
        presentation = None
        
        try:
            # 初始化 PowerPoint 应用程序
            # CoInitialize 可以在多线程环境下确保 COM 正常工作
            # pythoncom.CoInitialize() 
            
            powerpoint = win32com.client.Dispatch("PowerPoint.Application")
            # 设置不可见 (有些版本可能无效，依然会弹出窗口)
            # powerpoint.Visible = False # 在某些Office版本中，设为False会导致Export出错
            
            # 打开演示文稿 (ReadOnly=True, Untitled=False, WithWindow=False)
            presentation = powerpoint.Presentations.Open(self.ppt_path, True, False, False)
            
            # 遍历幻灯片并导出
            image_paths = []
            for i, slide in enumerate(presentation.Slides):
                image_name = f"{self.ppt_name}_page_{i+1}.png"
                image_path = os.path.join(output_dir, image_name)
                
                # Export 方法: Path, FilterName, ScaleWidth, ScaleHeight
                # 1920x1080
                slide.Export(image_path, "PNG", 1920, 1080)
                image_paths.append(image_path)
                
            return image_paths
            
        except Exception as e:
            print(f"PowerPoint 转换失败: {e}")
            return []
            
        finally:
            # 清理资源
            if presentation:
                try:
                    presentation.Close()
                except:
                    pass
            if powerpoint:
                try:
                    # 如果我们启动了 PowerPoint，是否要关闭它？
                    # 如果用户原本就打开了 PowerPoint，关闭可能会影响用户体验
                    # 这里选择 Quit，假设是专门为任务启动的
                    # powerpoint.Quit() 
                    pass
                except:
                    pass

if __name__ == "__main__":
    # 测试代码
    pass
