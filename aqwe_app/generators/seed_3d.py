from .base import BaseGenerator
from typing import Dict, List, IO, TYPE_CHECKING, Any, Type, Tuple, Union, Mapping, TypeVar, Callable, Iterator, Optional, Sequence
from uuid import UUID
from pathlib import Path
from abc import abstractmethod
import logging
import re

logger = logging.getLogger(__name__)

class Seed3D(BaseGenerator):
    """Создатель 3D моделей через KIE.ai"""
    
    DEFAULT_MODEL = "bytedance/seed3d-3-0-image-to-3d"
    @staticmethod
    def _is_valid_url(url: str) -> bool:
        """Проверка валидности URL"""
        return bool(url and re.match(r'^https?://.+', url.strip()))

    def generate(
        self,
        front_image_url: str = "",
        back_image_url: str = "",
        left_image_url: str = "",
        right_image_url: str = "",
        top_image_url: str = "",
        bottom_image_url: str = "",
        **kwargs
    ) -> Dict[str, Any]:
        """
            Создание несколько изображений.
        
            Returns:
                Dict с ключами:
                    - success: bool
                    - seed_3d_url: str (если успешно)
                    - error: str (если ошибка)
        """

        # Валидация входных данных
        #if not any([prompt.strip()]):
        #    return {"success": False, "error": "Нужно указать хотя бы один источник данных"}
        
        input_data = {
            "geometry_quality": "high",
            "geometry_detail": "micro",
            "file_format": "glb",
            "front_image_url": front_image_url.strip(),
            "back_image_url": back_image_url.strip(),
            "left_image_url": left_image_url.strip(),
            "right_image_url": right_image_url.strip(),
            "top_image_url": top_image_url.strip(),
            "bottom_image_url": bottom_image_url.strip(),
            "texture": True,
            "texture_resolution": "8k"
        }

        input_data.update({k: v for k, v in kwargs.items() if k not in input_data})
        logger.info(f"Запрос 3d модели: front_image={front_image_url[:50]}...")
        # Создание задачи
        task_id = self._create_task(self.DEFAULT_MODEL, input_data)
        if not task_id:
            logger.error("Не удалось создать задачу на Создание 3д модели")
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
        #first_url = result_urls.strip() if isinstance(result_urls, str) else None
        #if not self._is_valid_url(first_url):
        #    logger.warning(f"Невалидный URL: {first_url}")
        #    return {"success": False, "error": "Невалидный URL в результате"}
        
        logger.info(f"✅ 3Д модель создана: {result_urls}")
        return {
            "success": True,
            "seed_3d_url": result_urls,
            "model": self.DEFAULT_MODEL
        }