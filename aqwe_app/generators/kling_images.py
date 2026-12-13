from .base import BaseGenerator
from typing import Dict, List, IO, TYPE_CHECKING, Any, Type, Tuple, Union, Mapping, TypeVar, Callable, Iterator, Optional, Sequence
from uuid import UUID
from pathlib import Path
from abc import abstractmethod
import logging
import re

logger = logging.getLogger(__name__)

class KlingImages(BaseGenerator):
    """Создатель изображений через KIE.ai"""
    
    DEFAULT_MODEL = "kling-4-0/image"
    @staticmethod
    def _is_valid_url(url: str) -> bool:
        """Проверка валидности URL"""
        return bool(url and re.match(r'^https?://.+', url.strip()))

    def generate(
        self,
        prompt: str, # prompt 5000 character
        image_urls: list,
        elements: str = "",
        count: int = 4,
        **kwargs
    ) -> Dict[str, Any]:
        """
            Создание несколько изображений.
        
            Returns:
                Dict с ключами:
                    - success: bool
                    - kling_images_url: str (если успешно)
                    - error: str (если ошибка)
        """

        # Валидация входных данных
        if not any([prompt.strip()]):
            return {"success": False, "error": "Нужно указать хотя бы один источник данных"}
        
        input_data = {
            "prompt": prompt.strip(),
            "image_urls": image_urls,
            "mode": "series",
            "elements": elements.strip(),
            "resolution": "8k",
            "aspect_ratio": "1:1",
            "count": count
        }

        input_data.update({k: v for k, v in kwargs.items() if k not in input_data})
        logger.info(f"Запрос изображения: prompt={prompt[:50]}...")
        # Создание задачи
        task_id = self._create_task(self.DEFAULT_MODEL, input_data)
        if not task_id:
            logger.error("Не удалось создать задачу на Создание изображения")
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
        
        logger.info(f"✅ Изображения создано: {result_urls}")
        return {
            "success": True,
            "kling_images_url": result_urls,
            "prompt": prompt,
            "model": self.DEFAULT_MODEL
        }