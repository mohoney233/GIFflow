"""
图片处理修复器
修复JPEG转换错误和缩放卡死问题
"""

from PIL import Image
import io
import gc
import threading
import time
from typing import Tuple, Optional

class ImageProcessingFixer:
    """图片处理修复器"""
    
    @staticmethod
    def safe_convert_for_jpeg(image: Image.Image) -> Image.Image:
        """安全地转换图片为JPEG兼容格式"""
        try:
            # 如果已经是RGB模式，直接返回
            if image.mode == 'RGB':
                return image
            
            # 处理不同的颜色模式
            if image.mode in ('RGBA', 'LA'):
                # 有透明通道，需要合成到白色背景
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'RGBA':
                    background.paste(image, mask=image.split()[-1])
                elif image.mode == 'LA':
                    # LA模式转换
                    rgb_image = image.convert('RGB')
                    alpha = image.split()[-1]
                    background.paste(rgb_image, mask=alpha)
                return background
                
            elif image.mode == 'P':
                # 调色板模式，检查是否有透明度
                if 'transparency' in image.info:
                    # 有透明度，转为RGBA再处理
                    rgba_image = image.convert('RGBA')
                    return ImageProcessingFixer.safe_convert_for_jpeg(rgba_image)
                else:
                    # 无透明度，直接转RGB
                    return image.convert('RGB')
                    
            elif image.mode in ('L', 'GRAYSCALE'):
                # 灰度图像转RGB
                return image.convert('RGB')
                
            elif image.mode == '1':
                # 黑白图像转RGB
                return image.convert('RGB')
                
            else:
                # 其他模式尝试直接转RGB
                return image.convert('RGB')
                
        except Exception as e:
            print(f"图片模式转换失败 ({image.mode}): {e}")
            # 最后的回退方案：强制创建RGB图像
            try:
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode in ('RGBA', 'LA', 'P'):
                    # 尝试直接转换并粘贴
                    converted = image.convert('RGB')
                    rgb_image.paste(converted)
                return rgb_image
            except:
                # 完全失败，返回纯白图像
                return Image.new('RGB', (100, 100), (255, 255, 255))
    
    @staticmethod
    def safe_resize_image(image: Image.Image, target_size: Tuple[int, int], 
                         max_pixels: int = 50000000) -> Optional[Image.Image]:
        """安全地调整图片大小，防止内存溢出"""
        try:
            # 检查目标尺寸是否合理
            target_pixels = target_size[0] * target_size[1]
            
            if target_pixels > max_pixels:
                print(f"目标尺寸过大 ({target_pixels} 像素)，限制到 {max_pixels}")
                # 重新计算合理的尺寸
                scale = (max_pixels / target_pixels) ** 0.5
                target_size = (
                    int(target_size[0] * scale),
                    int(target_size[1] * scale)
                )
            
            # 检查原图尺寸
            original_pixels = image.size[0] * image.size[1]
            
            # 如果原图就很大，分步骤缩放
            if original_pixels > max_pixels * 4:
                print("原图过大，执行分步缩放...")
                
                # 第一步：快速缩放到中等尺寸
                intermediate_scale = (max_pixels * 2 / original_pixels) ** 0.5
                intermediate_size = (
                    int(image.size[0] * intermediate_scale),
                    int(image.size[1] * intermediate_scale)
                )
                
                # 使用较快的缩放算法
                intermediate_image = image.resize(intermediate_size, Image.Resampling.NEAREST)
                
                # 强制垃圾回收
                gc.collect()
                
                # 第二步：精细缩放到目标尺寸
                final_image = intermediate_image.resize(target_size, Image.Resampling.LANCZOS)
                
                # 清理中间图片
                del intermediate_image
                gc.collect()
                
                return final_image
            else:
                # 正常缩放
                return image.resize(target_size, Image.Resampling.LANCZOS)
                
        except Exception as e:
            print(f"图片缩放失败: {e}")
            return None
    
    @staticmethod
    def safe_image_compress(image: Image.Image, format_name: str, quality: int = 85, 
                           optimize: bool = True) -> Tuple[Optional[Image.Image], int]:
        """安全地压缩图片"""
        try:
            # 预处理图片
            processed_image = image.copy()
            
            # 根据格式处理
            if format_name.upper() == 'JPEG':
                processed_image = ImageProcessingFixer.safe_convert_for_jpeg(processed_image)
            elif format_name.upper() == 'PNG':
                # PNG支持所有模式，但RGBA更好
                if processed_image.mode not in ('RGB', 'RGBA', 'L', 'LA'):
                    if 'transparency' in processed_image.info:
                        processed_image = processed_image.convert('RGBA')
                    else:
                        processed_image = processed_image.convert('RGB')
            elif format_name.upper() == 'WEBP':
                # WebP支持RGB和RGBA
                if processed_image.mode not in ('RGB', 'RGBA'):
                    if 'transparency' in processed_image.info or processed_image.mode in ('RGBA', 'LA'):
                        processed_image = processed_image.convert('RGBA')
                    else:
                        processed_image = processed_image.convert('RGB')
            elif format_name.upper() == 'GIF':
                # GIF特殊处理
                if processed_image.mode not in ('P', 'RGB'):
                    if processed_image.mode in ('RGBA', 'LA'):
                        # 有透明度，需要保持
                        processed_image = processed_image.convert('RGBA')
                    else:
                        processed_image = processed_image.convert('RGB')
            
            # 保存到内存
            buffer = io.BytesIO()
            save_kwargs = {'format': format_name}
            
            if format_name.upper() in ['JPEG', 'WEBP']:
                save_kwargs['quality'] = quality
                save_kwargs['optimize'] = optimize
            elif format_name.upper() == 'PNG':
                save_kwargs['optimize'] = optimize
            elif format_name.upper() == 'GIF':
                save_kwargs['optimize'] = True
                if processed_image.mode == 'RGB':
                    # RGB转P模式用于GIF
                    processed_image = processed_image.quantize(colors=256)
            
            processed_image.save(buffer, **save_kwargs)
            file_size = buffer.tell()
            
            # 重新加载
            buffer.seek(0)
            compressed_image = Image.open(buffer)
            compressed_image.load()  # 确保数据加载到内存
            
            return compressed_image, file_size
            
        except Exception as e:
            print(f"图片压缩失败: {e}")
            return None, 0
    
    @staticmethod
    def create_timeout_wrapper(func, timeout_seconds: float = 10.0):
        """创建带超时的函数包装器"""
        def wrapper(*args, **kwargs):
            result = [None]
            exception = [None]
            
            def target():
                try:
                    result[0] = func(*args, **kwargs)
                except Exception as e:
                    exception[0] = e
            
            thread = threading.Thread(target=target, daemon=True)
            thread.start()
            thread.join(timeout_seconds)
            
            if thread.is_alive():
                print(f"操作超时 ({timeout_seconds}秒)")
                return None
            
            if exception[0]:
                raise exception[0]
                
            return result[0]
        
        return wrapper

# 便捷函数
def fix_jpeg_conversion_error(image: Image.Image) -> Image.Image:
    """修复JPEG转换错误"""
    return ImageProcessingFixer.safe_convert_for_jpeg(image)

def safe_resize_with_timeout(image: Image.Image, size: Tuple[int, int], timeout: float = 5.0) -> Optional[Image.Image]:
    """带超时的安全缩放"""
    resize_func = ImageProcessingFixer.create_timeout_wrapper(
        ImageProcessingFixer.safe_resize_image, timeout
    )
    return resize_func(image, size)

def safe_compress_with_timeout(image: Image.Image, format_name: str, quality: int = 85, 
                              timeout: float = 10.0) -> Tuple[Optional[Image.Image], int]:
    """带超时的安全压缩"""
    compress_func = ImageProcessingFixer.create_timeout_wrapper(
        ImageProcessingFixer.safe_image_compress, timeout
    )
    result = compress_func(image, format_name, quality)
    return result if result else (None, 0)
