from .base import BaseGenerator
from typing import Dict, List, IO, TYPE_CHECKING, Any, Type, Tuple, Union, Mapping, TypeVar, Callable, Iterator, Optional, Sequence
from uuid import UUID
from pathlib import Path
from abc import abstractmethod

class GptSvg(BaseGenerator):
    """Генератор векторов через KIE.ai"""
    
    DEFAULT_MODEL = "gpt-image-2-6/sunburst-image-to-image"
    
    def generate(
        self,
        prompt: str,
        input_urls: list, # prompt 32000 character
        **kwargs
    ) -> Dict[str, Any]:
        """
        Сгенерировать вектор по промпту или изображению.
        
        Returns:
            Dict с ключами:
            - success: bool
            - gpt_svg_url: str (если успешно)
            - error: str (если ошибка)
        """
        input_data = {
            "prompt": prompt,
            "input_urls": input_urls,
            "aspect_ratio": "auto",
            "resolution": "4K",
            "quality": "high",
            "background": "auto",
            "output_format": "svg",
            "complexity": "high",
            "moderation": "low"
        }
        input_data.update(kwargs)
        
        task_id = self._create_task(self.DEFAULT_MODEL, input_data)
        if not task_id:
            return {"success": False, "error": "Не удалось создать задачу"}
        
        result = self._poll_task(task_id)
        if not result:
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
        
        logger.info(f"✅ Изображение отредактировано: {result_urls}")
        
        return {
            "success": True,
            "gpt_svg_url": result_urls,
            "prompt": prompt,
            "model": self.DEFAULT_MODEL
        }