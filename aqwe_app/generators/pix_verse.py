from .base import BaseGenerator
from typing import Dict, List, IO, TYPE_CHECKING, Any, Type, Tuple, Union, Mapping, TypeVar, Callable, Iterator, Optional, Sequence
from uuid import UUID
from pathlib import Path
from abc import abstractmethod
import logging
import re

logger = logging.getLogger(__name__)

class PixVerse(BaseGenerator):
    """Создатель мультиков и анимаций через KIE.ai"""
    
    DEFAULT_MODEL = "pixverse-v7/reference-to-video"
    @staticmethod
    def _is_valid_url(url: str) -> bool:
        """Проверка валидности URL"""
        return bool(url and re.match(r'^https?://.+', url.strip()))

    def generate(
        self,
        prompt: str, # prompt 20000 character
        image1_url: str = "",
        image2_url: str = "",
        image3_url: str = "",
        #video_url: str = "",
        #audio_url: str = "",
        duration: int = 60,
        **kwargs
    ) -> Dict[str, Any]:
        """
            Создать мультик.
        
            Returns:
                Dict с ключами:
                    - success: bool
                    - pix_verse_url: str (если успешно)
                    - error: str (если ошибка)
        """

        # Валидация входных данных
        #if not any([prompt.strip(), reference_image_urls.strip(), first_frame_url.strip(), reference_link_urls.strip(), reference_audio_urls.strip(), reference_video_urls.strip()]):
        #    return {"success": False, "error": "Нужно указать хотя бы один источник данных"}
        
        input_data = {
            "image_references": [
                {
                    "image_url": image1_url.strip(),
                    "ref_name": "image1"
                },
                {
                    "image_url": image2_url.strip(),
                    "ref_name": "image2"
                },
                {
                    "image_url": image3_url.strip(),
                    "ref_name": "image3"
                }
            ],
            #"video_references": [
            #    {
            #        "video_url": video_url.strip(),
            #        "ref_name": "video"
            #    }
            #],
            #"audio_references": [
            #    {
            #        "audio_url": audio_url.strip(),
            #        "ref_name": "audio"
            #    }
            #],
            "prompt": prompt.strip(),
            "duration": duration,
            "quality": "480p",
            "aspect_ratio": "auto",
            "generate_audio_switch": True
        }

        input_data.update({k: v for k, v in kwargs.items() if k not in input_data})
        logger.info(f"Запрос мультика: prompt={prompt[:50]}...")
        # Создание задачи
        task_id = self._create_task(self.DEFAULT_MODEL, input_data)
        if not task_id:
            logger.error("Не удалось создать задачу на рсоздание мультика")
            return {"success": False, "error": "Не удалось создать задачу"}
        
        logger.info(f"Задача создана: task_id={task_id}")
         # Опрос задачи
        result = self._poll_task(task_id)
        if not result:
            logger.error("Задача не выполнена или таймаут")
            return {"success": False, "error": "Задача не выполнена"}
        
        # Извлечение URL с поддержкой разных форматов ответа
        result_urls = (
            result.get('resultUrls') or 
            result.get('outputUrls') or 
            (result.get('data', {}).get('resultUrls') if isinstance(result.get('data'), dict) else None) or
            []
        )
        
        if not result_urls:
            logger.error(f"Нет URL в результате: {result}")
            return {"success": False, "error": "Нет URL в результате"}
        
        # Валидация первого URL
        first_url = result_urls[0].strip() if isinstance(result_urls[0], str) else None
        if not self._is_valid_url(first_url):
            logger.warning(f"Невалидный URL: {first_url}")
            return {"success": False, "error": "Невалидный URL в результате"}
        
        logger.info(f"✅ Мультик создан: {first_url}")
        return {
            "success": True,
            "pix_verse_url": first_url,
            "prompt": prompt,
            "model": self.DEFAULT_MODEL
        }