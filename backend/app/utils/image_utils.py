"""
이미지 유틸리티 - 영수증 이미지 리사이징 및 최적화
5MB 제한을 맞추기 위한 압축 처리
"""
import os
import io
import logging
from pathlib import Path
from typing import Tuple

logger = logging.getLogger(__name__)

MAX_SIZE_MB = 5
MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024
MAX_DIMENSION = 2048  # 최대 해상도 (px)


def resize_and_compress_image(
    input_path: str,
    output_path: str,
    max_size_bytes: int = MAX_SIZE_BYTES,
    max_dimension: int = MAX_DIMENSION,
) -> Tuple[str, int]:
    """
    이미지를 리사이징/압축하여 다우오피스 API 5MB 제한을 충족시킵니다.
    Returns: (output_path, file_size_bytes)
    """
    try:
        from PIL import Image, ExifTags

        img = Image.open(input_path)

        # EXIF 회전 보정
        try:
            for orientation in ExifTags.TAGS.keys():
                if ExifTags.TAGS[orientation] == "Orientation":
                    break
            exif = img._getexif()
            if exif:
                orientation_value = exif.get(orientation)
                rotations = {3: 180, 6: 270, 8: 90}
                if orientation_value in rotations:
                    img = img.rotate(rotations[orientation_value], expand=True)
        except Exception:
            pass  # EXIF 없는 이미지 무시

        # RGBA → RGB 변환
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        # 해상도 축소
        w, h = img.size
        if w > max_dimension or h > max_dimension:
            ratio = min(max_dimension / w, max_dimension / h)
            new_size = (int(w * ratio), int(h * ratio))
            img = img.resize(new_size, Image.LANCZOS)
            logger.info(f"이미지 리사이징: {w}x{h} → {new_size[0]}x{new_size[1]}")

        # 품질 조정으로 용량 맞추기
        quality = 90
        while quality >= 30:
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=quality, optimize=True)
            size = buf.tell()
            if size <= max_size_bytes:
                break
            quality -= 10

        buf.seek(0)
        with open(output_path, "wb") as f:
            f.write(buf.read())

        final_size = os.path.getsize(output_path)
        logger.info(f"이미지 압축 완료: {final_size / 1024:.1f}KB (품질: {quality})")
        return output_path, final_size

    except ImportError:
        logger.warning("Pillow 미설치. 원본 파일 그대로 사용.")
        import shutil
        shutil.copy2(input_path, output_path)
        return output_path, os.path.getsize(output_path)
    except Exception as e:
        logger.error(f"이미지 처리 실패: {str(e)}")
        raise


def is_valid_image(file_path: str) -> bool:
    """업로드된 파일이 유효한 이미지인지 확인"""
    allowed_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"}
    ext = Path(file_path).suffix.lower()
    return ext in allowed_extensions
