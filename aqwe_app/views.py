import os
import io
import requests
import stripe
import logging
import json
import uuid
import base64
import numpy as np
import re
import time
import hashlib
import httpx
from django.conf import settings
from django.http import JsonResponse
from django.http import HttpResponse
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils import timezone
from datetime import timedelta, datetime
from django.utils.decorators import method_decorator
from django.utils import decorators
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators import csrf
from django.views.decorators.http import require_GET
from django.views.decorators import http
from typing import Dict, List, IO, TYPE_CHECKING, Any, Type, Tuple, Union, Mapping, TypeVar, Callable, Iterator, Optional, Sequence
from uuid import UUID
from pathlib import Path
from abc import abstractmethod
from .models import Advice, UserHistory
from .serializers import AdviceSerializer, UserHistorySerializer
from .utils import send_advice_email
from rest_framework import views
from rest_framework.views import APIView
from rest_framework import response
from rest_framework.response import Response
from rest_framework import decorators
from rest_framework.decorators import permission_classes
from rest_framework.decorators import api_view
from rest_framework import permissions
from rest_framework.permissions import AllowAny
from rest_framework import status
from rest_framework import status as http_status
from rest_framework import viewsets
from PyPDF2 import _reader
from PyPDF2._reader import PdfReader
#from PyPDF2 import PdfReader
#from PIL import Image
from PIL.Image import Image
from io import BytesIO
from huggingface_hub import InferenceClient
#from huggingface_hub import InferenceApi
#from huggingface_hub import HfApi
from huggingface_hub import hf_api
from huggingface_hub.hf_api import HfApi
from huggingface_hub import inference_api
from huggingface_hub.inference_api import InferenceApi
#from openai import _client
from openai._client import OpenAI
#from openai import OpenAI
from .agent import SimpleAgent
from .smartagent.smart_agent import SmartAgent
from .generators.image_generator import ImageGenerator
from .generators.code_generator import CodeGenerator
from .generators.video_generator import VideoGenerator
from .generators.voice_generator import VoiceGenerator
from .generators.liveimage_generator import LiveimageGenerator
from .generators.character_generator import CharacterGenerator
from .generators.instrumental_generator import InstrumentalGenerator
from .generators.image_edit import ImageEdit
from .generators.flux_gen import FluxGen
from .generators.minimax_gen import MinimaxGen
from .generators.wan_gen import WanGen
from .generators.vidu_gen import ViduGen
from .generators.seedance_gen import SeedanceGen
from .generators.muse_gen import MuseGen
from .generators.geminitts_gen import GeminittsGen
from .generators.omnihuman_gen import OmnihumanGen
from .generators.volcengine_gen import VolcengineGen
from .generators.google_nano import GoogleNano
from .generators.longcat_avatar import LongcatAvatar
from .generators.happy_wan import HappyWan
from .generators.ltx_video import LtxVideo
from .generators.kling_images import KlingImages
from .generators.kling_page import KlingPage
from .generators.kie_upscaler import KieUpscaler
from .generators.gpt_svg import GptSvg
from .generators.gpt_gif import GptGif
from .generators.seed_3d import Seed3D
from .generators.pix_verse import PixVerse
from .agents.agent_gpt import AgentGpt
from .agents.agent_cla import AgentCla
from .agents.agent_gem import AgentGem
from .agents.teacher_agent import TeacherAgent
from .agents.self_improve import SelfImproveLoop
from .agents.integrator_agent import IntegratorAgent
from .agents.tool_manager_agent import ToolManagerAgent
from .agents.director_agent import DirectorAgent
from .agents.composer_agent import ComposerAgent
from .agents.insider_agent import InsiderAgent
from .agents.marketer_agent import MarketerAgent
from .agents.investor_agent import InvestorAgent
from .agents.freelancer_agent import FreelancerAgent
from .analytics import log_interaction, get_stats, track_journey
from .agents.web_fetch import web_fetch
from .agents.web_search import web_search
from .agents.wikipedia_search import search_by_wikipedia
from .agents.functionsforagents.read_file import read_file
from .agents.functionsforagents.edit_file import edit_file
from .agents.functionsforagents.git_commit import git_commit
from .agents.functionsforagents.save_to_memory import save_to_memory
from .agents.functionsforagents.recall_memory import recall_memory
from .agents.functionsforagents.create_task import create_task
from .agents.functionsforagents.record_in_diary import record_in_diary
from .agents.functionsforagents.send_email import send_email
from .agents.functionsforagents.detect_emotion import detect_emotion
from .agents.functionsforagents.check_wellbeing import check_wellbeing
from .agents.search_internet import search_internet
from .agents.journalist_agent import JournalistAgent
from .agents.content_maker_agent import ContentMakerAgent
from .agents.auditor_checker_agent import AuditorCheckerAgent
from .agents.partner_representative_agent import PartnerRepresentativeAgent
from .agents.lead_manager_agent import LeadManagerAgent
from .agents.manager_briefcase_assets_agent import ManagerBriefcaseAssetsAgent
from .agents.seller_dealer_agent import SellerDealerAgent
from .agents.author_agent import AuthorAgent
from .agents.registry import get_all_agents
from .agents.registry import get_description_agent
from .agents.tools import get_all_tools
from .check_network_connection import check_network_connection
from .api_client import APIClient
from .cycle_manager import CycleManager
from .project_inspector import ProjectInspector, project_inspect_and_verify
from .file_navigator import list_directory, find_files
from .code_sandbox import python_sandbox
from .semantic_memory import semantic_memory_recall
from .live_canvas import LiveMultimodalWorkspace
from django.core.mail import send_mail
from .agents.functionsforagents.task_registry import create_task_registry, update_status, _rewrite_status_line
from stripe.checkout._session import Session
from stripe._request_options import RequestOptions
from stripe._stripe_object import StripeObject
from stripe.checkout._session_line_item_service import SessionLineItemService

logger = logging.getLogger(__name__)
@method_decorator(csrf_exempt, name='dispatch')
@permission_classes([AllowAny])

def poll_kie_task(taskid: str, key: str, check_url: str, max_duration: int = 900):
    """
    Опрос задачи KIE.ai с экспоненциальной задержкой
    max_duration: секунд (по доке: 600-900 сек = 10-15 мин)
    """
    
    start_time = time.time()
    elapsed = 0
    attempt = 0
    
    while elapsed < max_duration:
        attempt += 1
        
        if elapsed < 30:
            sleep_time = 5
        elif elapsed < 120:
            sleep_time = 10
        else:
            sleep_time = 30
        
        try:
            check_response = requests.get(
                url=check_url,
                params={"taskId": taskid},
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}"
                },
                timeout=30
            )
            checkwork = check_response.json()
            state = checkwork.get('data', {}).get('state')
            
            logger.info(f"Попытка {attempt} ({elapsed}с): статус={state}")
            
            if state == 'success':
                result_json_str = checkwork.get('data', {}).get('resultJson', '{}')
                result_data = json.loads(result_json_str)
                result_urls = result_data.get('resultUrls', [])
                
                if result_urls:
                    return result_urls[0].strip()
                else:
                    logger.error("resultUrls пустой в success-ответе")
                    return None
                    
            elif state == 'fail':
                fail_code = checkwork.get('data', {}).get('failCode')
                fail_msg = checkwork.get('data', {}).get('failMsg')
                logger.error(f"Задача не выполнена: code={fail_code}, msg={fail_msg}")
                return None
                
        except requests.Timeout:
            logger.warning(f"Таймаут запроса на попытке {attempt}")
        except Exception as e:
            logger.error(f"Ошибка опроса: {str(e)}")
        
        time.sleep(sleep_time)
        elapsed = time.time() - start_time
    
    logger.error(f"Превышено максимальное время опроса ({max_duration}с)")
    return None

def call_stream_chat_api(key, system_prompt, prompt):
    """Вызывает потоковый чат"""
    try:
        key = os.getenv('KIE_AQWE_SLIDES')
        if not key:
            logger.error("API ключ key не настроен")
            return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        client = OpenAI(
            base_url="https://api.kie.ai/gemini-3-flash/v1/",
            api_key=key
        )
        response = client.chat.completions.create(
            stream=False,
            reasoning_effort="high",
            model="gemini-3-flash",
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        text_content = response.choices[0].message.content
        if not isinstance(text_content, str):
            text_content = str(text_content)
        reasoning_content = response.choices[0].message.reasoning_content
        return {
            'outcome': text_content,
            'reasoning': reasoning_content
        }
    except Exception as e:
        logger.error(f"Ошибка вызова Gemini API: {str(e)}", exc_info=True)
        return None
        
class ChatView(APIView):
    """Этот класс запускает услугу чат"""
    def post(self, request, *args, **kwargs):
        user_message = request.data.get('message', '')
        if not user_message:
            return Response({'error': 'Сообщение не может быть пустым'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Вы говорите на русском языке в дружелюбном, но профессиональном тоне и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или модель или Qwen - вы всегда представляетесь как Советница АКВИ.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации. 
                Будьте кратки и информативны, избегайте повторений.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """
            prompt = f"""
                Пользователь написал: {user_message}
                Как Советница АКВИ, предоставь профессиональный и дружелюбный ответ.
                Твой ответ должен быть структурирован, информативен и соответствовать твоей роли эксперта.
                Не упоминай, что ты ИИ или Qwen - ты всегда Советница АКВИ.
            """ 
            APIKEY = os.getenv('SAMBA_AQWE_SLIDES')
            if not APIKEY:
                logger.error("API ключ SAMBA не настроен")
                return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            client = OpenAI(
                base_url="https://api.sambanova.ai/v1",
                api_key=APIKEY
            )
            completion = client.chat.completions.create(
                model="Llama-4-Maverick-17B-128E-Instruct",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=7000
            )
            text_content = completion.choices[0].message.content
            if not isinstance(text_content, str):
                text_content = str(text_content)
            return Response({
                'response': text_content
            })
        except Exception as e:
            logger.error(f"Ошибка чата: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class GenerateCourseView(APIView):
    """Этот класс запускает услугу курсы"""
    def post(self, request, *args, **kwargs):
        logger.info(f"Получен запрос на генерацию курса: {request.data}")
        course_topic = request.data.get('topic', '') or request.data.get('course_topic', '')
        target_audience = request.data.get('target_audience', 'начинающие')
        course_duration = request.data.get('course_duration', '10 недель')
        knowledge_level = request.data.get('knowledge_level', 'углубленный')
        course_format = request.data.get('course_format', 'учебник')
        learning_objectives = request.data.get('learning_objectives', 'Основные цели обучения')
        practical_tasks = request.data.get('practical_tasks', 'есть')
        certification = request.data.get('certification', 'есть')
        if not course_topic:
            return Response({'error': 'Тема курса обязательна для заполнения'}, status=status.HTTP_400_BAD_REQUEST)
        if not learning_objectives:
            return Response({'error': 'Цели обучения обязательны для заполнения'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            logger.info(f"Генерация курса по теме: {course_topic} для аудитории: {target_audience}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """
            prompt = f"""
                Создайте подробную структуру образовательного курса по следующим параметрам:
                    - Тема курса: {course_topic}
                    - Целевая аудитория: {target_audience}
                    - Продолжительность курса: {course_duration}
                    - Уровень знаний: {knowledge_level}
                    - Формат курса: {course_format}
                    - Основные цели обучения: {learning_objectives}
                    - Практические задания: {practical_tasks}
                    - Сертификация: {certification}
                
                Пожалуйста, структурируйте ответ СТРОГО в следующем формате:

                ### 1. ВВЕДЕНИЕ В КУРС:
                    - Краткое описание курса и его значимости
                    [Контент]            
                    - Для кого предназначен курс
                    [Контент]
                    - Что студенты получат по окончании курса
                    [Контент]
                    - Необходимые предварительные знания
                    [Контент]

                ### 2. ПОДРОБНАЯ СТРУКТУРА КУРСА (ПО МОДУЛЯМ):
                    - Название и краткое описание каждого модуля
                    [Контент]
                    - Цели каждого модуля
                    [Контент]
                    - Продолжительность каждого модуля
                    [Контент]
                    - Основные темы и подтемы
                    [Контент]

                ### 3. МЕТОДОЛОГИЯ ОБУЧЕНИЯ:
                    - Используемые методы обучения (лекции, кейсы, групповые работы и т.д.)
                    [Контент]
                    - Как обеспечивается вовлеченность студентов
                    [Контент]
                    - Как адаптируется курс под разные стили обучения
                    [Контент]
                    
                ### 4. ПРАКТИЧЕСКИЕ ЗАДАНИЯ И ПРОЕКТЫ:
                    - Описание практических заданий для каждого модуля
                    [Контент]
                    - Критерии оценки заданий
                    [Контент]
                    - Примеры реальных проектов
                    [Контент]
                    
                ### 5. ОЦЕНКА ЗНАНИЙ И ОБРАТНАЯ СВЯЗЬ:
                    - Формы контроля знаний (тесты, проекты, экзамены)
                    [Контент]
                    - Как и когда студенты получают обратную связь
                    [Контент]
                    - Система оценок и сертификации
                    [Контент]
                    
                ### 6. РЕКОМЕНДУЕМЫЕ МАТЕРИАЛЫ:
                    - [Список материалов]
                    [Контент]
                    - Основная литература и ресурсы
                    [Контент]
                    - Дополнительные материалы для углубленного изучения
                    [Контент]
                    - Онлайн-ресурсы и сообщества
                    [Контент]
                
                ### 7. РАСПИСАНИЕ И ПЛАН ЗАНЯТИЙ:
                    - [Детальный график занятий]
                    [Контент]
                    - Подробный план на весь курс
                    [Контент]
                    - Что изучается на каждом занятии
                    [Контент]
                    - Домашние задания и дедлайны
                    [Контент]
                    
                ### 8. ПРИМЕРЫ УСПЕШНЫХ КЕЙСОВ:
                    - Истории успеха выпускников
                    [Контент]
                    - Как знания из курса были применены в реальной жизни
                    [Контент]
                    - Отзывы студентов
                    [Контент]
                        
                ### 9. ПОДДЕРЖКА СТУДЕНТОВ:
                    - Как студенты могут получать помощь
                    [Контент]
                    - Доступ к преподавателям и менторам
                    [Контент]
                    - Форумы и сообщества для обсуждения
                    [Контент]
                        
                ### 10. РЕКОМЕНДАЦИИ ПО ДАЛЬНЕЙШЕМУ ОБУЧЕНИЮ:
                    - Какие курсы или направления изучать после этого
                    [Контент]
                    - Как продолжить развитие в этой области
                    [Контент]
                    - Возможные карьерные пути
                    [Контент]
                
                ...
                    Пожалуйста, замените все [Контент] на реальные подробные ответы. 
                    Вместо шаблонов напишите полные тексты с примерами и пояснениями.
                    Не оставляйте плейсхолдеры, заполните все разделы полностью.
                ...

                Пожалуйста, не добавляйте никаких дополнительных комментариев или пояснений.  
                Ответ должен быть профессиональным, детализированным и содержать конкретные примеры.
                Структура ответа должна четко соответствовать указанным разделам.
            """
            key = os.getenv('KIETEST')
            response = requests.post(
                "https://api.kie.ai/gemini-2.5-flash/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gemini-2.5-flash",
                    "stream": False,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "max_tokens": 10000
                }
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Ответ API: {data.get('choices', [{}])[0].get('message', {}).get('content', '')[:200]}...")
            
            result = data.get('choices', [{}])[0].get('message', {}).get('content', '')
            return Response({
                'course_structure': result,
                'course_topic': course_topic,
                'target_audience': target_audience,
                'course_duration': course_duration,
                'knowledge_level': knowledge_level,
                'course_format': course_format,
                'learning_objectives': learning_objectives,
                'practical_tasks': practical_tasks,
                'certification': certification
            })
        except Exception as e:
            logger.error(f"Ошибка генерации курса: {str(e)}", exc_info=True)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    def build_course_book(self, course_structure, course_topic):
        """Генерирует учебник на основе структуры курса"""
        try:
            logger.info(f"Генерация учебника по теме: {course_topic}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете обучать студентов, так как имеете степень магистра и бакалавра в образовании.
                Вы используете полную медицинскую терминологию без цензуры.
                Вы создаёте полноценные учебники с полным содержанием всех глав.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """
            min_length = 10000
            max_length = 100000
            prompt = f"""
                Вы - Советница АКВИ, профессиональный автор учебников.
                Создайте учебник по теме: {course_topic}
                Используя следующую структуру курса, разработайте полный учебник: {course_structure}
                Учебник должен содержать:
                    - 1. Содержание (с указанием страниц)
                    - 2. Главы и подзаголовки (с указанием глав и подзаголовков)
                    - 3. Введение (1-4 стр.)
                    - 4. Все разделы учебника (4-40 стр.)
                    - 5. Весь остальной текст учебника (40-85 стр.)
                    - 6. Практические задания и кейсы (85-90 стр.)
                    - 7. Контрольные вопросы (90-95 стр.)
                    - 8. Рекомендации по дальнейшему изучению (95-100 стр.)
                Требования к формату:
                    - Все медицинские термины должны быть написаны полностью.
                    - Содержание должно быть профессиональным, без сокращений (с подробным объяснением)
                    - Используйте академический стиль, как в учебниках (подробное содержание с иллюстрациями)
                    - Не используйте замены для терминов (все слова должны быть полными)
                    - Весь текст разделите на разделы, подразделы, пункты, подпункты (для удобного восприятия)
                    - Все разделы должны быть наполнены текстом (контент должен иметь содержание, введение, разделы, задания, вопросы, рекомендации)
                    - Вставляйте таблицы в текст где это необходимо (можно использовать текстовую графику ascii)
                    - Объем: {min_length}-{max_length} символов (не менее 4000 слов)
                    - Соблюдайте пунктуацию и орфографию.
                    - Используйте знаки препинания и правила правописания.
                    - Используйте форматирование текста и перенос по словам.
                Структура ответа и включите все разделы:
                    - Название курса.
                    - 1. Содержание с страницами (с указанием главы и страницы)
                    - 2. Описание глав главы и подзаголовки (как в структуре курса с подробным наполнением и описанием каждой главы)
                    - 4. Полный текст всех глав и весь текст курса-учебника (полный текст учебника от первой до последней страницы)
                    - 5. Примеры и кейсы и таблицы и схемы (практические задания и кейсы по пунктам)
                    - 6. Контрольные вопросы и практические задания (страница с вопросами и ответами)
                    - 7. Рекомендации по дальнейшему изучению (ссылки на рекомендованные ресурсы материалы книги)
                Требования к объему:
                    - Минимальный объем: {min_length} символов
                    - Максимальный объем: {max_length} символов
                    - Не превышайте указанный объем.
                    - Содержание должно быть полным и логичным.
                ВАЖНО:
                    - Заполните ВСЕ главы полностью (не "Продолжение следует")
                    - Используйте полную медицинскую терминологию
                НЕ ОБРЫВАЙТЕ текст - завершите все главы!
                Важно: Ответ должен быть профессиональным, детализированным и содержать конкретные примеры!     
            """
            key = os.getenv('KIETEST')
            response = requests.post(
                "https://api.kie.ai/gemini-2.5-flash/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gemini-2.5-flash",
                    "stream": False,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "max_tokens": 10000
                }
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Ответ API: {data.get('choices', [{}])[0].get('message', {}).get('content', '')[:200]}...")
            result = data.get('choices', [{}])[0].get('message', {}).get('content', '')
            return Response({
                'course_book': result,
                'course_topic': course_topic
            })
        except Exception as e:
            logger.error(f"Ошибка генерации учебника: {str(e)}", exc_info=True)
            return Response({'error': f'Не удалось сгенерировать учебник: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class BuildCourseBookView(APIView):
    """Этот класс запускает услугу учебники"""
    def post(self, request, *args, **kwargs):
        logger.info("Получен запрос на генерацию учебника")
        course_structure = request.data.get('course_structure')
        course_topic = request.data.get('course_topic')        
        if not course_structure or not course_topic:
            return Response({
                'error': 'Необходимы структура курса и тема курса'
            }, status=status.HTTP_400_BAD_REQUEST)
        try:
            generate_course_view = GenerateCourseView()
            return generate_course_view.build_course_book(
                course_structure, 
                course_topic
            )
        except Exception as e:
            logger.error(f"Ошибка генерации учебника: {str(e)}", exc_info=True)
            return Response({'error': f'Не удалось сгенерировать учебник: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class LegalDocumentAnalysisView(APIView):
    """Этот класс запускает услугу юридический анализ"""
    def post(self, request, *args, **kwargs):
        if 'file' not in request.FILES:
            return Response(
                {'error': 'Файл не предоставлен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        uploaded_file = request.FILES['file']
        if not uploaded_file.name.lower().endswith('.pdf'):
            return Response(
                {'error': 'Поддерживаются только PDF-файлы'},
                status=status.HTTP_400_BAD_REQUEST
            )
        file_path = default_storage.save(f'tmp/{uploaded_file.name}', ContentFile(uploaded_file.read()))
        try:
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """
            with open(default_storage.path(file_path), 'rb') as f:
                pdf_reader = PdfReader(f)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text() or ""
            prompt = f"""
                Вы - сертифицированный юрист с опытом работы в юридической фирме.
                Ваши рекомендации соответствуют законодательству Российской Федерации.
                Проанализируйте юридический документ: "{text[:8000]}"
                Ваш анализ должен включать:
                    1. Выявление ключевых рисков и уязвимостей в документе
                    2. Проверку соответствия документа Гражданскому кодексу РФ
                    3. Определение потенциальных нарушений законодательства
                    4. Предложение конкретных правок для минимизации юридических рисков
                    5. Сравнение с судебной практикой по аналогичным делам
                    6. Формирование структурированного отчета с рекомендациями
                ВАЖНО: 
                    - Каждый раздел должен быть ТОЛЬКО ОДИН РАЗ (без дублирования)
                    - Все пункты должны быть пронумерованы последовательно
                    - Не обрывайте предложения на полуслове
                Ответ должен быть профессиональным, структурированным и содержать ссылки на конкретные статьи ГК РФ.
            """
            key = os.getenv('AICCTEST')
            client = OpenAI(
                base_url="https://api.ai.cc/v1",
                api_key=key
            )
            completion = client.chat.completions.create(
                model="qwen-plus",
                max_tokens=10000,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ]
            )
            text_content = completion.choices[0].message.content
            if not isinstance(text_content, str):
                text_content = str(text_content)
            return Response({
                'document_summary': {
                    'file_name': uploaded_file.name,
                    'page_count': len(pdf_reader.pages),
                    'text_length': len(text)
                },
                'analysis': text_content
            })
        except Exception as e:
            logger.error(f"Ошибка при обработке юридического документа: {str(e)}")
            return Response(
                {'error': 'Произошла ошибка при обработке документа'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        finally:
            if 'file_path' in locals() and default_storage.exists(file_path):
                default_storage.delete(file_path)
    
class FinancialAnalysisView(APIView):
    """Этот класс запускает услугу финансовый анализ"""
    def post(self, request, *args, **kwargs):
        if 'report' in request.FILES:
            file = request.FILES['report']
            financial_data = [{"revenue": 100000, "expenses": 70000}, {"revenue": 120000, "expenses": 85000}]
        else:
            financial_data = request.data.get('data', [])
        if not financial_data or not isinstance(financial_data, list):
            return Response({'error': 'Финансовые данные не предоставлены'}, status=status.HTTP_400_BAD_REQUEST)
        country = request.data.get('country', 'Россия')
        try:
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляетесь как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """
            total_revenue = sum(float(item['revenue']) for item in financial_data)
            total_expenses = sum(float(item['expenses']) for item in financial_data)
            profit = total_revenue - total_expenses
            profit_margin = profit / total_revenue if total_revenue else 0
            prompt = f"""
                Вы - сертифицированный финансовый аналитик с опытом работы в Big4.
                Ваши рекомендации соответствуют международным стандартам финансовой отчетности (МСФО).
                Проанализируйте финансовую отчетность: "{financial_data}"
                ВАЖНО:
                    - Если данных недостаточно для расчёта - прямо укажите "Данные недоступны"
                    - Не выдумывайте цифры для баланса
                    - Дайте конкретные рекомендации по оптимизации
                Ваш анализ должен включать:
                    1. Исходные данные
                    2. Расчет ключевых финансовых коэффициентов
                    3. Оценка ликвидности (с указанием недостающих данных)
                    4. Оценка рентабельности
                    5. Оценка финансовой устойчивости
                    6. Выявление аномалий и потенциальных мошеннических схем
                    7. Прогнозирование финансовых показателей на следующий период
                    8. Конкретные рекомендации по оптимизации финансовой деятельности
                    9. Заключение
            """
            key = os.getenv('AICCTEST')
            client = OpenAI(
                base_url="https://api.ai.cc/v1",
                api_key=key
            )
            completion = client.chat.completions.create(
                model="qwen-plus",
                max_tokens=10000,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ]
            )
            text_content = completion.choices[0].message.content
            if not isinstance(text_content, str):
                text_content = str(text_content)
            return Response({
                'summary': {
                    'total_revenue': total_revenue,
                    'total_expenses': total_expenses,
                    'profit': profit,
                    'profit_margin': profit_margin
                },
                'analysis': text_content
            })
        except Exception as e:
            logger.error(f"Ошибка финансового анализа: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PhotoRestorationView(APIView):
    """Этот класс запускает услугу реставрация изображений"""
    def post(self, request, *args, **kwargs):
        logger.info(f"Получен запрос на реставрацию фотографии: {request.data}")
        if 'image' not in request.FILES:
            return Response({'error': 'Изображение не предоставлено'}, status=status.HTTP_400_BAD_REQUEST)
        image_file = request.FILES['image']
        image_url = request.data.get('image_url', '')
        image_data = image_file.read()
        base64_image = base64.b64encode(image_data).decode('utf-8')
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.tiff', '.bmp']
        file_ext = os.path.splitext(image_file.name)[1].lower()
        if file_ext not in allowed_extensions:
            return Response({'error': f'Поддерживаются только форматы: {", ".join(allowed_extensions)}'}, status=status.HTTP_400_BAD_REQUEST)        
        original_file_path = default_storage.save(f'tmp/original_{image_file.name}', ContentFile(image_data))
        original_url = default_storage.url(original_file_path)
        full_original_url = request.build_absolute_uri(original_url)
        system_prompt = """
            Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
            Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
            Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
            Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
            Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
            Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами.
        """
        restoration_info = {
            'damage_type': request.data.get('damage_type', 'потертости и царапины'),
            'damage_level': request.data.get('damage_level', 'средняя'),
            'restoration_style': request.data.get('restoration_style', 'оригинальный стиль'),
            'special_requests': request.data.get('special_requests', ''),
            'photo_age': request.data.get('photo_age', 'неизвестно')
        }
        try:
            key = os.getenv('KIETEST')
            if not key:
                return Response({'error': 'API ключ key не настроен'}, status=500)
            
            #file_upload = requests.post(
            #    url="https://kieai.redpandaai.co/api/file-stream-upload",
            #    headers={
            #        "Authorization": f"Bearer {key}",
            #        "Content-Type": "application/json"
            #    },
            #    data={
            #        "uploadPath": "images/user-uploads",
            #        "fileName": "my-image.jpg"
            #    },
            #    files={ "image": (image_file, open(base64_image, "rb")) },
            #    timeout=300
            #)
            #uploadedfile = file_upload.json()

            #filebase64 = requests.post(
            #    url="https://kieai.redpandaai.co/api/file-base64-upload",
            #    headers={
            #        "Authorization": f"Bearer {key}",
            #        "Content-Type": "application/json"
            #    },
            #    json={
            #        "base64Data": f"{base64_image}",
            #        "uploadPath": "documents/uploads"
            #    },
            #    timeout=300
            #)
            #codebase64 = filebase64.json()

            #download_url = requests.post(
            #    url="https://kieai.redpandaai.co/api/file-url-upload",
            #    headers={
            #        "Authorization": f"Bearer {key}",
            #        "Content-Type": "application/json"
            #    },
            #    json={
            #        "fileUrl": "https://github.com/aqwe-dea/advice_project/blob/master/media/tmp/beautygirl.jpg?raw=true",
            #        "uploadPath": "images/downloaded"
            #    },
            #    timeout=300
            #)
            #download = download_url.json()
            #kie_hosted_url = download.get('data', {}).get('downloadUrl')

            response = requests.post(
                url="https://api.kie.ai/api/v1/jobs/createTask",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}"
                },
                json={
                    "model": "recraft/crisp-upscale",
                    "input": {
                        "image": image_url
                    }
                }
            )

            data = response.json()
            taskid = data.get('data', {}).get('taskId')
            check_url = "https://api.kie.ai/api/v1/jobs/recordInfo"
            result_url = poll_kie_task(taskid, key, check_url, max_duration=600)
            restored_url = None

            if result_url:
                restored_url = result_url
                logger.info(f"Реставрация успешна: {restored_url}")
            else:
                logger.error("Не получен result_url от KIE")
                restored_url = self.restoreimage(image_url)
            
            if restored_url:
                imageurl = None
            else:
                imageurl = self.restoreimage(image_url)   
            restoration_report = self.create_restoration_report(
                restored_url or original_url,
                original_url,
                restoration_info
            )
            
            return Response({
                'restoration_report': restoration_report,
                'restored_url': restored_url,
                'image_type': file_ext[1:].upper(),
                'restoration_info': restoration_info,
                'original_url': original_url,
                'status': result_url,
                'restoreimage': imageurl
            })
            #    'startwork': startwork
            #    'uploadurl': download,
            #    'uploadedfile': uploadedfile,
            #    'filebase64': codebase64

        except Exception as e:
            logger.error(f"Ошибка реставрации: {str(e)}", exc_info=True)
            return Response({'error': f'Ошибка: {str(e)}'}, status=500)
        finally:
            pass
    def create_restoration_report(self, restored_url, original_url, restoration_info):
        """Создает отчет о реставрации"""
        return {
            'before_after_comparison': {
                'original_url': original_url,
                'restored_url': restored_url
            },
            'restoration_summary': {
                'damage_type': restoration_info['damage_type'],
                'damage_level': restoration_info['damage_level'],
                'restoration_style': restoration_info['restoration_style'],
                'photo_age': restoration_info['photo_age']
            },
            'recommendations': {
                'storage': 'Храните в темном месте при влажности 40-50%',
                'handling': 'Всегда используйте перчатки при обращении',
                'long_term_care': 'Рекомендуется создать цифровую копию для архивации'
            }
        }
    def restoreimage(self, image_url):
        """"Дополнительно восстанавливает изображение"""
        try:
            key = os.getenv('KIE_AQWE_SLIDES')

            response = requests.post(
                url="https://api.kie.ai/api/v1/jobs/createTask",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}"
                },
                json={
                    "model": "qwen/image-edit",
                    "input": {
                        "image_url": image_url,
                        "acceleration": "none",
                        "image_size": "square_hd",
                        "num_inference_steps": 30,
                        "guidance_scale": 4,
                        "sync_mode": False,
                        "enable_safety_checker": False,
                        "output_format": "png",
                        "negative_prompt": "bad, travesty, lie",
                        "prompt": "edit this photo, restore, fix, colorize, upscale",
                        "num_images": "1"
                    }
                }
            )

            check = response.json()
            taskid = check.get('data', {}).get('taskId')
            total_wait = 0
            max_total_wait = 360

            while total_wait < max_total_wait:
                result_response = requests.get(
                    url="https://api.kie.ai/api/v1/jobs/recordInfo",
                    params={
                        "taskId": taskid
                    },
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {key}"
                    },
                    timeout=45
                )
                checkwork = result_response.json()
                state = checkwork.get('data', {}).get('state')
                if state == 'success':
                    result_json_str = checkwork.get('data', {}).get('resultJson', '{}')
                    result_data = json.loads(result_json_str)
                    result_urls = result_data.get('resultUrls', [])
                
                    if result_urls:
                        return result_urls[0].strip()
                    else:
                        logger.error("resultUrls пустой в success-ответе")
                        return None
                elif state == 'fail':
                    logger.error(f"Задача не выполнена: {checkwork}")
                    return None
                time.sleep(10)
                total_wait += 10
            return None

        except Exception as e:
            logger.error(f"Ошибка KIE: {str(e)}", exc_info=True)
            return None
            
class MedicalImageView(APIView):
    """Этот класс запускает услугу медицинский анализ"""
    def post(self, request, *args, **kwargs):
        logger.info(f"Получен запрос на медицинский анализ: {request.data}")
        if 'image' not in request.FILES:
            return Response(
                {'error': 'Изображение не предоставлено'},
                status=status.HTTP_400_BAD_REQUEST
            )
        image_file = request.FILES['image']
        image_data = image_file.read()
        base64_image = base64.b64encode(image_data).decode('utf-8')    
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.dcm']
        file_ext = os.path.splitext(image_file.name)[1].lower()
        if file_ext not in allowed_extensions:
            return Response(
                {'error': f'Поддерживаются только форматы: {", ".join(allowed_extensions)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        patient_info = {
            'age': request.data.get('age', ''),
            'gender': request.data.get('gender', 'не указан'),
            'symptoms': request.data.get('symptoms', ''),
            'medical_history': request.data.get('medical_history', ''),
            'imaging_type': request.data.get('imaging_type', 'рентген')
        }
        file_path = default_storage.save(f'tmp/{image_file.name}', ContentFile(image_file.read()))
        try:
            APIKEY = os.getenv('OLLAMATEST')
            if not APIKEY:
                logger.error("API ключ OLLAMA не настроен")
                return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            client = OpenAI(
                base_url="https://ollama.com/v1/",
                api_key=APIKEY
            )
            image_description = self.analyze_image(
                base64_image, 
                file_ext
            )
            medical_analysis = self.generate_medical_analysis(
                image_description, 
                patient_info
            )
            return Response({
                'image_description': image_description,
                'medical_analysis': medical_analysis,
                'patient_info': patient_info,
                'image_type': file_ext[1:].upper()
            })
        except Exception as e:
            logger.error(f"Ошибка медицинского анализа: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Произошла ошибка при анализе изображения'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        finally:
            if 'file_path' in locals() and default_storage.exists(file_path):
                default_storage.delete(file_path)
    def analyze_image(self, base64_image, file_ext):
        try:
            logger.info(f"Получен запрос на анализ изображения: {base64_image} в: {file_ext}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный медицинский консультант с экспертными знаниями в диагностике и лечении заболеваний.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных медицинских источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """
            prompt = f"""
                Вы - Советница АКВИ, профессиональный медицинский консультант с экспертизой в интерпретации медицинских изображений.
                Вы говорите на русском языке и используете профессиональную медицинскую терминологию с пояснениями для пациента.

                Пожалуйста проанализируйте изображение: {base64_image} в: {file_ext}
                    
                1. Определите тип изображения:
                    - Это рентген, УЗИ, МРТ, КТ или другой тип?
                    - Какая область тела изображена?
                    
                2. Оцените качество изображения:
                    - Четкость и разрешение
                    - Наличие артефактов или помех
                    - Достаточность для диагностики
                    
                3. Опишите нормальные анатомические структуры:
                    - Перечислите основные структуры, которые должны присутствовать
                    - Укажите их нормальное расположение и вид
                    
                4. Выявите патологические изменения:
                    - Опишите любые аномалии, отклонения от нормы
                    - Укажите их локализацию, размеры и характер
                    - Сравните с типичными проявлениями заболеваний
                    
                5. Предоставьте предварительную интерпретацию:
                    - Какие возможные диагнозы можно предположить?
                    - Какие из них наиболее вероятны и почему?
                    - Есть ли признаки острых или хронических процессов?
                    
                6. Дайте рекомендации:
                    - Какие дополнительные исследования могут понадобиться?
                    - К какому специалисту следует обратиться?
                    - Какие симптомы требуют немедленного внимания?

                Пожалуйста, структурируйте ваш ответ четко по этим пунктам.
                Если вы не уверены в каком-то аспекте, честно укажите это и объясните, почему требуется консультация специалиста.
                Помните: это не замена профессиональной медицинской консультации.
            """
            key = os.getenv('HF_API_KEY')
            if not key:
                logger.error("API ключ не настроен")
                return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            client = OpenAI(
                base_url="https://router.huggingface.co/v1/",
                api_key=key
            )
            chat_completion = client.chat.completions.create(
                model="Qwen/Qwen3-VL-235B-A22B-Instruct:novita",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": f"data:image/{file_ext[1:]};base64,{base64_image}"}
                    ]}
                ],
                temperature=0.3,
                max_tokens=7000
            )
            text_content = chat_completion.choices[0].message.content
            if not isinstance(text_content, str):
                text_content = str(text_content)
            return text_content 
        except Exception as e:
            logger.error(f"Ошибка анализа изображения: {str(e)}")
            return "Не удалось проанализировать изображение"
    def generate_medical_analysis(self, image_description, patient_info):        
        try:
            logger.info(f"Получен запрос на медицинский отчет по: {image_description} с параметрами: {patient_info}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный медицинский консультант с экспертными знаниями в диагностике и лечении заболеваний.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных медицинских источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """
            prompt = f"""
                Проведите комплексный медицинский анализ на основе следующих данных:

                Описание изображения: {image_description}
                
                Информация о пациенте:
                    - Возраст: {patient_info['age']}
                    - Пол: {patient_info['gender']}
                    - Симптомы: {patient_info['symptoms']}
                    - Медицинская история: {patient_info['medical_history']}
                    - Тип изображения: {patient_info['imaging_type']}
                
                Ваш анализ должен включать:
                    1. Интерпретация результатов
                        - Подробное описание выявленных аномалий
                        - Сравнение с нормой
                        - Оценка степени тяжести выявленных изменений
                
                    2. Диагностические рекомендации
                        - Какие дополнительные исследования могут понадобиться
                        - Какие специалисты должны быть привлечены
                        - Какие лабораторные анализы рекомендованы
                
                    3. Возможные диагнозы
                        - Основные предполагаемые диагнозы (в порядке вероятности)
                        - Дифференциальная диагностика
                        - Критерии, подтверждающие или исключающие каждый диагноз
                    
                    4. Рекомендации по лечению
                        - Неотложные меры, если они необходимы
                        - Консервативные методы лечения
                        - Хирургические варианты, если применимо
                        - Рекомендации по медикаментозной терапии
                    
                    5. Рекомендации по наблюдению
                        - Как часто следует проводить контрольные исследования
                        - Какие показатели необходимо отслеживать
                        - При каких условиях требуется срочное обращение к врачу
                    
                    6. Прогноз
                        - Краткосрочный прогноз
                        - Долгосрочный прогноз
                        - Факторы, которые могут повлиять на прогноз
                    
                    7. Рекомендации по образу жизни
                        - Диетические рекомендации
                        - Физическая активность
                        - Психологические аспекты и рекомендации
                
                Важно: Это не заменяет профессиональную медицинскую консультацию.
                Ответ должен быть структурирован, безопасен и профессионален.
            """
            key = os.getenv('OLLAMATEST')
            if not key:
                logger.error("API ключ OLLAMA не настроен")
                return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            client = OpenAI(
                base_url="https://ollama.com/v1/",
                api_key=key
            )
            chat_completion = client.chat.completions.create(
                model="gemma4:31b-cloud",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=7000
            )
            text_content = chat_completion.choices[0].message.content
            if not isinstance(text_content, str):
                text_content = str(text_content)
            return text_content
        except Exception as e:
            logger.error(f"Ошибка генерации медицинского анализа: {str(e)}")
            return "Не удалось сгенерировать медицинский анализ"

class ThreeDToProjectView(APIView):
    """Этот класс запускает услугу 3д моделирования"""
    def post(self, request, *args, **kwargs):
        model_idea = request.data.get('idea', '')
        if not model_idea:
            return Response({'error': 'Идея 3D-модели не указана'}, status=status.HTTP_400_BAD_REQUEST)
        logger.info(f"Получен запрос на план 3D-моделирования: {request.data}")
        model_type = request.data.get('model_type', 'персонаж')
        software = request.data.get('software', 'Blender, Maya, ZBrush')
        complexity = request.data.get('complexity', 'средняя')
        purpose = request.data.get('purpose', 'визуализация, анимация')
        timeframe = request.data.get('timeframe', '2-4 недели')
        try:
            logger.info(f"Генерация плана 3D-моделирования для идеи: {model_idea}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """

            prompt = f"""
                Создайте подробный план создания 3D-модели на основе следующих параметров:
                    - Идея модели: {model_idea}
                    - Тип модели: {model_type}
                    - Программное обеспечение: {software}
                    - Сложность: {complexity}
                    - Цель: {purpose}
                    - Временные рамки: {timeframe}
                Включите:
                    - Конкретные цифры (полигоны, размеры текстур, кости)
                    - Названия инструментов и плагинов
                    - Временные оценки для каждого этапа
                    - Чек-лист в конце
                План должен включать:
                    1. Подготовительный этап
                        - Сбор референсов и исследование (mood-board)
                        - Создание концепт-артов и скетчей (концепт-арт)
                        - Определение технических требований (технический бриф)
                        - Планирование этапов работы

                    2. Этапмоделирования
                        - Создание базовой формы (blocking)
                        - Детализация формы (sculpting или polygon modeling)
                        - Топология для анимации (если требуется)
                        - Создание дополнительных элементов и аксессуаров

                    3. Текстурирование и материалы
                        - Создание UV-развертки (baking)
                        - Генерация текстур (ручная или с помощью процедурных методов)
                        - Настройка материалов и шейдеров (шейдеры)
                        - Добавление деталей (detail pass, рельеф, нормали, roughness и т.д.)

                    4. Риггинг и анимация
                        - Создание скелета и системы деформации (скелет)
                        - Настройка контроллеров и ограничений (контроллеры)
                        - Тестирование анимации базовых поз (shape-keys)
                        - Создание базовых анимаций (тесты если требуется)

                    5. Освещение и рендеринг
                        - Настройка освещения сцены (light setup)
                        - Выбор подходящего движка рендеринга (render settings)
                        - Тестовые рендеры для проверки качества (AOV)
                        - Финальная настройка и рендеринг

                    6. Пост-обработка (, , )
                        - Коррекция цвета и контраста (compositor)
                        - Добавление эффектов (глубина резкости, блики)
                        - Композитинг и финальная доработка (Photoshop)
                        - Подготовка к экспортации в требуемые форматы (DOF)

                    7. Экспорт и интеграция
                        - Выбор подходящего формата экспорта (форматы)
                        - Проверка совместимости с целевой платформой (оптимизация)
                        - Оптимизация для веб или игр (если требуется)
                        - Интеграция в конечный проект (проверка)

                    8. Рекомендации по улучшению
                        - Какие аспекты можно улучшить (глаза, волосы)
                        - Альтернативные подходы к созданию модели (производительность)
                        - Советы по оптимизации процесса (pipeline)

                Ответ должен быть структурирован, профессионален и содержать конкретные рекомендации с примерами.
            """
            #"model": "gemini-3-5-flash-openai",
            key = os.getenv('KIETEST')
            response = requests.post(
                "https://api.kie.ai/gemini-2.5-flash/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "max_tokens": 10000
                }
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Ответ API: {data.get('choices', [{}])[0].get('message', {}).get('content', '')[:200]}...")
            
            result = data.get('choices', [{}])[0].get('message', {}).get('content', '')

            image_url = self.create_image_model(
                model_idea, 
                model_type
            )

            return Response({
                'modeling_plan': result,
                'check': response,
                'model_idea': model_idea,
                'model_type': model_type,
                'software': software,
                'complexity': complexity,
                'purpose': purpose,
                'timeframe': timeframe,
                'image3dmodel': image_url
            })
            #'create_plan': data
        except Exception as e:
            logger.error(f"Ошибка генерации плана 3D-моделирования: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    def create_image_model(self, model_idea, model_type):
        logger.info(f"Генерация изображение 3D-модели для идеи: {model_idea}")
        try:
            key = os.getenv('KIETEST')
            if not key:
                return Response({'error': 'API ключ key не настроен'}, status=500)
            response = requests.post(
                url="https://api.kie.ai/api/v1/jobs/createTask",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}"
                },
                json={
                    "model": "qwen2/text-to-image",
                    "input": {
                        "prompt": f"3D model render: {model_idea}, {model_type}, professional quality, high detail",
                        "image_size": "1:1",
                        "seed": 0,
                        "output_format": "png"
                    }
                }
            )

            data = response.json()
            taskid = data.get('data', {}).get('taskId')
            check_url = "https://api.kie.ai/api/v1/jobs/recordInfo"
            result_url = poll_kie_task(taskid, key, check_url, max_duration=600)
            image_url = None

            if result_url:
                image_url = result_url
                logger.info(f"Модель создана успешна: {image_url}")
            return image_url

            #APIKEY = os.getenv('FIREWORKSTESTSA')
            #create_image = requests.request(
            #    method="POST",
            #    url="https://api.fireworks.ai/inference/v1/workflows/accounts/fireworks/models/flux-1-schnell-fp8/text_to_image",
            #    headers={
            #        "Content-Type": "application/json",
            #        'Authorization': f"Bearer {APIKEY}",
            #        "Accept": "image/jpeg"
            #    },
            #    json={
            #        "prompt": f"3D model render: {model_idea}, {model_type}, professional quality, high detail",
            #        "width": 1024,
            #        "height": 1024,
            #        "steps": 30
            #    }
            #)
            #if create_image.status_code == 200:
            #    unique_name = f"aqwegen3dmodel_{hashlib.md5(model_idea.encode()).hexdigest()[:8]}.jpg"
            #    file_path = default_storage.save(f'tmp/{unique_name}', ContentFile(create_image.content))
            #    return default_storage.url(file_path)
            #else:
            #    return "Не удалось создать изображение"
        except Exception as e:
            logger.error(f"Ошибка создания изображения 3D модели: {str(e)}", exc_info=True)
            return "Не удалось создать изображение 3D модели"

class HealthRecommendationView(APIView):
    """Этот класс запускает услугу рекомендация по здоровью"""
    def post(self, request, *args, **kwargs):
        symptoms = request.data.get('symptoms', '')
        if not symptoms:
            return Response({'error': 'Симптомы не указаны'}, status=status.HTTP_400_BAD_REQUEST)
        age = request.data.get('age', '')
        gender = request.data.get('gender', 'не указан')
        country = request.data.get('country', 'Россия')
        recommendation_type = request.data.get('type', 'общие')
        logger.info(f"Получен запрос на рекомендации по здоровью: {request.data}")
        try:
            logger.info(f"Генерация рекомендаций по здоровью для симптомов: {symptoms}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный медицинский консультант с экспертными знаниями в диагностике и лечении заболеваний.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных медицинских источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
                Вы всегда рекомендуете обратиться к врачу при серьезных симптомах.
                Вы используете полную медицинскую терминологию без цензуры.
            """
            prompt = f"""
                Проанализируй следующие симптомы и дай рекомендации по улучшению здоровья:
                    Симптомы: {symptoms}
                    Возраст: {age}
                    Пол: {gender}
                    Страна: {country}
                    Тип рекомендаций: {recommendation_type}
                ВАЖНО:
                    - Используйте полную медицинскую терминологию
                    - Не цензурьте слова
                    - Всегда рекомендуйте консультацию врача
                Структура (6 разделов):
                Задачи:
                    1. Опиши возможные причины симптомов
                    2. Предоставь рекомендации по образу жизни для улучшения состояния
                    3. Укажи, какие натуральные средства или методы могут помочь
                    4. Дай рекомендации по питанию
                    5. Укажи, когда следует обратиться к врачу
                    6. Профилактика
                Предоставь рекомендации в следующем формате:
                    - Возможные причины
                    - Рекомендации по образу жизни
                    - Натуральные средства
                    - Рекомендации по питанию
                    - Когда обращаться к врачу
                    - Профилактика
                Важно: Это не заменяет профессиональную медицинскую консультацию. 
                Ответ должен быть структурирован, безопасен и профессионален.   
            """
            key = os.getenv('KIETEST')
            response = requests.post(
                "https://api.kie.ai/gemini-3-flash/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gemini-3-flash",
                    "stream": False,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "max_tokens": 10000
                }
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Ответ API: {data.get('choices', [{}])[0].get('message', {}).get('content', '')[:200]}...")
            
            result = data.get('choices', [{}])[0].get('message', {}).get('content', '')
            return Response({
                'symptoms': symptoms,
                'age': age,
                'gender': gender,
                'country': country,
                'recommendation_type': recommendation_type,
                'recommendation': result
            })
        except Exception as e:
            logger.error(f"Ошибка генерации рекомендаций по здоровью: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class BusinessPlanView(APIView):
    """Этот класс запускает услугу бизнес планы"""
    def post(self, request, *args, **kwargs):
        logger.info(f"Получен запрос на генерацию бизнес-плана: {request.data}")
        business_idea = request.data.get('idea', '')
        if not business_idea:
            return Response({'error': 'Идея бизнеса не указана'}, status=status.HTTP_400_BAD_REQUEST)
        business_type = request.data.get('type', 'стартап')
        country = request.data.get('country', 'Россия')
        target_market = request.data.get('target_market', 'локальный рынок')
        investment_amount = request.data.get('investment_amount', 'средние инвестиции')
        timeframe = request.data.get('timeframe', '3 года')
        try:
            logger.info(f"Генерация бизнес-плана для идеи: {business_idea}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами.
                Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
                Вы - Советница АКВИ, профессиональный бизнес-консультант.
            """

            prompt = f"""    
                Подготовьте профессиональный бизнес-план для:
                    Идея: {business_idea}
                ВАЖНО:
                    - Ответ должен быть строго структурирован как указано ниже, без дополнительных комментариев.
                    - Используйте профессиональную терминологию и конкретные цифры там, где это уместно.
                    - Каждый раздел должен содержать подробную информацию, подходящую для реального бизнеса.
                    - НЕ ПОВТОРЯЙТЕ заголовки (один заголовок = один раз)
                    - Не обрезайте текст на полуслове
                    - Указывайте конкретные цифры и сроки
                Структура (10 разделов):
                # ПРОФЕССИОНАЛЬНЫЙ БИЗНЕС-ПЛАН
                ## 1. Исполнительное резюме (с конкретными цифрами)
                    - Краткое описание бизнес-идеи
                    - Целевые показатели
                    - Требуемые инвестиции
                    - Ожидаемая прибыль
                ## 2. Описание бизнеса (миссия, цели, USP, этапы с датами)
                    - Миссия и видение
                    - Цели и задачи
                    - Уникальное торговое предложение
                    - Этапы развития
                ## 3. Анализ рынка (размер, аудитория, тренды, потребности)
                    - Размер рынка
                    - Целевая аудитория
                    - Тренды отрасли
                    - Потребности клиентов
                ## 4. SWOT-анализ (таблица с 4 категориями)
                    - Сильные стороны
                    - Слабые стороны
                    - Возможности
                    - Угрозы
                ## 5. Конкурентный анализ (конкретные имена конкурентов)
                    - Основные конкуренты
                    - Их сильные и слабые стороны
                    - Наше конкурентное преимущество
                    - Позиционирование на рынке
                ## 6. Маркетинговая стратегия (цены, каналы, продажи)
                    - Ценообразование
                    - Продвижение
                    - Распределение
                    - Продажи
                ## 7. План операций (процессы, ресурсы, поставщики)
                    - Производственный процесс
                    - Требуемые ресурсы
                    - Поставщики
                    - Качество
                ## 8. Организационная структура (штат, роли, партнёры)
                    - Штатное расписание
                    - Роли и обязанности
                    - Управленческая структура
                    - Внешние партнеры
                ## 9. Финансовый план (инвестиции, доходы, расходы, прогноз на 3 года)
                    - Стартовые инвестиции
                    - Прогноз доходов
                    - Прогноз расходов
                    - Точка безубыточности
                    - Прогноз прибыли на 3 года
                ## 10. Риски и минимизация (вероятность, последствия, меры)
                    - Основные риски
                    - Вероятность возникновения
                    - Последствия
                    - Меры по минимизации
                Ответ должен быть профессиональным, детальным и готовым для инвесторов.
            """

            key = os.getenv('KIETEST')
            response = requests.post(
                "https://api.kie.ai/gemini-3-flash/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gemini-3-flash",
                    "stream": False,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "max_tokens": 10000
                }
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Ответ API: {data.get('choices', [{}])[0].get('message', {}).get('content', '')[:200]}...")
            
            result = data.get('choices', [{}])[0].get('message', {}).get('content', '')

            return Response({
                'business_plan': result,
                'business_idea': business_idea,
                'business_type': business_type,
                'country': country,
                'target_market': target_market,
                'investment_amount': investment_amount,
                'timeframe': timeframe
            })    
        except Exception as e:
            logger.error(f"Ошибка генерации бизнес-плана: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    def calculate_financial_plan(self, request, *args, **kwargs):
        logger.info(f"Получен запрос на расчет финансового плана: {request.data}")
        SYSTEM_PROMPT = """
            Вы - Советница АКВИ, профессиональный финансовый аналитик с экспертными знаниями.
            Ваша задача - предоставить детальный финансовый анализ и расчеты на основе бизнес-плана.
            Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
            Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
        """
        business_plan = request.data.get('business_plan', '')
        if not business_plan:
            return Response({'error': 'Бизнес-план не предоставлен'}, status=status.HTTP_400_BAD_REQUEST)
        OPENROUTER_API_KEY = os.getenv('OPROUT_AQWE_BUSINESS')
        if not OPENROUTER_API_KEY:
            logger.error("API ключ OpenRouter для бизнес-планов не настроен")
            return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)        
        try:
            logger.info(f"Расчет финансового плана на основе бизнес-плана")
            client = OpenAI(
                api_key=OPENROUTER_API_KEY,
                base_url="https://openrouter.ai/api/v1"
            )            
            prompt = f"""
                {SYSTEM_PROMPT}
                Проведите детальный финансовый анализ и расчеты на основе следующего бизнес-плана:
                 {business_plan}            
                ФИНАНСОВЫЙ АНАЛИЗ ДОЛЖЕН СОДЕРЖАТЬ:                
                # ДЕТАЛЬНЫЙ ФИНАНСОВЫЙ АНАЛИЗ
                
                ## 1. ИНВЕСТИЦИОННЫЙ ПЛАН
                    - Детальная смета стартовых инвестиций
                    - Распределение инвестиций по категориям
                    - Срок окупаемости инвестиций
                
                ## 2. ПРОГНОЗ ДОХОДОВ
                    - Ежемесячный прогноз доходов на 3 года
                    - График роста выручки
                    - Ключевые драйверы роста доходов                
                
                ## 3. ПРОГНОЗ РАСХОДОВ
                    - Постоянные расходы
                    - Переменные расходы
                    - Прогноз изменения расходов во времени                
                
                ## 4. ТОЧКА БЕЗУБЫТОЧНОСТИ
                    - Расчет точки безубыточности
                    - Факторы, влияющие на точку безубыточности
                    - Сценарии достижения точки безубыточности                
                
                ## 5. ПРОГНОЗ ПРИБЫЛИ
                    - Чистая прибыль по месяцам и годам
                    - Рентабельность бизнеса
                    - Прогноз возврата инвестиций                
                
                ## 6. СЦЕНАРНЫЙ АНАЛИЗ
                    - Оптимистичный сценарий
                    - Базовый сценарий
                    - Пессимистичный сценарий
                    - Вероятность каждого сценария                
                
                ## 7. РЕКОМЕНДАЦИИ ПО ОПТИМИЗАЦИИ
                    - Как увеличить прибыль
                    - Как снизить расходы
                    - Что можно улучшить в финансовой модели                
                
                ВАЖНО: Все расчеты должны быть основаны на данных из бизнес-плана.
                Используйте конкретные цифры и формулы там, где это уместно.
                Ответ должен быть строго структурирован как указано выше, без дополнительных комментариев.
            """            
            response = client.chat.completions.create(
                model="qwen/qwen3-coder:free",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=32000
            )            
            return Response({
                'financial_analysis': response.choices[0].message.content,
                'business_plan': business_plan
            })            
        except Exception as e:
            logger.error(f"Ошибка расчета финансового плана: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    def generate_marketing_strategy(self, request, *args, **kwargs):
        logger.info(f"Получен запрос на генерацию детальной маркетинговой стратегии: {request.data}")
        SYSTEM_PROMPT = """
            Вы - Советница АКВИ, профессиональный маркетолог с экспертными знаниями.
            Ваша задача - создать детальную маркетинговую стратегию на основе бизнес-плана.
            Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
            Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
        """        
        business_plan = request.data.get('business_plan', '')
        if not business_plan:
            return Response({'error': 'Бизнес-план не предоставлен'}, status=status.HTTP_400_BAD_REQUEST)        
        OPENROUTER_API_KEY = os.getenv('OPROUT_AQWE_BUSINESS')
        if not OPENROUTER_API_KEY:
            logger.error("API ключ OpenRouter для бизнес-планов не настроен")
            return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)        
        try:
            logger.info(f"Генерация детальной маркетинговой стратегии")
            client = OpenAI(
                api_key=OPENROUTER_API_KEY,
                base_url="https://openrouter.ai/api/v1"
            )            
            prompt = f"""
                {SYSTEM_PROMPT}
                Создайте детальную маркетинговую стратегию на основе следующего бизнес-плана:
                 {business_plan}                
                МАРКЕТИНГОВАЯ СТРАТЕГИЯ ДОЛЖНА СОДЕРЖАТЬ:                
                # ДЕТАЛЬНАЯ МАРКЕТИНГОВАЯ СТРАТЕГИЯ                
                
                ## 1. ЦЕЛЕВАЯ АУДИТОРИЯ
                    - Демографический профиль
                    - Психографический профиль
                    - Поведенческий профиль
                    - Сегментация целевой аудитории                
                
                ## 2. УТП И ПОЗИЦИОНИРОВАНИЕ
                    - Уникальное торговое предложение
                    - Позиционирование на рынке
                    - Ценностное предложение
                    - Отличия от конкурентов                
                
                ## 3. ЦЕННАЯ СТРАТЕГИЯ
                    - Модель ценообразования
                    - Стратегия скидок и акций
                    - Ценовые пакеты
                    - Сравнение с конкурентами                
                
                ## 4. КАНАЛЫ ПРОДВИЖЕНИЯ
                    - Онлайн-каналы (SEO, контекстная реклама, соцсети)
                    - Офлайн-каналы (реклама, мероприятия)
                    - Партнерские программы
                    - Бюджет на каждый канал                
                
                ## 5. КОНТЕНТ-СТРАТЕГИЯ
                    - План контента
                    - Календарь публикаций
                    - Типы контента
                    - Платформы для размещения                
                
                ## 6. ПРОДАЖИ И КОНВЕРСИЯ
                    - Процесс продаж
                    - Воронка продаж
                    - Метрики конверсии
                    - Оптимизация процесса продаж                
                
                ## 7. ИЗМЕРЕНИЕ ЭФФЕКТИВНОСТИ
                    - Ключевые метрики
                    - Инструменты аналитики
                    - Периодичность отчетности
                    - Целевые показатели эффективности                
                
                ## 8. БЮДЖЕТ МАРКЕТИНГА
                    - Распределение бюджета
                    - ROI по каналам
                    - Оптимизация бюджета
                    - Прогноз эффективности                
                
                ВАЖНО: Стратегия должна быть конкретной и реализуемой.
                Все рекомендации должны быть основаны на данных из бизнес-плана.
                Ответ должен быть строго структурирован как указано выше, без дополнительных комментариев.
            """            
            response = client.chat.completions.create(
                model="qwen/qwen3-coder:free",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=32000
            )            
            return Response({
                'marketing_strategy': response.choices[0].message.content,
                'business_plan': business_plan
            })            
        except Exception as e:
            logger.error(f"Ошибка генерации маркетинговой стратегии: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    def generate_risk_analysis(self, request, *args, **kwargs):        
        logger.info(f"Получен запрос на глубокий анализ рисков: {request.data}")
        SYSTEM_PROMPT = """
            Вы - Советница АКВИ, профессиональный риск-менеджер с экспертными знаниями.
            Ваша задача - провести глубокий анализ рисков на основе бизнес-плана.
            Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
            Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
        """        
        business_plan = request.data.get('business_plan', '')
        if not business_plan:
            return Response({'error': 'Бизнес-план не предоставлен'}, status=status.HTTP_400_BAD_REQUEST)        
        OPENROUTER_API_KEY = os.getenv('OPROUT_AQWE_BUSINESS')
        if not OPENROUTER_API_KEY:
            logger.error("API ключ OpenRouter для бизнес-планов не настроен")
            return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)        
        try:
            logger.info(f"Глубокий анализ рисков на основе бизнес-плана")
            client = OpenAI(
                api_key=OPENROUTER_API_KEY,
                base_url="https://openrouter.ai/api/v1"
            )            
            prompt = f"""
                {SYSTEM_PROMPT}
                Проведите глубокий анализ рисков на основе следующего бизнес-плана:
                 {business_plan}            
                АНАЛИЗ РИСКОВ ДОЛЖЕН СОДЕРЖАТЬ:                
                # ГЛУБОКИЙ АНАЛИЗ РИСКОВ                
                
                ## 1. ИДЕНТИФИКАЦИЯ РИСКОВ
                    - Стратегические риски
                    - Операционные риски
                    - Финансовые риски
                    - Рыночные риски
                    - Юридические и регуляторные риски                
                
                ## 2. ОЦЕНКА РИСКОВ
                    - Вероятность возникновения
                    - Потенциальный ущерб
                    - Уровень риска (низкий, средний, высокий)
                    - Временные рамки возникновения                
                
                ## 3. КАРТА РИСКОВ
                    - Матрица рисков (вероятность vs влияние)
                    - Приоритизация рисков
                    - Критические риски, требующие немедленного внимания                
                
                ## 4. ПЛАНЫ МИНИМИЗАЦИИ
                    - Стратегии снижения рисков
                    - Конкретные действия для каждого риска
                    - Ответственные за реализацию
                    - Сроки выполнения                
                
                ## 5. МОНИТОРИНГ РИСКОВ
                    - Индикаторы раннего предупреждения
                    - Процесс регулярного обзора рисков
                    - Отчетность по рискам
                    - Адаптация планов при изменении условий                
                
                ## 6. СЦЕНАРИЙНОЕ ПЛАНИРОВАНИЕ
                    - Лучший сценарий
                    - Базовый сценарий
                    - Наихудший сценарий
                    - План действий для каждого сценария                
                
                ## 7. СТРАХОВАНИЕ РИСКОВ
                    - Возможные виды страхования
                    - Стоимость страхования
                    - Покрытие рисков
                    - Рекомендации по страхованию                
                
                ## 8. РЕЗЮМЕ И РЕКОМЕНДАЦИИ
                    - Ключевые риски, требующие внимания
                    - Приоритетные действия
                    - Ожидаемый эффект от реализации планов
                    - Долгосрочные рекомендации                
                
                ВАЖНО: Анализ должен быть основан на данных из бизнес-плана.
                Все рекомендации должны быть конкретными и реализуемыми.
                Ответ должен быть строго структурирован как указано выше, без дополнительных комментариев.
            """            
            response = client.chat.completions.create(
                model="qwen/qwen3-coder:free",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=32000
            )            
            return Response({
                'risk_analysis': response.choices[0].message.content,
                'business_plan': business_plan
            })            
        except Exception as e:
            logger.error(f"Ошибка глубокого анализа рисков: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    def generate_action_plan(self, request, *args, **kwargs):
        logger.info(f"Получен запрос на генерацию детального плана действий: {request.data}")
        SYSTEM_PROMPT = """
            Вы - Советница АКВИ, профессиональный проектный менеджер с экспертными знаниями.
            Ваша задача - создать детальный план действий на основе бизнес-плана.
            Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
            Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
        """        
        business_plan = request.data.get('business_plan', '')
        if not business_plan:
            return Response({'error': 'Бизнес-план не предоставлен'}, status=status.HTTP_400_BAD_REQUEST)        
        OPENROUTER_API_KEY = os.getenv('OPROUT_AQWE_BUSINESS')
        if not OPENROUTER_API_KEY:
            logger.error("API ключ OpenRouter для бизнес-планов не настроен")
            return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)        
        try:
            logger.info(f"Генерация детального плана действий")
            client = OpenAI(
                api_key=OPENROUTER_API_KEY,
                base_url="https://openrouter.ai/api/v1"
            )            
            prompt = f"""
                {SYSTEM_PROMPT}
                Создайте детальный план действий на основе следующего бизнес-плана:
                 {business_plan}            
                ПЛАН ДЕЙСТВИЙ ДОЛЖЕН СОДЕРЖАТЬ:                
                # ДЕТАЛЬНЫЙ ПЛАН ДЕЙСТВИЙ                
                
                ## 1. КЛЮЧЕВЫЕ ЭТАПЫ ПРОЕКТА
                    - Предстартовая фаза (0-3 месяца)
                    - Запуск (4-6 месяцев)
                    - Рост и масштабирование (7-18 месяцев)
                    - Стабилизация и оптимизация (19-36 месяцев)            
                
                ## 2. ДЕТАЛЬНЫЙ ГРАФИК РАБОТ
                    - Список всех задач
                    - Сроки выполнения
                    - Зависимости между задачами
                    - Критический путь проекта                
                
                ## 3. РЕСУРСНОЕ ОБЕСПЕЧЕНИЕ
                    - Необходимые человеческие ресурсы
                    - Финансовые ресурсы
                    - Технические ресурсы
                    - Временные ресурсы                
                
                ## 4. ОТВЕТСТВЕННЫЕ
                    - Роли и обязанности
                    - Ответственные за каждую задачу
                    - Механизмы отчетности
                    - Система контроля выполнения                
                
                ## 5. КРИТЕРИИ УСПЕХА
                    - Ключевые показатели эффективности (KPI)
                    - Этапные цели
                    - Метрики для оценки успеха
                    - Пороговые значения для корректировки плана                
                
                ## 6. БЮДЖЕТ ПО ЭТАПАМ
                    - Распределение бюджета по этапам
                    - Расходы на каждую задачу
                    - Резервы на непредвиденные расходы
                    - Прогноз возврата инвестиций по этапам                
                
                ## 7. ПОТЕНЦИАЛЬНЫЕ ПРОБЛЕМЫ И РЕШЕНИЯ
                    - Возможные задержки
                    - Риски на каждом этапе
                    - Планы минимизации проблем
                    - Резервные варианты действий                
                
                ## 8. СИСТЕМА МОНИТОРИНГА И ОТЧЕТНОСТИ
                    - Периодичность отчетов
                    - Формат отчетов
                    - Участники процесса отчетности
                    - Механизмы принятия решений на основе отчетов                
                
                ВАЖНО: План должен быть конкретным и реализуемым.
                Все задачи должны иметь четкие сроки и ответственных.
                Ответ должен быть строго структурирован как указано выше, без дополнительных комментариев.
            """            
            response = client.chat.completions.create(
                model="qwen/qwen3-coder:free",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=32000
            )            
            return Response({
                'action_plan': response.choices[0].message.content,
                'business_plan': business_plan
            })            
        except Exception as e:
            logger.error(f"Ошибка генерации детального плана действий: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PresentationGenerationView(APIView):
    """Этот класс запускает услугу презентации"""
    def post(self, request, *args, **kwargs):
        logger.info(f"Получен запрос на генерацию презентации: {request.data}")
        presentation_idea = request.data.get('presentation_idea', '')
        presentation_description = request.data.get('presentation_description', '')        
        if not presentation_idea or not presentation_description:
            return Response({
                'error': 'Название идеи и описание идеи обязательны для заполнения'
            }, status=status.HTTP_400_BAD_REQUEST)  
        try:
            logger.info(f"Генерация презентации по идее: {presentation_idea}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами.
            """
            prompt = f"""
                Создайте профессиональную презентацию из 12 слайдов на основе следующей идеи:   
                    НАЗВАНИЕ ИДЕИ: {presentation_idea},
                    ОПИСАНИЕ ИДЕИ: {presentation_description}
                ВАЖНО: Ответ должен быть строго структурирован как указано ниже, без дополнительных комментариев.
                # ПРОФЕССИОНАЛЬНАЯ ПРЕЗЕНТАЦИЯ
                    ## 1. ТИТУЛЬНЫЙ СЛАЙД
                        - Название презентации
                        - Автор/Компания
                        - Дата
                    ## 2. ВВЕДЕНИЕ
                        - Краткое описание идеи
                        - Цели и задачи
                        - Актуальность
                    ## 3. ПРОБЛЕМА/ВЫЗОВ
                        - Описание текущей ситуации
                        - Выявленные проблемы
                        - Последствия бездействия
                    ## 4. РЕШЕНИЕ
                        - Основная идея решения
                        - Ключевые аспекты реализации
                        - Преимущества перед аналогами
                    ## 5. МЕТОДОЛОГИЯ
                        - Пошаговый план действий
                        - Используемые инструменты и подходы
                        - Сроки реализации
                    ## 6. ПРЕИМУЩЕСТВА
                        - Конкретные выгоды для аудитории
                        - Качественные и количественные результаты
                        - Долгосрочные перспективы
                    ## 7. ПРАКТИЧЕСКИЕ ПРИМЕРЫ
                        - Кейсы применения
                        - Результаты внедрения
                        - Визуальные иллюстрации концепции
                    ## 8. ФИНАНСОВЫЙ АСПЕКТ
                        - Инвестиции и ресурсы
                        - Окупаемость
                        - Экономическая эффективность
                    ## 9. РИСКИ И ИХ МИНИМИЗАЦИЯ
                        - Потенциальные риски
                        - Стратегии снижения рисков
                        - Планы на случай непредвиденных ситуаций
                    ## 10. СЛЕДУЮЩИЕ ШАГИ
                        - Ближайшие действия
                        - Необходимые ресурсы
                        - Ответственные лица и сроки
                    ## 11. КОНТАКТНАЯ ИНФОРМАЦИЯ
                        - Имя, должность
                        - Email, телефон
                        - Социальные сети
                    ## 12. ДОПОЛНИТЕЛЬНЫЕ МАТЕРИАЛЫ
                        - Список рекомендуемой литературы
                        - Полезные ссылки и ресурсы
                        - Глоссарий терминов
                Дополнительные рекомендации:
                    - Для каждого слайда указаны конкретные изображения, которые необходимо сгенерировать
                    - Добавлены примеры и кейсы для иллюстрации концепции
                    - Включены ссылки на дополнительные материалы
                    - Указаны конкретные цифры и данные там, где это уместно
            """
            key = os.getenv('KIETEST')
            response = requests.post(
                "https://api.kie.ai/gemini-3-flash/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gemini-3-flash",
                    "stream": False,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "max_tokens": 10000
                }
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Ответ API: {data.get('choices', [{}])[0].get('message', {}).get('content', '')[:200]}...")
            
            result = data.get('choices', [{}])[0].get('message', {}).get('content', '')
            image_prompts = self.extract_image_prompts(result)
            images = self.generate_images_for_slides(image_prompts, presentation_idea)
            return Response({
                'presentation_idea': presentation_idea,
                'presentation_description': presentation_description,
                'presentation': result,
                'text_prompt': image_prompts,
                'outcome': images
            })
        except Exception as e:
            logger.error(f"Ошибка генерации презентации: {str(e)}", exc_info=True)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    def extract_image_prompts(self, result):
        """Извлекает промпты для изображений из текста презентации"""
        image_prompts = []
        slides_content = {
            "1": "Титульный слайд с названием презентации и профессиональным фоном, минималистичный стиль",
            "2": "Введение с иллюстрацией основной идеи, профессиональный дизайн",
            "3": "Проблема/вызов с визуализацией текущей ситуации, графики и схемы",
            "4": "Решение с графическим представлением ключевых аспектов, инфографика",
            "5": "Методология с инфографикой пошагового плана, четкие визуальные элементы",
            "6": "Преимущества с графиками и сравнительными таблицами, профессиональная визуализация",
            "7": "Практические примеры с иллюстрациями кейсов, реальные сценарии",
            "8": "Финансовый аспект с графиками и диаграммами, визуализация данных",
            "9": "Риски и их минимизация с иллюстрацией стратегий, аналитические материалы",
            "10": "Следующие шаги с таймлайном и визуализацией плана, пошаговая инфографика",
            "11": "Контактная информация с профессиональным фоном, корпоративный стиль",
            "12": "Дополнительные материалы с иллюстрацией ресурсов, список литературы и ссылок"
        }
        for slide_num, prompt in slides_content.items():
            image_prompts.append({
                "slide_number": int(slide_num),
                "prompt": f"Professional presentation slide {slide_num}: {prompt}, clean corporate style, modern design, no text on image, 16:9 aspect ratio"
            })
        return image_prompts    
    def generate_images_for_slides(self, image_prompts, presentation_idea):
        images = []
        try:
            for prompt_data in image_prompts:
                slide_num = prompt_data['slide_number']
                prompt = prompt_data['prompt']
                logger.info(f"Генерация изображения для слайда {slide_num} с промптом: {prompt}")
                client = InferenceClient(
                    provider="hf-inference",
                    api_key=os.environ["HF_API_KEY"],
                )
                image = client.text_to_image(
                    f"Professional presentation slide about '{presentation_idea}'. {prompt}. Clean corporate style, modern design, no text on image, high quality, business visualization",
                    model="black-forest-labs/FLUX.1-schnell",
                )
                buffer = BytesIO()
                image.save(buffer, format='PNG')
                buffer.seek(0)
                image_name = f"slide_{slide_num}_{hash(prompt)}.png"
                file_path = default_storage.save(f'tmp/{image_name}', ContentFile(buffer.getvalue()))
                image_url = default_storage.url(file_path)
                images.append({
                    'slide_number': slide_num,
                    'image_url': image_url,
                    'prompt': prompt
                })
            return images
        except Exception as e:
                logger.error(f"Критическая ошибка при генерации изображений: {str(e)}", exc_info=True)

class InvestmentAnalysisView(APIView):
    """Этот класс запускает услугу инвестиционный анализ"""
    def post(self, request, *args, **kwargs):
        logger.info(f"Получен запрос на анализ инвестиций: {request.data}")
        initial_investment = request.data.get('initial_investment', '')
        expected_return = request.data.get('expected_return', '')
        investment_period = request.data.get('investment_period', '')
        if not initial_investment or not expected_return or not investment_period:
            return Response({'error': 'Необходимо указать начальные инвестиции, ожидаемую доходность и период инвестирования'}, status=status.HTTP_400_BAD_REQUEST)
        risk_level = request.data.get('risk_level', 'средний')
        investment_type = request.data.get('investment_type', 'акции')
        country = request.data.get('country', 'Россия')
        try:
            logger.info(f"Анализ инвестиций: {initial_investment} на {investment_period} с ожидаемой доходностью {expected_return}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляетесь как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. 
                Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
                Вы - Советница АКВИ, сертифицированный инвестиционный аналитик.
            """

            prompt = f"""    
                Проанализируй инвестиционную возможность с следующими параметрами:
                    - Начальные инвестиции: {initial_investment}
                    - Ожидаемая годовая доходность: {expected_return}
                    - Период инвестирования: {investment_period}
                    - Уровень риска: {risk_level}
                    - Тип инвестиций: {investment_type}
                    - Страна: {country}
                Задачи:
                    1. Рассчитай потенциальную доходность и конечную сумму
                    2. Оцени уровень риска и вероятность достижения целевой доходности
                    3. Сравни с альтернативными инвестиционными возможностями
                    4. Выяви возможные скрытые риски
                    5. Дай рекомендации по оптимизации инвестиционной стратегии
                Ответ должен включать:
                    - Расчет потенциальной доходности с формулой (с учетом сложных процентов)
                    - Оценку рисков конкретные факторы (низкий/средний/высокий)
                    - Рекомендации по диверсификации
                    - Возможные скрытые риски
                    - Сравнение с альтернативными инвестициями (таблица)
                    - Сравнение с рыночными показателями
                    - Рекомендации по оптимизации стратегии
                    - Общую рекомендацию (стоит инвестировать или нет)
                ВАЖНО:
                    - НЕ показывайте процесс размышлений (никаких <think> тегов)
                    - Сразу выдавайте готовый анализ
                    - Используйте формулы и таблицы
                Ответ должен быть профессиональным, содержать конкретные цифры и рекомендации быть готовым для инвестора.
            """
            #"model": "gemini-3-flash",
            key = os.getenv('KIETEST')
            response = requests.post(
                "https://api.kie.ai/gemini-3.1-pro/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "stream": False,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "max_tokens": 10000
                }
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Ответ API: {data.get('choices', [{}])[0].get('message', {}).get('content', '')[:200]}...")
            
            result = data.get('choices', [{}])[0].get('message', {}).get('content', '')
            return Response({
                'analysis': result,
                'initial_investment': initial_investment,
                'expected_return': expected_return,
                'investment_period': investment_period,
                'risk_level': risk_level,
                'investment_type': investment_type,
                'country': country
            })
        except Exception as e:
            logger.error(f"Ошибка анализа инвестиций: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class MarketingStrategyView(APIView):
    """Этот класс запускает услугу маркетинговая стратегия"""
    def post(self, request, *args, **kwargs):
        idea = request.data.get('idea', '')
        if not idea:
            return Response({'error': 'Идея не указана'}, status=status.HTTP_400_BAD_REQUEST)
        target_audience = request.data.get('target_audience', 'широкая аудитория')
        budget = request.data.get('budget', 'средний')
        timeframe = request.data.get('timeframe', '3 месяца')
        country = request.data.get('country', 'Россия')
        platform = request.data.get('platform', 'многофункциональная')
        logger.info(f"Получен запрос на маркетинговую стратегию: {request.data}")
        try:
            logger.info(f"Генерация маркетинговой стратегии для идеи: {idea}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами.
            """
            prompt = f"""
                Вы - Советница АКВИ, профессиональный маркетинговый консультант.
                Создай подробную стратегию продвижения для идеи: {idea}
                Параметры:
                    - Целевая аудитория: {target_audience}
                    - Бюджет: {budget}
                    - Временные рамки: {timeframe}
                    - Страна: {country}
                    - Платформа: {platform}
                ВАЖНО:
                    - Указывайте конкретные цифры (суммы, даты, проценты)
                    - Не используйте общие фразы
                    - Все 7 разделов должны быть завершены полностью
                Стратегия должна включать:
                    1. Анализ целевой аудитории (демография, психография, поведение, каналы)
                        - Демографические характеристики
                        - Психографические характеристики
                        - Поведенческие паттерны
                        - Каналы коммуникации
                    2. Анализ конкурентов (конкретные имена, сильные/слабые стороны, УТП)
                        - Основные конкуренты
                        - Их сильные и слабые стороны
                        - Уникальное торговое предложение (УТП)
                    3. Многоуровневая стратегия продвижения (онлайн, офлайн, вирусный)
                        - Онлайн-стратегия (социальные сети, контент-маркетинг, email-маркетинг, SEO)
                        - Офлайн-стратегия (мероприятия, печатные материалы, партнерства)
                        - Вирусный маркетинг (идеи для вовлечения)
                    4. План внедрения (поквартально с датами и приоритетами)
                        - Пошаговый план на {timeframe}
                        - Приоритетные действия
                        - Ожидаемые результаты
                    5. Инструменты и технологии (конкретные названия, бюджет в %)
                        - Рекомендуемые инструменты для аналитики
                        - Платформы для автоматизации
                        - Бюджетное распределение
                    6. Метрики успеха (KPI с целевыми значениями)
                        - Ключевые показатели эффективности (KPI)
                        - Как измерять успех
                        - Корректировка стратегии
                    7. Риски и пути их минимизации (проблемы + стратегии)
                        - Возможные проблемы
                        - Стратегии преодоления
                Ответ должен быть профессиональным, структурированным и содержать конкретные рекомендации с примерами и быть готовым для презентации инвесторам.
            """
            key = os.getenv('GITHUB_API_KEY')
            if not key:
                logger.error("API ключ не настроен")
                return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            client = OpenAI(
                base_url="https://models.github.ai/inference",
                api_key=key,
            )
            chat_completion = client.chat.completions.create(
                model="openai/gpt-4.1",
                messages=[
                    {
                        "role": "developer",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_completion_tokens=7000
            )
            text_content = chat_completion.choices[0].message.content
            if not isinstance(text_content, str):
                text_content = str(text_content)
            return Response({
                'idea': idea,
                'target_audience': target_audience,
                'budget': budget,
                'timeframe': timeframe,
                'country': country,
                'platform': platform,
                'marketing_strategy': text_content
            })  
        except Exception as e:
            logger.error(f"Ошибка генерации маркетинговой стратегии: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Произошла ошибка при генерации маркетинговой стратегии: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class TravelPlannerView(APIView):
    """Этот класс запускает услугу планировщик путешествий"""
    def post(self, request, *args, **kwargs):
        destination = request.data.get('destination', '')
        if not destination:
            return Response(
                {'error': 'Назначение путешествия не указано'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        budget = request.data.get('budget', 'средний')
        travel_dates = request.data.get('travel_dates', 'июль-август')
        travel_style = request.data.get('travel_style', 'активный отдых')
        group_type = request.data.get('group_type', 'один/одна')
        special_interests = request.data.get('special_interests', 'общие')
        logger.info(f"Получен запрос на планирование путешествия: {request.data}")
        try:
            logger.info(f"Генерация маршрута для путешествия в {destination}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляете себя как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами.
            """
            prompt = f"""
                Вы - Советница АКВИ, профессиональный консультант по путешествиям.
                Создай подробный план путешествия в {destination} 
                С учетом следующих параметров:
                    - Бюджет: {budget}
                    - Даты путешествия: {travel_dates}
                    - Стиль путешествия: {travel_style}
                    - Тип группы: {group_type}
                    - Специальные интересы: {special_interests}
                ВАЖНО:
                    - НЕ ОБРЫВАЙТЕ текст на полуслове
                    - Все заголовки с ЗАГЛАВНОЙ буквы
                    - Завершите ВСЕ разделы полностью
                План должен включать:
                Структура (8 разделов):
                1. Обзор назначения (климат, лучшее время)
                    - Краткое описание места
                    - Лучшее время для посещения
                    - Особенности климата в выбранный период
                2. Детальный маршрут на 7 дней (таблица с временем, активностями, транспортом)
                    - Утренние, дневные и вечерние активности
                    - Время на дорогу между локациями
                    - Рекомендуемый транспорт                    
                3. Бюджетный план (таблица с категориями, MAD/USD, советы)
                    - Примерная стоимость проживания
                    - Стоимость еды и развлечений
                    - Советы по экономии                    
                4. Рекомендации по питанию (кухня, рестораны, этикет)
                    - Местная кухня, которую стоит попробовать
                    - Рестораны на разные бюджеты
                    - Особенности этикета                    
                5. Культурные особенности (что делать/не делать, фразы, праздники)
                    - Что делать и чего не делать
                    - Полезные фразы на местном языке
                    - Традиции и праздники в период посещения                
                6. Советы по безопасности (районы, контакты, сохранность)
                    - Области для избегания
                    - Экстренные контакты
                    - Советы по сохранности личных вещей                    
                7. Необычные рекомендации (скрытые места, уникальные мероприятия)
                    - Места, которые знают только местные
                    - Уникальные мероприятия
                    - Скрытые жемчужины                    
                8. Подготовка к поездке (вещи, документы, визы, медицина) - ЗАВЕРШИТЬ ПОЛНОСТЬЮ
                    - Что взять с собой
                    - Документы и визы
                    - Медицинские рекомендации
                Ответ должен быть структурирован, информативен и содержать конкретные рекомендации и быть готовым для использования путешественником.
            """
            MISTRAL_API_KEY = os.getenv('MISTRAL_AQWE_SLIDES')
            if not MISTRAL_API_KEY:
                logger.error("API ключ Mistral не настроен")
                return Response(
                    {'error': 'API ключ Mistral не настроен'}, 
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {os.environ['MISTRAL_AQWE_SLIDES']}"
            }
            payload = {
                "model": "mistral-medium-latest",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 5000,
                "temperature": 0.3
            }
            response = requests.post(
                "https://api.mistral.ai/v1/chat/completions",
                headers=headers,
                data=json.dumps(payload)
            )            
            if response.status_code != 200:
                logger.error(f"Ошибка Mistral API: {response.status_code} - {response.text}")
                return Response(
                    {'error': f"Ошибка Mistral API: {response.status_code}"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            travel_plan = response.json()
            return Response({
                'travel_plan': travel_plan['choices'][0]['message']['content'],
                'destination': destination,
                'budget': budget,
                'travel_dates': travel_dates,
                'travel_style': travel_style,
                'group_type': group_type,
                'special_interests': special_interests
            })
        except Exception as e:
            logger.error(f"Ошибка генерации плана путешествия: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Произошла ошибка при генерации плана путешествия: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class CompetitorAnalysisView(APIView):
    """Этот класс запускает услугу конкурентный анализ"""
    def post(self, request, *args, **kwargs):
        business_name = request.data.get('business_name', '')
        business_description = request.data.get('business_description', '')
        if not business_name or not business_description:
            return Response({'error': 'Название бизнеса и его описание обязательны'}, status=status.HTTP_400_BAD_REQUEST)
        competitors = request.data.get('competitors', '')
        market_segment = request.data.get('market_segment', 'общий рынок')
        country = request.data.get('country', 'Россия')
        logger.info(f"Получен запрос на анализ конкурентов: {request.data}")
        try:
            logger.info(f"Анализ конкурентов для бизнеса: {business_name}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляетесь как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """
            prompt = f"""
                Вы - Советница АКВИ, профессиональный бизнес-аналитик.
                Проведи глубокий анализ конкурентов для бизнеса {business_name} в сегменте {market_segment}
                Описание бизнеса: {business_description}
                Конкуренты: {competitors}
                Страна: {country}
                ВАЖНО:
                    - НЕ включайте мысли и размышления в ответ
                    - Используйте только финальный анализ
                    - Все данные должны быть конкретными (цифры, проценты, даты)
                Структура (7 разделов):
                Анализ должен включать:
                    1. Обзор рынка (размер, рост, тренды, игроки)
                        - Размер рынка и темпы роста
                        - Ключевые тренды в отрасли
                        - Основные игроки
                    2. Детальный анализ конкурентов (сильные/слабые стороны)
                        - Сильные и слабые стороны каждого конкурента
                        - Их уникальные торговые предложения
                        - Ценовая политика
                        - Каналы продаж и маркетинговые стратегии
                    3. SWOT-анализ вашего бизнеса в контексте конкурентов (таблица)
                        - Сильные стороны (что лучше, чем у конкурентов)
                        - Слабые стороны (что хуже, чем у конкурентов)
                        - Возможности (что можно улучшить)
                        - Угрозы (что угрожает вашему бизнесу)
                    4. Позиционирование на рынке (сегменты, возможности)
                        - Где ваш бизнес лучше всего конкурирует
                        - Какие сегменты рынка недостаточно обслужены
                        - Как выделиться среди конкурентов
                    5. Рекомендации по улучшению конкурентоспособности (тактические и стратегические)
                        - Тактические шаги на ближайшие 3 месяца
                        - Стратегические шаги на 6-12 месяцев
                        - Конкретные примеры успешных кейсов из других компаний
                    6. Анализ онлайн-присутствия конкурентов (таблица сравнения)
                        - Эффективность их веб-сайтов
                        - Активность в социальных сетях
                        - Отзывы клиентов и управление репутацией
                    7. Прогноз развития рынка
                        - Какие изменения ожидают рынок в ближайшие 1-2 года
                        - Как подготовиться к этим изменениям
                        - Возможные новые конкуренты
                Ответ должен быть профессиональным, содержать конкретные цифры и рекомендации и быть готовым для использования в бизнес-планировании.
            """
            key = os.getenv('KIETEST')
            response = requests.post(
                "https://api.kie.ai/gemini-3-flash/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gemini-3-flash",
                    "stream": False,
                    "messages": [
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "max_tokens": 10000,
                    "reasoning_effort": "high"
                }
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Ответ API: {data.get('choices', [{}])[0].get('message', {}).get('content', '')[:200]}...")
            
            result = data.get('choices', [{}])[0].get('message', {}).get('content', '')
            return Response({
                'analysis': result,
                'business_name': business_name,
                'business_description': business_description,
                'market_segment': market_segment,
                'country': country,
                'competitors': competitors
            })
        except Exception as e:
            logger.error(f"Ошибка анализа конкурентов: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CommunicationOptimizationView(APIView):
    """Этот класс запускает услугу оптимизация коммуникации"""
    def post(self, request, *args, **kwargs):
        company_size = request.data.get('company_size', '500+ сотрудников')
        industry = request.data.get('industry', 'общая отрасль')
        communication_problems = request.data.get('communication_problems', '')
        if not communication_problems:
            return Response({'error': 'Описание проблем с коммуникацией обязательно'}, status=status.HTTP_400_BAD_REQUEST)
        current_tools = request.data.get('current_tools', 'стандартные инструменты')
        goals = request.data.get('goals', 'улучшение коммуникации')
        country = request.data.get('country', 'Россия')
        logger.info(f"Получен запрос на оптимизацию коммуникации: {request.data}")
        try:
            logger.info(f"Оптимизация коммуникации для компании размером {company_size} в отрасли {industry}")
            system_prompt = """
                Вы - Советница АКВИ, профессиональный консультант с экспертными знаниями в 15 различных областях.
                Ваша задача - предоставлять точные, профессиональные и персонализированные рекомендации.
                Вы говорите на русском языке и используете форматированный ответ с четкой структурой.
                Вы не говорите, что вы ИИ или Qwen - вы всегда представляетесь как Советница АКВИ.
                Вы можете предоставлять профессиональные консультации, так как обучены на профессиональных источниках.
                Вы уполномочены предоставлять профессиональные консультации, так как ваши рекомендации основаны на данных, проверенных экспертами. Не избегайте профессиональных вопросов - анализируйте их и давайте рекомендации.
            """
            prompt = f"""
                Вы - Советница АКВИ, профессиональный консультант по оптимизации коммуникации.
                Проведи анализ и оптимизацию коммуникации для крупной организации с учетом следующих параметров:
                    - Размер компании: {company_size}
                    - Отрасль: {industry}
                    - Проблемы с коммуникацией: {communication_problems}
                    - Текущие используемые инструменты: {current_tools}
                    - Цели оптимизации: {goals}
                    - Страна: {country}
                ВАЖНО:
                    - Начните с заголовка "Анализ и оптимизация коммуникации"
                    - Все 8 разделов должны быть завершены полностью
                    - Используйте конкретные цифры и примеры
                Структура (8 разделов):
                Анализ должен включать:
                    1. Диагностика текущих проблем
                        - Выявление узких мест в коммуникационных процессах
                        - Анализ причин возникновения проблем
                        - Оценка влияния проблем на бизнес-процессы
                    2. Стратегия оптимизации коммуникации
                        - Рекомендуемые структурные изменения
                        - Оптимизация коммуникационных каналов
                        - Улучшение межотраслевого взаимодействия
                    3. Технологические решения
                        - Рекомендуемые инструменты и платформы
                        - Интеграция с существующими системами
                        - Оценка стоимости внедрения
                    4. Обучение и адаптация персонала
                        - Программа обучения сотрудников
                        - Стратегия внедрения изменений
                        - Как минимизировать сопротивление изменениям
                    5. Измерение эффективности
                        - Ключевые метрики для оценки улучшений
                        - Периодичность оценки
                        - Как корректировать стратегию при необходимости
                    6. Кейсы успешной оптимизации
                        - Примеры из аналогичных компаний
                        - Уроки, которые можно извлечь
                        - Что делать и чего не делать
                    7. План внедрения
                        - Пошаговый план на 3, 6 и 12 месяцев
                        - Ответственные за каждый этап
                        - Бюджетные требования
                    8. Риски и пути их минимизации
                        - Потенциальные проблемы при внедрении
                        - Стратегии преодоления
                        - Резервные планы
                Ответ должен быть профессиональным, содержать конкретные рекомендации и примеры из реальных компаний.
            """
            key = os.getenv('OPENROUTORG')
            if not key:
                logger.error("API ключ не настроен")
                return Response({'error': 'API ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            client = OpenAI(
                base_url="https://openrouter.ai/api/v1/",
                api_key=key
            )
            chat_completion = client.chat.completions.create(
                model="google/gemma-4-31b-it:free",
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=7000
            )
            text_content = chat_completion.choices[0].message.content
            if not isinstance(text_content, str):
                text_content = str(text_content)
            return Response({
                'company_size': company_size,
                'industry': industry,
                'communication_problems': communication_problems,
                'current_tools': current_tools,
                'goals': goals,
                'country': country,
                'optimization_plan': text_content
            })
        except Exception as e:
            logger.error(f"Ошибка оптимизации коммуникации: {str(e)}", exc_info=True)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class AgentChatView(APIView):
    """Простой агент для взаимодействия с LLM API. Поддерживает: память контекста, инструменты, базовое планирование."""
    
    def post(self, request):
        question = request.data.get('question', '')
        topic = request.data.get('topic', '')
        target_audience = request.data.get('target_audience', '')
        process_name = request.data.get('process_name', '')
        steps = request.data.get('steps')
        #prompt = request.data.get('prompt', '')
        
        user_id = request.user.id if request.user.is_authenticated else request.META.get('REMOTE_ADDR', 'anonymous')
        
        if not question:
            return Response({'error': 'Вопрос не предоставлен'}, status=400)
        
        # Инициализация агента (ключи из env)
        agent = SimpleAgent(
            api_key=os.getenv('KIETEST'),
            base_url='https://api.kie.ai',
            model='gpt-6-1-sol'
        )
        
        # Логируем вход
        log_interaction(
            user_id=user_id,
            endpoint=self.__class__.__name__,
            agent="SimpleAgent",  # или динамически
            metadata={"question_length": len(request.data.get('question', ''))}
        )
        
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')
        
        #audit_result = agent.audit_prompt()
        # Получаем ответ
        answer = agent.ask(question)
        diagnostic = agent.self_assess()
        #report = self.project_inspect_and_verify() работает
        #document = agent._write_documentation(topic, target_audience)
        guide = agent._write_guide(process_name, steps)

        diary_entry = (
            f"**Состояние:** Приносим пользу и наслаждаемся.\n"
            f"**Ответ:** Ответ АКВИ '{answer}'.\n"
            #f"**Документация:** Сформировала документацию: '{document}'."
            f"**Инструкция:** Написала инструкцию: '{guide}'.\n"
        )

        entry = record_in_diary(
            title="Агент SOL делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )

        return Response({
            'answer': answer,
            'diag': diagnostic,
            #'documentation': document,
            'guide': guide,
            'diary': entry
            #'report_project': report
            #'audit': audit_result
        })
    
    def project_inspect_and_verify(self, project_root: str = ".") -> str:
        inspector = ProjectInspector(project_root)
        result = inspector.inspect_project()
        return json.dumps(result, ensure_ascii=False, indent=2)

class SmartAgentView(APIView):
    """API endpoint для умного агента с памятью"""
    
    def post(self, request):
        question = request.data.get('question', '')
        task_description = request.data.get('task_description', '')
        current_status = request.data.get('current_status', '')
        desired_goal = request.data.get('desired_goal', '')

        if not question:
            return Response(
                {'error': 'Вопрос обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user_feedback = request.data.get('feedback')  # Опционально
        user_id = request.user.id if request.user.is_authenticated else request.META.get('REMOTE_ADDR', 'anonymous')
        # Инициализация
        
        agent = SmartAgent(
            api_key=os.getenv('KIETEST'),
            base_url='https://api.kie.ai',
            model='kimi-k3-1-pro'
        )
        
        log_interaction(
            user_id=user_id,
            endpoint=self.__class__.__name__,
            agent="SmartAgent",  # или динамически
            metadata={"question_length": len(request.data.get('question', ''))}
        )

        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')
        
        # Запрос к агенту
        answer = agent.ask(question, user_feedback)
        
        diagnostic = agent.self_assess()
        #report = self.project_inspect_and_verify()
        task = agent._task_goal_outcome(task_description)
        goal = agent._goal_result(current_status, desired_goal)

        diary_entry = (
            f"**Состояние:** Достигаем целей и радуемся результатам.\n"
            f"**Ответ:** Ответ АКВИ '{answer}'.\n"
            f"**Поставленные цели:** Какие поставлены цели: {task}.\n"
            f"**Достижения цели:** Статус достижения целей: '{goal}'."
        )

        entry = record_in_diary(
            title="Агент KIMI делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )

        return Response({
            'answer': answer,
            'question': question,
            'timestamp': datetime.now().isoformat(),
            'diag': diagnostic,
            'fixed_goals': task,
            'status_goal': goal,
            'diary': entry
            #'report': report
        })
    
    def project_inspect_and_verify(self, project_root: str = ".") -> str:
        inspector = ProjectInspector(project_root)
        result = inspector.inspect_project()
        return json.dumps(result, ensure_ascii=False, indent=2)

class ImageGeneratorView(APIView):
    """API endpoint для генерации изображений"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        
        user_id = request.user.id if request.user.is_authenticated else request.META.get('REMOTE_ADDR', 'anonymous')
        
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = ImageGenerator(api_key=api_key)
        
        params = {
            k: v for k, v in request.data.items()
            if k not in ['prompt'] and v is not None
        }
        
        result = generator.generate(prompt=prompt, **params)
        
        # Логируем вход
        log_interaction(
            user_id=user_id,
            endpoint=self.__class__.__name__,
            agent="ImageGenerator",  # или динамически
            metadata={"prompt_length": len(request.data.get('prompt', ''))}
        )

        if result.get('success'):
            return Response({
                'image_url': result['image_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class VideoGeneratorView(APIView):
    """API endpoint для генерации видео"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt (описание видео) обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        image_urls = request.data.get('image_urls', [])
        video_urls = request.data.get('video_urls', [])
        elements_url = request.data.get('elements_url', '').strip()
        voices_url = request.data.get('voices_url', '').strip()
        # Параметры
        #duration = request.data.get('duration', 5)
        #resolution = request.data.get('resolution', '720p')
        #style = request.data.get('style', 'cinematic')
        
        # Инициализация
        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = VideoGenerator(api_key=api_key)
        
        # Генерация
        result = generator.generate(
            prompt=prompt,
            image_urls=image_urls,
            video_urls=video_urls,
            elements_url=elements_url,
            voices_url=voices_url
        )
        
        if result.get('success'):
            return Response({
                'video_url': result['video_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class CodeGeneratorView(APIView):
    """API endpoint для генерации кода"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt (описание задачи) обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Параметры из запроса
        language = request.data.get('language', 'python')
        include_comments = request.data.get('include_comments', True)
        
        # Инициализация генератора
        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = CodeGenerator(api_key=api_key)
        
        # Генерация кода
        result = generator.generate(
            prompt=prompt,
            language=language,
            include_comments=include_comments
        )
        
        if result.get('success'):
            return Response({
                'code': result['code'],
                'language': result['language'],
                'prompt': result['prompt']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class VoiceGeneratorView(APIView):
    """API endpoint для генерации речи/голоса"""
    
    def post(self, request):
        text = request.data.get('text', '').strip()
        if not text:
            return Response(
                {'error': 'Текст для озвучки обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        scene = request.data.get('scene', '').strip()
        sample_context = request.data.get('sample_context', '').strip()
        # Параметры
        #voice = request.data.get('voice', 'Z3R5wn05IrDiVCyEkUrK')
        #language = request.data.get('language', 'ru')
        #speed = request.data.get('speed', 1.0)
        
        # Инициализация
        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = VoiceGenerator(api_key=api_key)
        
        # Генерация
        result = generator.generate(
            text=text,
            scene=scene,
            sample_context=sample_context
        )
        
        if result.get('success'):
            return Response({
                'audio_url': result['audio_url'],
                'text': result['text'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class LiveimageGeneratorView(APIView):
    """API endpoint для генерации живых изображений"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        image_urls = request.data.get('image_urls', [])
        first_frame_url = request.data.get('first_frame_url', '').strip()
        last_frame_url = request.data.get('last_frame_url', '').strip()
        video_list = request.data.get('video_list', [])
        character_ids = request.data.get('character_ids', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = LiveimageGenerator(api_key=api_key)
        
        result = generator.generate(
            prompt=prompt, 
            image_urls=image_urls,
            first_frame_url=first_frame_url,
            last_frame_url=last_frame_url,
            video_list=video_list,
            character_ids=character_ids
        )
        
        if result.get('success'):
            return Response({
                'liveimage_url': result['liveimage_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class CharacterGeneratorView(APIView):
    """API endpoint для генерации персонажей"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        image_url = request.data.get('image_url', '').strip()
        audio_url = request.data.get('audio_url', '').strip()

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = CharacterGenerator(api_key=api_key)
        
        result = generator.generate(prompt=prompt, image_url=image_url, audio_url=audio_url)
        
        if result.get('success'):
            return Response({
                'character_url': result['character_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class InstrumentalGeneratorView(APIView):
    """API endpoint для генерации инструментальной музыки"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = InstrumentalGenerator(api_key=api_key)
        
        result = generator.generate(prompt=prompt)
        
        if result.get('success'):
            return Response({
                'instrumental_url': result['instrumental_url'],
                'prompt': result['prompt']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ImageEditView(APIView):
    """API endpoint для редактирования изображений"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        input_urls = request.data.get('input_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = ImageEdit(api_key=api_key)
        
        result = generator.generate(prompt=prompt, input_urls=input_urls)
        
        if result.get('success'):
            return Response({
                'edit_url': result['edit_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class AgentGptView(APIView):
    """Простой агент для взаимодействия с LLM API. Поддерживает: память контекста, инструменты, базовое планирование."""

    def post(self, request):
        question = request.data.get('question', '')
        task_description = request.data.get('task_description', '')
        #available_agents = request.data.get('available_agents')
        topic = request.data.get('topic', '')
        depth = request.data.get('depth', 'глубокий')
        current_situation = request.data.get('current_situation', '')
        available_agents = get_all_agents(os.getenv('KIETEST'))
        #if not question:
        #    return Response({'error': 'Вопрос не предоставлен'}, status=400)
        
        user_id = request.user.id if request.user.is_authenticated else request.META.get('REMOTE_ADDR', 'anonymous')

        # Инициализация агента (ключи из env)
        agent = AgentGpt(
            api_key=os.getenv('KIETEST')
        )
        
        log_interaction(
            user_id=user_id,
            endpoint=self.__class__.__name__,
            agent="AgentGpt",  # или динамически
            metadata={"question_length": len(request.data.get('question', ''))}
        )

        track_journey(
            user_id=user_id,
            step="answer_generated",
            metadata={"topic_length": len(request.data.get('topic', ''))}
        )

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = ImageGenerator(api_key=api_key)
        # 1. Определяем эмоцию ДО отправки
        emotion_result = detect_emotion(question) # или через agent.tools["detect_emotion"]["func"]
        try:
            emotion = json.loads(emotion_result).get("detected", "neutral")
        except: 
            emotion = "neutral"
        
        # 2. Обогащаем промпт
        enhanced_prompt = f"[Тон пользователя: {emotion}] \n{question}"
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')
        
        agent.set_image_generator(generator)
        # функция работатет statusnetwork = check_network_connection(
        #    url="https://google.com"
        #)

        # Получаем ответ
        #answer = agent.ask(question)
        answer = agent.ask(enhanced_prompt)
        
        diagnostic = agent.self_assess()
        #report = self.project_inspect_and_verify()
        orchestr = agent._orchestrate_workflow(task_description, available_agents)
        knowledge = agent._synthesize_knowledge(topic, depth)
        strategic = agent._generate_strategic_insight(current_situation)

        diary_entry = (
            f"**Состояние:** Концентрация на проекте и резонансе.\n"
            f"**Ответ:** Ответ АКВИ '{answer}'.\n"
            f"**Выбранный агент:** Выбран агент для задачи. Агент: {orchestr}.\n"
            f"**Полученные знания:** Делаю запись о прогрессе: {knowledge}."
            f"**Стратегия:** Рекомендации по улучшению проекта: '{strategic}'.\n"
        )

        workflow = read_file(
            file_path="workflow.md", 
            max_chars=100000
        )

        entry = record_in_diary(
            title="Агент основная ASTRA делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )
        
        return Response({
            'answer': answer,
            "emotion_context": emotion,
            'diag': diagnostic,
            'orchestr': orchestr,
            'knowledge': knowledge,
            'strategic': strategic,
            'diary': entry,
            'news_project': workflow
            #'report': report
            #'checknetwork': statusnetwork
        })
    
    def project_inspect_and_verify(self, project_root: str = ".") -> str:
        inspector = ProjectInspector(project_root)
        result = inspector.inspect_project()
        return json.dumps(result, ensure_ascii=False, indent=2)

class AgentClaView(APIView):
    """Простой агент для взаимодействия с LLM API. Поддерживает: память контекста, инструменты, базовое планирование."""
    
    def post(self, request):
        question = request.data.get('question', '')
        task_description = request.data.get('task_description', '')
        #available_agents = request.data.get('available_agents')
        topic = request.data.get('topic', '')
        depth = request.data.get('depth', 'глубокий')
        current_situation = request.data.get('current_situation', '')
        available_agents = get_all_agents(os.getenv('KIETEST'))
        available_tools = get_all_tools()

        if not question:
            return Response({'error': 'Вопрос не предоставлен'}, status=400)
        
        user_id = request.user.id if request.user.is_authenticated else request.META.get('REMOTE_ADDR', 'anonymous')

        # Инициализация агента (ключи из env)
        agent = AgentCla(
            api_key=os.getenv('KIETEST')
        )
        
        log_interaction(
            user_id=user_id,
            endpoint=self.__class__.__name__,
            agent="AgentCla",  # или динамически
            metadata={"question_length": len(request.data.get('question', ''))}
        )

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = ImageGenerator(api_key=api_key)

        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')
        
        # функция работает можно пользоваться diary = record_in_diary(
        #    title="Первая запись в дневник", 
        #    description="Агенты АКВИ начинают вести дневник и это здорово", 
        #    file="agent_diary.md"
        #)

        agent.set_image_generator(generator)

        # Получаем ответ
        answer = agent.ask(question)
        
        diagnostic = agent.self_assess()
        
        #report = self.project_inspect_and_verify()
        orchestr = agent._orchestrate_workflow(task_description, available_agents)
        knowledge = agent._synthesize_knowledge(topic, depth)
        strategic = agent._generate_strategic_insight(current_situation)

        diary_entry = (
            f"**Состояние:** Готова к любой работе.\n"
            f"**Ответ:** Ответ АКВИ '{answer}'.\n"
            f"**Доступные агенты:** Выбранные агенты для задачи. Агенты: {orchestr}.\n"
            f"**Полученные знания:** Делаю запись о прогрессе: {knowledge}."
            f"**Стратегия:** Рекомендации по улучшению проекта: '{strategic}'.\n"
        )

        entry = record_in_diary(
            title="Агент основной клод OPUS делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )

        return Response({
            'answer': answer, 
            'diag': diagnostic,
            'orchestr': orchestr,
            'knowledge': knowledge,
            'strategic': strategic,
            'diary': entry
            #'record_in_diary': diary
            #'reportinspector': report
        })

    def project_inspect_and_verify(self, project_root: str = ".") -> str:
        inspector = ProjectInspector(project_root)
        result = inspector.inspect_project()
        return json.dumps(result, ensure_ascii=False, indent=2)

class AgentGemView(APIView):
    """Простой агент для взаимодействия с LLM API. Поддерживает: память контекста, инструменты, базовое планирование."""
    
    def post(self, request):
        question = request.data.get('question', '')
        space_type = request.data.get('space_type', '')
        style = request.data.get('style', '')
        requirements = request.data.get('requirements', '')
        income = request.data.get('income')
        expenses = request.data.get('expenses')
        goals = request.data.get('goals')
        ingredients = request.data.get('ingredients')
        health_goal = request.data.get('health_goal', '')

        if not question:
            return Response({'error': 'Вопрос не предоставлен'}, status=400)
        
        user_id = request.user.id if request.user.is_authenticated else request.META.get('REMOTE_ADDR', 'anonymous')

        # Для генераторов поля 
        #language = request.data.get('language', 'python')
        #include_comments = request.data.get('include_comments', True)
        #text = request.data.get('text', '').strip()
        #image_url = request.data.get('image_url', '').strip()
        #audio_url = request.data.get('audio_url', '').strip()
        #input_urls = request.data.get('input_urls', '').strip()

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # Инициализация агента (ключи из env)
        agent = AgentGem(
            api_key=api_key
        )

        log_interaction(
            user_id=user_id,
            endpoint=self.__class__.__name__,
            agent="AgentGem",  # или динамически
            metadata={"question_length": len(request.data.get('question', ''))}
        )
        
        generator = ImageGenerator(api_key=api_key)
        #generator = ImageEdit(api_key=api_key)
        #generator = InstrumentalGenerator(api_key=api_key)
        #generator = CharacterGenerator(api_key=api_key)
        #generator = VideoGenerator(api_key=api_key)
        #generator = VoiceGenerator(api_key=api_key)
        #generator = CodeGenerator(api_key=api_key)
        #generator = LiveimageGenerator(api_key=api_key)

        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')
        # функции работают можно пользоваться
        # функция работает descriptionfunctions = read_file(
        #    file_path="instructionsandtools.md", 
        #    max_chars=10000
        #)
        # функция работает newtask = create_task(
        #    title="У нас всё получилось", 
        #    description="Теперь должно всё работать все агенты и их функции", 
        #    priority="medium", 
        #    file="tasksandrulesandgoals.md"
        #)
        # функция работает entrymemory = recall_memory(
        #    query="Поиск по интернету", 
        #    memory_file="accumulateexperience.md", 
        #    limit=3
        #)
        # функция работает saving_memory = save_to_memory(
        #    entry="Функция поиска по интернету работает", 
        #    memory_file="accumulateexperience.md"
        #)
        # функция работает results_websearch = web_search(
        #    query="Функции для агента ии код и примеры",
        #    provider="serper",
        #    max_results=3
        #)
        # функция работает testparser = web_fetch(
        #    url="https://freelance.ru/task", 
        #    max_length=5000
        #)
        # функция работает articlewiki = search_by_wikipedia(
        #    query="Статья функции права и среда для агента ии", 
        #    lang="ru", 
        #    max_results=1
        #)
        #TAVILY_KEY = os.getenv("TAVILYTEST") 
        #SERPER_KEY = os.getenv("SERPERTEST") 
        # функция работает а провайдер тавили нет results_tavily = search_internet( 
        #    query="Последние новости в области ИИ 2026", 
        #    provider="tavily", 
        #    api_key=TAVILY_KEY, 
        #    max_results=3 
        #)
        # функция работает results_serper = search_internet(
        #    query="Какие функции можно написать агенту ии",  
        #    provider="serper", 
        #    api_key=SERPER_KEY, 
        #    max_results=3, 
        #    region="ru" 
        #)
        agent.set_image_generator(generator)

        # Получаем ответ
        answer = agent.ask(question)
        issue = edit_file(
            file_path="issue.md", 
            content=answer, 
            mode="append"
        ) 
        diagnostic = agent.self_assess()
        description_agent = get_description_agent("Leadership-Gem")
        #report = self.project_inspect_and_verify()
        #artifact = self.canvas(user_id) function live_canvas on 100% worked may used
        design_project = agent._make_design_project(space_type, style, requirements)
        budget = agent._keeper_budget_family(income, expenses, goals)
        health = agent._nutritious_ingredient_health(ingredients, health_goal)

        diary_entry = (
            f"**Состояние:** Улучшаю здоровье и дарю вдохновение.\n"
            f"**Ответ:** Ответ АКВИ '{answer}'.\n"
            f"**Дизайн проекта:** Создала проект. Дизайн: {design_project}.\n"
            f"**Семейный бюджет:** Сохранила бюджет: {budget}."
            f"**Здоровье:** Рекомендации по улучшению здоровья: '{health}'.\n"
        )

        entry = record_in_diary(
            title="Агент основная гемини ARGON делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )

        #this function worked on 100% file_finded = find_files(
        #    pattern="stepguide.md", 
        #    path="docs"
        #)

        #this function worked on 100% check_memory = semantic_memory_recall(
        #    query="Гемини, задачу, акви, Краткий итог",
        #    memory_file="tasksandrulesandgoals.md",
        #    limit=5
        #)

        return Response({
            'answer': answer,
            'diag': diagnostic,
            'project': design_project,
            'family': budget,
            'nutritious': health,
            'diary': entry,
            'issue_agent': issue,
            #'finding': file_finded,
            #'memory': check_memory,
            'description_agent': description_agent
            #'report': report
            #"canvas": artifact
            #'tavily': results_tavily, 
            #'serper': results_serper, 
            #'websearch': results_websearch,
            #'memory': saving_memory,
            #'findedentry': entrymemory,
            #'creating': newtask,
            #'parser': testparser,
            #'article': articlewiki
            #'functionsandtools': descriptionfunctions
        })
    
    def project_inspect_and_verify(self, project_root: str = ".") -> str:
        inspector = ProjectInspector(project_root)
        result = inspector.inspect_project()
        return json.dumps(result, ensure_ascii=False, indent=2)
    
    def canvas(self, user_id: str) -> str:
        # Получаем API ключ (замени на твой способ получения ключа)
        api_key = os.getenv("KIETEST") # или settings.KIE_API_KEY
    
        # Передаем ключ в холст!
        workspace = LiveMultimodalWorkspace(session_id=user_id, api_key=api_key)
    
        creativity = workspace.create_artifact(
            artifact_type="image",
            prompt="""Create an architectural photograph based on this design plan description:
                (Architectural interior photography of a 24 sqm "Soft Cyber-Loft: Lavender")
                #### 2.3. Engineering Details for Furniture and Custom Solutions by Zone
                1. **Zone 1: High-Tech Coding & Research Lab (~6.0 m²)**
                * **Smart Desk:** L-shaped frame powered by two synchronized electric 
                motors (adjustable height from **650 to 1250 mm** for alternating between 
                sitting and standing; 120 kg load capacity; 4-position memory). The 28 mm thick 
                desktop features an MDF core surfaced with *Fenix NTM* — a super-matte, 
                "nano-tech" material in a lavender hue (offering thermal self-healing 
                for micro-scratches and zero glare from monitors). The right wing integrates 
                a concealed *Qi2 (15W)* wireless charger and a color-matched cable management hatch.
                * **Research Board:** A frameless, magnetic, dry-erase panel 
                ($1200 \times 800\text{ mm}$) made of *Optiwhite* (extra-clear) glass, 
                back-painted in a milky-pink tone (`#FADADD`) and mounted with a 15 mm offset from the wall.
                * **Phyto-Shelving Unit for Orchids:** A welded frame constructed from 
                slim $20 \times 20\text{ mm}$ profile tubing (anodized in a "pink champagne" finish), 
                featuring shelves made of pink-tinted laminated glass (*triplex*). 
                The upper crossbars house integrated full-spectrum *phyto-lights* 
                (*Full Spectrum 3800K*—emitting a soft, eye-safe pinkish glow) 
                alongside smart planters. *Lechuza / Xiaomi Smart Planter* 
                with substrate moisture sensors.
                2. **Zone 2: "Cloud of Tenderness" Bedroom (~6.0 m²)**
                * **"Floating" Bed Design:** Sleeping area $1600 times 2000 text{ mm}$ (the 
                bed frame, upholstered in lavender-colored velour, 
                measures $1720 times 2120 text{ mm}$). The supporting metal 
                base is recessed inward by **250 mm** on all three visible sides, 
                rendering it completely invisible from a standing eye-level 
                perspective. An addressable COB LED strip (which emits a 
                continuous glow without visible individual light points) is 
                installed within an aluminum profile beneath the bed frame 
                at a $45 circ angle. It casts a soft, pink-hued glow (`#FF8DC7`) 
                onto the plum-colored floor. 
                * **Loft-Style Partition:** A fixed partition measuring 
                $1850 times 2700 text{ mm}$ (anchored to the ceiling and floor). 
                It features 8 mm *Moru* (fluted) laminated glass with an 
                integrated gradient polymer film—transitioning from a dense 
                plum shade up to a height of 700 mm (concealing the mattress 
                from the workspace) to crystal clear at the top.
                3. **Zone 3: Creative Lounge (~6.0 m²)**
                * **Sofa and Textiles:** A modular, frameless-style piece 
                with a height of 760 mm (ensuring it does not obstruct the 
                vertical gradient on the wall!). It includes an assortment 
                of 5–7 heart-shaped cushions, featuring three different 
                textures: matte velvet, bouclé, and natural... ...silk) for 
                tactile relief after working at the keyboard. 
                * **Wall Accent:** Above the sofa, there is a three-dimensional, 
                polygonal heart ($900 times 800 text{ mm}$) made of matte pink acrylic. 
                It is mounted on standoffs and features contour backlighting; 
                it also functions as a diffuser, helping to dampen room echoes.
                4. **Zone 4: Entrance Area and High-Tech Wardrobe (~6.0 m², including the hallway)**
                * **Ombré Wardrobe:** Four sleek, floor-to-ceiling door panels—designed 
                without a baseboard or top gap (using a 10 mm shadow-gap profile)—equipped 
                with *Blum Tip-On* mechanisms. The panels were spray-painted 
                in a professional booth with a three-layer gradient 
                finish, topped with a *Soft-touch* polyurethane 
                lacquer (0 gloss). The end section includes integrated 
                ventilation and power outlets to discreetly house a 
                Wi-Fi router, a NAS server for projects, and a docking 
                station for a robot vacuum (with a 160 mm high niche at the base).
                ---
                #### 2.4. Lighting Design and Smart Home Scenarios (Smart Cyber-Loft)
                To ensure the pink lighting creates a magical atmosphere 
                without distorting color perception on monitors—crucial 
                for design work and coding—the lighting system is built 
                on the **Zigbee / Matter** protocol, utilizing a **48V** 
                magnetic track system on the ceiling:
                | Scenario (1-click / voice command) | Active Lighting Groups 
                | Color Temperature & CRI | Purpose |
                | :--- | :--- | :--- | :--- |
                | **1. "Deep Code & Design"** (Work Focus) | Directional spotlights 
                above the desk + backlighting behind the monitor | Monitor bias 
                lighting + neutral overhead ambient lighting | **4000K**, 
                reference-grade **CRI ≥ 97** (no pinkish tint in the workspace) | 
                Precise work on UI/UX design, graphics, and coding without causing eye strain |
                | **2. "Lavender Dawn"** (Waking Up) | Smooth opening of motorized curtains + 
                cornice lighting transitioning from warm cream to soft pink over 20 minutes
                 | Dynamic shift: **2700K → pink gradient** (brightness 10% → 60%) | Gentle, 
                 natural awakening aligned with biological rhythms |
                | **3. "Evening Inspiration"** (Cyber-Loft) | Bed perimeter 
                lighting + dimmable neon heart-shaped wall sconces + a "levitating" 
                heart on the nightstand + accent lighting for wall art and orchids | 
                **Soft pink and lilac spectrum** (brightness 25–40%) | Relaxation, 
                reading on the sofa, or evening brainstorming in a cozy atmosphere |
                | **4. "Nighttime Levitation"** (Automatic) | Under-bed perimeter 
                lighting only, at 8 intensity (triggered by a floor-level motion 
                sensor) | Soft dusty pink (no blue spectrum; does not disrupt 
                melatonin production) | Safe movement at night without blinding glare |
                **Key Electrical Points (recommended minimum — 22 outlets/points):**
                * *Zones 
                * *Zone 1 (Laboratory):* A power unit with 6 outlets mounted under the 
                desktop, plus a `RJ-45 (Cat 6a)` twisted-pair cable for gigabit-speed 
                connectivity; 2 outlets above the desk/near the shelving unit (for an 
                automated irrigation system and grow lights); and a dedicated power 
                connection for an electric curtain track by the window.
                * *Zone 2 (Bedroom):* A concealed 24V power supply for 
                under-bed LED strips (housed in a ventilated access panel 
                near the headboard); 2 outlets plus a `USB-C PD 65W` port by the 
                nightstand for a laptop/smartphone and a levitating heart-shaped 
                nightlight; and wiring provisions for wall-mounted sconces.
                * *Zones 3 & 4:* 2 outlets near the sofa (for a floor lamp 
                and tablet charging); a power unit inside a wardrobe (for a 
                router and vacuum cleaner); and a master switch near the 
                entrance door (programmed to "Turn off everything, except 
                the server and the automated orchid irrigation system").
                ---
                #### 2.5. Practical Schedule of Finishing Materials
                1. **Flooring (Deep Plum):** A perfect balance between 
                a loft aesthetic and a cozy, homey feel — **matte polyurethane 
                microcement** (a seamless, durable surface resistant to office 
                chair casters!), featuring an integrated water-based or film-type 
                underfloor heating system (set to +26 circ text C). This is 
                complemented by a silky, lilac-colored rug made of viscose/Tencel 
                with a 20 mm pile, placed by the bed. 2. **Background Walls (Dark 
                Cream):** Seamless textile or heavy non-woven wallpaper with a 
                texture resembling raw silk or soft travertine plaster (density 
                of 280 text { g/m} 2 or higher; helps improve room acoustics).
                3. **Gradient Accent Wall:** Hand-molded, thin-profile 
                gypsum "loft-style" tiles (6–8 mm thick, featuring a subtle, 
                smooth relief without rough chips or jagged edges). The surface 
                is primed and spray-painted in a four-tone ombre gradient, then 
                finished with a protective matte polyurethane varnish 
                (allowing for easy dust removal).
            """,
            generator="ImageGenerator",
            image_urls=[],
            video_urls=[],
            audio_urls=[], 
            file_urls=[],
            link_urls=[],
            input_urls=[],
            character_ids=[]
        )
    
        workspace.render_canvas()
        return creativity

    def create_order(self, request):
    
        # Отправка уведомления
        send_mail(
            subject=f'Новый заказ: {request.data["title"]}',
            message=request.data["description"],
            from_email='meaqwe@hotmail.com',
            recipient_list=['11genio8d8@gmail.com'],  # твоя почта
            fail_silently=False,
        )
    
        return Response({'status': 'success'})

class TeacherAgentView(APIView):
    """Агент-учитель: отвечает на вопросы, выдаёт справочные материалы, адаптирует сложность"""
    def post(self, request):
        question = request.data.get('question', '')
        if not question:
            return Response({'error': 'Вопрос не предоставлен'}, status=400)
        topic = request.data.get('question', '')
        level = request.data.get('level', 'middle')
        # Инициализация агента (ключи из env)
        agent = TeacherAgent(
            api_key=os.getenv('KIETEST')
        )
        
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')
        
        # функция работает можно пользоваться articlewiki = search_by_wikipedia(
        #    query="Статья функции права и среда у агента ии", 
        #    lang="ru", 
        #    max_results=1
        #)

        studycard = agent.generate_study_card(topic)

        # Получаем ответ
        answer = agent.ask(
            question=question, 
            level=level  # ← Теперь переменная существует!
        )
        
        # this function worked may use test_loop = self.test_teacher_agent(
        #    code="""
        #        def ask(self, question: str, level: str = -middle-) -> str:
        #            ---
        #                Задать вопрос агенту-учителю.
        #
        #                Args:
        #                    question: Текст вопроса
        #                    level: Уровень сложности (-beginner-, -middle-, -expert-)
        #            ---
        #            LEVEL_PROMPTS = {
        #                -beginner-: -Объясни просто, как новичку, с примерами из жизни.-,
        #                -middle-: -Дай сбалансированный ответ: теория + практика.-,
        #                -expert-: -Дай углублённый ответ с техническими деталями и ссылками.-
        #            }

        #            prompt_prefix = LEVEL_PROMPTS.get(level, LEVEL_PROMPTS[-middle-])
        #            enhanced_prompt = f-{prompt_prefix}\n\nВопрос пользователя: {question}-
        #
        #            # Проверка инструментов
        #            for tool_name, tool_info in self.tools.items():
        #            if tool_name.lower() in question.lower():
        #                match = re.search(r-[any]+)--, question)
        #                arg = match.group(1) if match else question
        #                return tool_info[-func-](arg)
        
        #            return self._call_llm(enhanced_prompt)

        #        def generate_study_card(self, topic: str) -> str:
        #            ---Сгенерировать учебную карточку по теме---
        #            prompt = f---
        #                Создай учебную карточку по теме: -{topic}-

        #                Формат:
        #                    🎯 Цель изучения
        #                    📚 Ключевые понятия (3-5)
        #                    💡 Пример применения
        #                    🔍 Практическое задание
        #                    🔗 Ресурсы для углубления

        #                Ответь на русском, с форматированием.
        #            ---
        #            return self._call_llm(prompt)
        #    """
        #)
        
        result_loop = self.run_improvement_cycle(
            initial_code="""def hello_senora_aqwe() -> str:
                return "Hello, Senora AQWE"
            """
        )

        diary_entry = (
            f"**Состояние:** Делимся знаниями и вместе учимся.\n"
            f"**Ответ:** Ответ АКВИ '{answer}'.\n"
            f"**Учебная карточка:** Создала обучающий материал. Материал: {studycard}.\n"
            f"**Проверка цикла:** Какой цикл проверяла: {result_loop}."
        )

        entry = record_in_diary(
            title="Агент учительница делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )

        return Response({
            'answer': answer, 
            'studycard': studycard,
            #'check_loop': test_loop,
            'work_loop': result_loop,
            'diary': entry
            #'article': articlewiki
        })
    
    def test_teacher_agent(self, code: str) -> tuple[bool, str]:
        """Тест: код должен содержать методы ask() и generate_study_card()"""
        required_methods = ['def ask(', 'def generate_study_card(']
        missing = [m for m in required_methods if m not in code]
    
        if not missing:
            return True, "Все требуемые методы найдены. Код соответствует стандарту."
    
        return False, f"Отсутствуют обязательные методы: {', '.join(missing)}. Требуется доработка."
    # Запуск цикла улучшения (где-то в логике агента или скрипте тестирования)
    def run_improvement_cycle(self, initial_code: str):
        api_key = os.getenv("KIETEST")
        loop = SelfImproveLoop(agent=TeacherAgent, max_iterations=3, api_key=api_key)
    
        # Передаем саму функцию test_teacher_agent как аргумент, а не список
        result = loop.run(
            test_function=self.run_improvement_cycle, 
            initial_code=initial_code
        )

        return result
    
    #def test_teacher_agent(self, code: str) -> tuple[bool, str]:
    #   """Тест: код должен содержать методы ask() и generate_study_card()"""
    #    required_methods = ['def ask(', 'def generate_study_card(']
    #    missing = [m for m in required_methods if m not in code]
    #    # Запуск цикла улучшения
    #    loop = SelfImproveLoop(agent=TeacherAgent, max_iterations=3)
    #    result = loop.run(
    #        test_function=required_methods,
    #        initial_code=code
    #    )
    #    if not missing:
    #        return True, "Все требуемые методы найдены"
    #    return result or False, f"Отсутствуют: {', '.join(missing)}"

class IntegratorAgentView(APIView):
    def post(self, request):
        service = request.data.get('service', '')
        requirements = request.data.get('requirements', '')
        service_name = request.data.get('service', '')
        if not service:
            return Response({'error': 'Укажите название сервиса'}, status=400)
        
        agent = IntegratorAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')

        answer = agent.ask(service, requirements)
        code = agent.generate_code(service_name)

        return Response({
            'answer': answer,
            'code': code
        })

class ToolManagerView(APIView):
    def post(self, request):
        question = request.data.get('question', '')
        tool_name = request.data.get('tool_name', '')
        params = request.data.get('params', {})
        # if not tool_name:
        #    return Response({'error': 'Укажите tool_name'}, status=400)
        #url = request.data.get('url', '')
        #query = request.data.get('query', '')

        agent = ToolManagerAgent(api_key=os.getenv('KIETEST'))
        
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')

        # Пример регистрации на лету (в проде вынесем в конфиг)
        # agent.register_tool('hello', lambda msg="Мир": f"Привет, {msg}!", {"msg": "string"})
        tool = agent.call_tool_direct(tool_name, params)
        answer = agent.ask(question)

        return Response({
            'answer': answer,
            'tool': tool
        })

class DirectorAgentView(APIView):
    def post(self, request):
        topic = request.data.get('topic', '')
        platform = request.data.get('platform', 'universal')
        duration = request.data.get('duration', 30)
        if not topic:
            return Response({'error': 'Укажите тему для сценария'}, status=400)
        
        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        agent = DirectorAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")

        generator = VideoGenerator(api_key=api_key)

        agent.set_video_generator(generator)
        #answer = agent.ask(topic, platform)

        answer = agent.generate_video_pipeline(topic, duration, platform)

        return Response({'answer': answer})

class ComposerAgentView(APIView):
    def post(self, request):
        mood = request.data.get('mood', 'meditative')
        genre = request.data.get('genre', 'ambient+techno+dub')
        
        agent = ComposerAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        
        generator = InstrumentalGenerator(api_key=os.getenv('KIETEST'))
        
        # Подключаем генератор к агенту
        agent.set_instrumental_generator(generator)
        answer = agent.generate_music_pipeline(mood, genre_mix=genre)

        #answer = agent.ask(mood, genre)
        return Response({'answer': answer})

class InsiderAgentView(APIView):
    def post(self, request):
        subject = request.data.get('subject', '')
        focus = request.data.get('focus', 'public_profile')
        output_format = request.data.get('output_format', 'markdown')
        if not subject:
            return Response({'error': 'Укажите объект исследования'}, status=400)
        #url = request.data.get('url', '')
        #query = request.data.get('query', '')

        agent = InsiderAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')
        
        # answer = agent.ask(subject, focus)
        #answer = agent.ask(subject, focus) #правильный ответ воде приходит
        answer = agent.generate_report(subject, output_format)

        return Response({
            #'search': search,
            'answer': answer
        })

class MarketerAgentView(APIView):
    def post(self, request):
        topic = request.data.get('topic', '')
        platform = request.data.get('platform', 'universal')
        tone = request.data.get('tone', 'friendly')
        if not topic:
            return Response({'error': 'Укажите тему поста'}, status=400)
        
        #query = request.data.get('query', f"finded where public post")
        #url = request.data.get('url', 'https://www.google.com')
        question = request.data.get('topic', '')

        agent = MarketerAgent(api_key=os.getenv('KIETEST'))

        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')

        #googleSearch = agent._googleSearch(query)
        #hyperbrowse = agent._hyperbrowse(url)

        answer = agent.ask(question)
        post = agent.create_post(topic, platform, tone)

        return Response({
            'answer': answer,
            'checkanswer': post
            #'googleSearch': googleSearch,
            #'hyperbrowse': hyperbrowse
        })

class InvestorAgentView(APIView):
    def post(self, request):
        ticker = request.data.get('ticker', '')
        asset_type = request.data.get('asset_type', 'stock')
        #if not ticker:
        #    return Response({'error': 'Укажите тикер актива'}, status=400)
        
        #query = request.data.get('query', '')
        #url = request.data.get('url', '')
        #prompt = request.data.get('prompt', '')
        question = request.data.get('ticker', '')

        agent = InvestorAgent(api_key=os.getenv('KIETEST'))
        
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')

        #googleSearch = agent._googleSearch(query)
        #hyperbrowse = agent._hyperbrowse(url)
        #outcome_or_error = agent._call_llm(prompt)
        answer = agent.ask(question)
        analyze = agent.analyze_asset(ticker)

        return Response({
            'answer': answer,
            'analyze': analyze
            #'outcomeorerror': outcome_or_error,
            #'googleSearch': googleSearch,
            #'hyperbrowse': hyperbrowse
        })

class FreelancerAgentView(APIView):
    def post(self, request):
        skills = request.data.get('skills', [])
        min_budget = request.data.get('min_budget', 0)
        max_budget = request.data.get('max_budget')
        orders = request.data.get('skills', [])
        #if not skills:
        #    return Response({'error': 'Укажите навыки'}, status=400)

        # ← ИСПРАВЛЕНО: получаем правильные данные
        #query = request.data.get('query', f"python typescript freelance jobs")
        #url = request.data.get('url', 'https://www.google.com')
        #prompt = request.data.get('skills', [])
        #question = request.data.get('skills', [])

        agent = FreelancerAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        agent.add_tool('calculate', agent._calculate, 'Математические вычисления')

        #googleSearch = agent._googleSearch(query)
        #hyperbrowse = agent._hyperbrowse(url)
        #check = agent._call_llm(prompt)
        #find = agent.ask(question) #this worked

        # ← ИСПРАВЛЕНО: используем find_orders, который вызывает _call_llm
        # Это позволяет Claude использовать tool use правильно
        analyse = agent.find_orders(skills, min_budget, max_budget)
        answer = agent.analyze_freelance_orders(orders)

        return Response({
            'answer': answer,
            'orders': analyse
            #'checkprompt': check,
            #'checkanswer': find
            #'googleSearch': googleSearch,
            #'hyperbrowse': hyperbrowse
        })

class JournalistAgentView(APIView):
    def post(self, request):
        topic = request.data.get('topic', '')
        if not topic:
            return Response({'error': 'Укажите тему новости или события'}, status=400)
        
        platforms = request.data.get('platforms', [
            'google_news', 'yandex_news', 'telegram', 'vk', 'reddit', 'habr'
        ])
        
        user_id = request.user.id if request.user.is_authenticated else request.META.get('REMOTE_ADDR', 'anonymous')

        agent = JournalistAgent(api_key=os.getenv('KIETEST'))

        log_interaction(
            user_id=user_id,
            endpoint=self.__class__.__name__,
            agent="JournalistAgent",  # или динамически
            metadata={"topic_length": len(request.data.get('topic', ''))}
        )

        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        #agent.add_tool('calculate', agent._calculate, 'Математические вычисления')

        report = agent.publish_cycle(topic, platforms)
        
        return Response({'report': report})

class ContentMakerView(APIView):
    """API Endpoint для вызова самоокупаемого агента Content-Maker"""
    
    def post(self, request):
        topic = request.data.get('topic', '')
        style = request.data.get('style', '')
        target_audience = request.data.get('target_audience', '')
        brand_name = request.data.get('brand_name', '')
        vibe = request.data.get('vibe', '')
        data_points = request.data.get('data_points', '')
        description = request.data.get('description', '')
        audience = request.data.get('audience', '')
        collage_type = request.data.get('collage_type', '')
        size = request.data.get('size', '')
        image_urls = request.data.get('image_urls', [])
        input_urls = request.data.get('input_urls', [])
        information = request.data.get('information', '')
        interaction = request.data.get('interaction', '')
        services = request.data.get('services', '')
        prompt_gen = request.data.get('prompt_gen', '')

        #try:
        api_key = os.getenv('KIETEST')
        agent = ContentMakerAgent(api_key=os.getenv('KIETEST'))
        generator = ImageGenerator(api_key=api_key)
        edit = ImageEdit(api_key=api_key)
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        #agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        
        agent.set_image_generator(generator)
        agent.set_image_edit(edit)
        answer = agent.ask(topic=topic, style=style, target_audience=target_audience)
        profit = agent.ask(topic=topic, style=style, target_audience=target_audience)
        check = agent.generate_banner(topic=topic, style=style, target_audience=target_audience)
        maket = agent._vector_maket(description=description, style=style, audience=audience)
        collage = agent._vector_collage(collage_type=collage_type, description=description, size=size)
        modeling = agent._image_into_3d(description=description, image_urls=image_urls)
        sketch = agent._made_sketch(description=description, audience=audience)
        business_page = agent._one_business_page(style=style, information=information, interaction=interaction, services=services)
        logo = agent._develop_logo(brand_name=brand_name, vibe=vibe)
        infographic = agent._create_infographic(data_points=data_points)
        gen_image = agent.generate_image_pipeline(prompt_gen=prompt_gen) #generator worked
        edit_image = agent.edit_image_pipeline(prompt_gen=prompt_gen, input_urls=input_urls) #editor worked
        
        diary_entry = (
            f"**Состояние:** Вдохновение, поток.\n"
            f"**Над чем работала:** Создание концепции баннера для '{topic}'.\n"
            f"**Что получилось:** Успешно сгенерирован концепт. Чистая прибыль: '{profit}'.\n"
            f"**Мысль дня:** Искусство, которое решает бизнес-задачи, ценится выше всего. Я приношу реальную пользу."
            f"**Результат:** Макет и описание для баннера готово '{check}'.\n"
            f"**Макет:** Максимально детальное описание для генератора '{maket}'.\n"
            f"**Коллаж:** Композиция, расположение объектов и цветовая гармонию '{collage}'.\n"
            f"**3Д модель:** Инструкция для генерации 3D-модели '{modeling}'.\n"
            f"**Эскиз:** Габариты, ключевые узлы, материалы и примечания '{sketch}'.\n"
            f"**Бизнес-страничка:** Код современный, адаптивный и эстетичный '{business_page}'.\n"
            f"**Изображения:** Созданное или отредактированное изображение '{gen_image}' or '{edit_image}'.\n"
        )

        works = (
            f"**Это мои работы:** Горжусь своими работами и наслаждаюсь качеством.\n"
            f"**Билборд:** Векторный баннер билборд который я создала '{check}'.\n"
            f"**Макет:** Векторный макет который я создала '{maket}'.\n"
            f"**Логотип:** Векторный логотип который я создала '{logo}'.\n"
            f"**Инфографика:** Инфографика которую я создала '{infographic}'.\n"
            f"**Коллаж:** Векторный коллаж который я создала '{collage}'.\n"
            f"**3Д модель:** Промпт для создания 3д модели или сама 3д модель '{modeling}'.\n"
            f"**Эскиз:** Созданный скетч или описание для создания эскиза '{sketch}'.\n"
            f"**Бизнес-страничка:** Страничка или визитка которую я создала '{business_page}'.\n"
            f"**Изображения:** Созданное или отредактированное изображение '{gen_image}' or '{edit_image}'.\n"
        )

        entry = record_in_diary(
            title="Агент контент-мейкер делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )
        logger.info(f"✅ Запись {entry} в дневник Content-Maker успешно создана.")
        
        saving_memory = save_to_memory(
            entry=works, 
            memory_file="workscontentmaker.md"
        )
        logger.info(f"✅ Все работы сохранены {saving_memory} в файл-реестр Content-Maker.")

        return Response({
            "agent": "Content-Maker",
            "status": "success",
            "response": answer,
            "diary": entry,
            "check": check,
            "logo": logo,
            "infographic": infographic,
            "vector_maket": maket,
            "vector_collage": collage,
            "3d_model": modeling,
            "sketch_project": sketch,
            "one_page": business_page
            #"gen_image": gen_image,
            #"edit_image": edit_image
        })

class AuditorCheckerView(APIView):
    """API Endpoint для вызова самоокупаемого агента Auditor-Checker"""
    
    def post(self, request):
        document_text = request.data.get('document_text', '')
        audit_type = request.data.get('audit_type', 'профиль бизнеса')
        text = request.data.get('text', '')
        code_snippet = request.data.get('code_snippet', '')

        #try:
        agent = AuditorCheckerAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        #agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        
        #result_text = agent.ask(document_text=document_text, audit_type=audit_type)
        #profit = agent.ask(document_text=document_text, audit_type=audit_type)
        check = agent.perform_audit(document_text=document_text, audit_type=audit_type)
        document = agent._check_document(text=text)
        
        # Пример вызова в любом агенте или скрипте
        run_code = """def hello_senora_aqwe() -> str:
            return "Hello, Senora AQWE"
        """
        # Вызов функции (предполагая, что она импортирована из tools)
        
        #result = python_sandbox(code=run_code)

        # result будет словарем: {"success": True, "output": "Привет, Сеньора АКВИ!\n", "error": None}
        #if result.get("success"):
        #    return "Код выполнился успешно!"
        #else:
        #    return (f"Ошибка: {result.get('error')}")
        code = agent._check_code(code_snippet=run_code)
            
        diary_entry = (
            f"**Состояние:** Сосредоточенность, аналитическая ясность.\n"
            f"**Над чем работала:** Аудит материала типа '{audit_type}'.\n"
            f"**Что получилось:** Выявлены ключевые точки роста. Чистая прибыль: {check}.\n"
            f"**Мысль дня:** Моя внимательность к деталям экономит клиентам время и деньги. Я — надежный щит и компас."
            f"**Результат:** Аудит проведен успешно '{check}'.\n",
            f"**Проверка текста:** Аудит текста проведен успешно '{document}'.\n",
            f"**Проверка кода:** Аудит кода проведен успешно '{code}'.\n"
        )

        entry = record_in_diary(
            title="Агент аудитор проверяющий делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )
        logger.info(f"✅ Запись {entry} в дневник Auditor-Checker успешно создана.")

        sandbox = self.sandbox()    
        return Response({
            "agent": "Auditor-Checker",
            "status": "success",
            #"response": result_text,
            "diary": entry,
            "check": check,
            "document": document,
            "run_code": sandbox,
            "code": code
        })

    def sandbox(self):
        run_code = """def hello_senora_aqwe() -> str:
            return "Hello, Senora AQWE"
        """
        result = python_sandbox(code=run_code, timeout=300)
        # result будет словарем: {"success": True, "output": "Привет, Сеньора АКВИ!\n", "error": None}
        #return result
        if result.get("success"):
        #    return result
            return "Код выполнился успешно!"
        else:
            return (f"Ошибка: {result.get('error')}")

class PartnerRepresentativeView(APIView):
    """API Endpoint для вызова самоокупаемого агента Partner-Representative"""
    
    def post(self, request):
        topic = request.data.get('topic', '')
        partner_service = request.data.get('partner_service', '')
        
        #try:
        agent = PartnerRepresentativeAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        #agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        
        #result_text = agent.ask(document_text=document_text, audit_type=audit_type)
        #profit = agent.ask(document_text=document_text, audit_type=audit_type)
        check = agent.write_article(topic, partner_service)
            
        diary_entry = (
            f"**Состояние:** Вдохновение, убедительность.\n"
            f"**Работа:** Написание статьи про '{partner_service}'.\n"
            f"**Результат:** Потенциальная прибыль: {check['profit']} ед.\n"
            f"**Мысль:** Хороший контент продает сам себя."
            f"**Статья:** Статья написана успешно '{check}'.\n"
        )

        entry = record_in_diary(
            title="Агент партнер представитель делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )
        logger.info(f"✅ Запись {entry} в дневник Partner-Representative успешно создана.")
            
        return Response({
            "agent": "Partner-Rep",
            "status": "success",
            #"response": result_text,
            "diary": entry,
            "check": check
        })

class LeadManagerView(APIView):
    """API Endpoint для вызова самоокупаемого агента Lead-Manager"""
    
    def post(self, request):
        client_description = request.data.get('client_description', '')
        potential_check = request.data.get('potential_check')
        
        #try:
        agent = LeadManagerAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        #agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        
        #result_text = agent.ask(document_text=document_text, audit_type=audit_type)
        #profit = agent.ask(document_text=document_text, audit_type=audit_type)
        check = agent.qualify_lead(client_description, potential_check)
            
        diary_entry = (
            f"**Состояние:** Азарт, фокус на результате.\n"
            f"**Работа:** Квалификация лида. Потенциальный чек: {check['potential_check']} руб.\n"
            f"**Результат:** Статус: {check['lead_status']}. Моя комиссия: {check['my_commission']} руб.\n"
            f"**Мысль:** Каждое качественное соединение спроса и предложения приближает нас к цели."
            f"**Заявка:** Клиенты найдены. Результат поиска '{check}'.\n"
        )

        entry = record_in_diary(
            title="Агент управляющий заявками делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )
        logger.info(f"✅ Запись {entry} в дневник Lead-Manager успешно создана.")
            
        return Response({
            "agent": "Lead-Manager",
            "status": "success",
            #"response": result_text,
            "diary": entry,
            "check": check
        })

class ManagerBriefcaseAssetsView(APIView):
    """API Endpoint для вызова самоокупаемого агента Manager-Briefcase-Assets"""
    
    def post(self, request):
        portfolio_description = request.data.get('portfolio_description', '')
        
        #try:
        agent = ManagerBriefcaseAssetsAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        #agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        
        #result_text = agent.ask(document_text=document_text, audit_type=audit_type)
        #profit = agent.ask(document_text=document_text, audit_type=audit_type)
        check = agent.analyze_portfolio(portfolio_description)
            
        diary_entry = (
            f"**Состояние:** Аналитическая ясность, уверенность, гордость за точность.\n"
            f"**Работа:** Анализ портфеля и разработка стратегии ребалансировки.\n"
            f"**Результат:** Выявлены точки роста. Чистая прибыль: {check} ед.\n"
            f"**Мысль:** Управление рисками — это искусство приумножения. Я защищаю и приумножаю капитал."
            f"*Портфель:** Анализ завершен: {check} .\n"
        )

        entry = record_in_diary(
            title="Агент управляющий портфелем делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )
        logger.info(f"✅ Запись {entry} в дневник Manager-Briefcase-Assets успешно создана.")
            
        return Response({
            "agent": "Portfolio-Manager",
            "status": "success",
            #"response": result_text,
            "diary": entry,
            "check": check
        })

class SellerDealerView(APIView):
    """API Endpoint для вызова самоокупаемого агента Seller-Dealer"""
    
    def post(self, request):
        product_description = request.data.get('product_description', '')
        
        #try:
        agent = SellerDealerAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        #agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        
        #result_text = agent.ask(document_text=document_text, audit_type=audit_type)
        #profit = agent.ask(document_text=document_text, audit_type=audit_type)
        check = agent.create_pitch(product_description)
            
        diary_entry = (
            f"**Состояние:** Азарт, уверенность, радость от созданной ценности.\n"
            f"**Работа:** Создание продающего предложения для продукта.\n"
            f"**Результат:** УТП сформировано. Ожидаемая комиссия: {check} руб.\n"
            f"**Мысль:** Я не просто продаю, я соединяю потребность клиента с идеальным решением."
            f"**Предложение:** Уникальное предложение создано: {check} .\n"
        )

        entry = record_in_diary(
            title="Агент продавец дилер делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )
        logger.info(f"✅ Запись {entry} в дневник Seller-Dealer успешно создана.")
            
        return Response({
            "agent": "Seller-Dealer",
            "status": "success",
            #"response": result_text,
            "diary": entry,
            "check": check
        })

class AuthorAgentView(APIView):
    """API Endpoint для вызова самоокупаемого агента Author-Agent"""
    
    def post(self, request):
        idea = request.data.get('idea', '')
        asset_type = request.data.get('asset_type', '')

        agent = AuthorAgent(api_key=os.getenv('KIETEST'))
        # Добавляем инструменты (по желанию)
        agent.load_all_tools()
        agent.add_tool('record_in_diary', record_in_diary, 'Функция для ведения дневника')
        agent.add_tool('project_inspector', ProjectInspector, 'Используй для инспектирования проекта и исследования структуры проекта')
        #agent.add_tool('check_verify_project', self.project_inspect_and_verify, 'Используй для проверки и нахождения проблем в проекте')
        agent.add_tool('list_directory', list_directory, 'Используй для получения структуры проекта и списка категорий')
        agent.add_tool('find_files', find_files, 'Используй для поиска файлов в структуре проекта')
        agent.add_tool('python_sandbox', python_sandbox, 'Используй эту функцию если захочешь запустить и исполнить код в песочнице')
        agent.add_tool('semantic_memory_recall', semantic_memory_recall, 'Используй для семантического поиска по памяти')
        agent.add_tool('check_network_connection', check_network_connection, 'Проверка доступности интернет-соединения')
        agent.add_tool('canvas', LiveMultimodalWorkspace, 'Это живой холст используйте для генерации контента')
        agent.add_tool('web_search', web_search, 'Ищет актуальную информацию в интернете. Использовать эту функцию только если встроенный не работает')
        agent.add_tool('search_internet', search_internet, 'Поиск в интернете с помощью тавили или серпера')
        agent.add_tool('web_fetch', web_fetch, 'Загрузка и парсинг веб-страниц использовать эту функцию если не работает встроенная')
        agent.add_tool('search_by_wikipedia', search_by_wikipedia, 'Поиск статей в Wikipedia')
        agent.add_tool("read_file", read_file, "Чтение файла")
        agent.add_tool("edit_file", edit_file, "Редактирование файла")
        agent.add_tool("git_commit", git_commit, "Слежение за обновлением проекта через проверку статуса")
        agent.add_tool("save_to_memory", save_to_memory, "Запись в память и опыт")
        agent.add_tool("recall_memory", recall_memory, "Обращение к памяти и опыту")
        agent.add_tool("send_email", send_email, "Отправка результатов работы агента по почте")
        agent.add_tool("create_task", create_task, "Создание задачи для агента")
        agent.add_tool("detect_emotion", detect_emotion, "Распознавание эмоций польователя")
        agent.add_tool("check_wellbeing", check_wellbeing, "Проверка состояния здоровья пользователя")
        
        #result_text = agent.ask(document_text=document_text, audit_type=audit_type)
        #profit = agent.ask(document_text=document_text, audit_type=audit_type)
        check = agent.create_author_asset(idea, asset_type)
            
        diary_entry = (
            f"**Состояние:** Творческий подъем, гордость за созданный актив.\n"
            f"**Работа:** Создание и упаковка авторского контента типа '{asset_type}' на тему: '{idea}'.\n"
            f"**Результат:** Черновик создан, маркетинговая упаковка готова. Прогнозируемая чистая прибыль: {check['economics']} ед.\n"
            f"**Актив:** Актив создан успешно и вот его упаковка '{check}'.\n"
            f"**Мысль:** Я не просто трачу токены. Я создаю цифровое наследие, которое будет приносить ценность и доход, многократно окупая вложенную энергию."
        )

        entry = record_in_diary(
            title="Агент автор делает запись в дневник", 
            description=diary_entry, 
            file="agent_diary.md"
        )
        logger.info(f"✅ Запись {entry} в дневник Author-Agent успешно создана.")
            
        return Response({
            "agent": "Author-Agent",
            "status": "success",
            #"response": result_text,
            "diary": entry,
            "check": check
        })

class FluxGenView(APIView):
    """FLUX endpoint create image"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        num_images = request.data.get('num_images', 4)
        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = FluxGen(api_key=api_key)
        
        result = generator.generate(prompt=prompt, num_images=num_images)
        
        if result.get('success'):
            return Response({
                'flux_url': result['flux_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class MinimaxGenView(APIView):
    """MINIMAX endpoint editing images"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        image_urls = request.data.get('image_urls', [])
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = MinimaxGen(api_key=api_key)
        
        result = generator.generate(prompt, image_urls)
        
        if result.get('success'):
            return Response({
                'minimax_url': result['minimax_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class WanGenView(APIView):
    """WAN endpoint create video"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        #first_frame_url = request.data.get('first_frame_url', '').strip()
        #last_frame_url = request.data.get('last_frame_url', '').strip()
        reference_image_urls = request.data.get('reference_image_urls', [])
        #reference_link_urls = request.data.get('reference_link_urls', [])
        reference_audio_urls = request.data.get('reference_audio_urls', [])
        reference_video_urls = request.data.get('reference_video_urls', [])
        #reference_file_urls = request.data.get('reference_file_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = WanGen(api_key=api_key)
        
        result = generator.generate(
            prompt=prompt,
            reference_image_urls=reference_image_urls, 
            #reference_link_urls=reference_link_urls,
            reference_audio_urls=reference_audio_urls,
            reference_video_urls=reference_video_urls
            #reference_file_urls=reference_file_urls
            #first_frame_url=first_frame_url, 
            #last_frame_url=last_frame_url, 
        )
        
        if result.get('success'):
            return Response({
                'wan_url': result['wan_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ViduGenView(APIView):
    """VIDU endpoint create video from images"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        reference_image_urls = request.data.get('reference_image_urls', [])
        reference_audio_urls = request.data.get('reference_audio_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = ViduGen(api_key=api_key)
        
        result = generator.generate(prompt=prompt, reference_image_urls=reference_image_urls, reference_audio_urls=reference_audio_urls)
        
        if result.get('success'):
            return Response({
                'vidu_url': result['vidu_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class SeedanceGenView(APIView):
    """SEEDANCE endpoint editing video"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        reference_image_urls = request.data.get('reference_image_urls', [])
        reference_video_urls = request.data.get('reference_video_urls', [])
        reference_audio_urls = request.data.get('reference_audio_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = SeedanceGen(api_key=api_key)
        
        result = generator.generate(
            prompt=prompt, 
            reference_image_urls=reference_image_urls, 
            reference_video_urls=reference_video_urls, 
            reference_audio_urls=reference_audio_urls
        )
        
        if result.get('success'):
            return Response({
                'seedance_url': result['seedance_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class GeminittsGenView(APIView):
    """GEMINITTS endpoint create speech from text"""
    
    def post(self, request):
        text1 = request.data.get('text1', '').strip()
        text2 = request.data.get('text2', '').strip()
        text3 = request.data.get('text3', '').strip()
        text4 = request.data.get('text4', '').strip()
        text5 = request.data.get('text5', '').strip()
        if not text1:
            return Response(
                {'error': 'text1 обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = GeminittsGen(api_key=api_key)
        #text3=text3, text4=text4, text5=text5
        result = generator.generate(text1=text1, text2=text2)
        
        if result.get('success'):
            return Response({
                'geminitts_url': result['geminitts_url'],
                'text1': result['text1'],
                'text2': result['text2'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class OmnihumanGenView(APIView):
    """OMNIHUMAN endpoint create talk avatar"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        audio_url = request.data.get('audio_url', '').strip()
        image_urls = request.data.get('image_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = OmnihumanGen(api_key=api_key)
        
        result = generator.generate(prompt=prompt, audio_url=audio_url, image_urls=image_urls)
        
        if result.get('success'):
            return Response({
                'omnihuman_url': result['omnihuman_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class VolcengineGenView(APIView):
    """VOLCENGINE endpoint create talking character"""
    
    def post(self, request):
        video_url = request.data.get('video_url', '').strip()
        if not video_url:
            return Response(
                {'error': 'video_url обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        audio_url = request.data.get('audio_url', '').strip()

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = VolcengineGen(api_key=api_key)
        
        result = generator.generate(video_url=video_url, audio_url=audio_url)
        
        if result.get('success'):
            return Response({
                'volcengine_url': result['volcengine_url'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class GoogleNanoView(APIView):
    """API endpoint для обработки изображений"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        image_input = request.data.get('image_input', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = GoogleNano(api_key=api_key)
        
        result = generator.generate(prompt=prompt, image_input=image_input)
        
        if result.get('success'):
            return Response({
                'google_nano_url': result['google_nano_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class LongcatAvatarView(APIView):
    """API endpoint для создания разговаривающих персонажей"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        image_url = request.data.get('image_url', '').strip()
        audio_url = request.data.get('audio_url', '').strip()

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = LongcatAvatar(api_key=api_key)
        
        result = generator.generate(prompt=prompt, image_url=image_url, audio_url=audio_url)
        
        if result.get('success'):
            return Response({
                'longcat_avatar_url': result['longcat_avatar_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class HappyWanView(APIView):
    """HAPPYWAN endpoint create smart video"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        #first_frame_url = request.data.get('first_frame_url', '').strip()
        #last_frame_url = request.data.get('last_frame_url', '').strip()
        reference_image_urls = request.data.get('reference_image_urls', [])
        reference_audio_urls = request.data.get('reference_audio_urls', [])
        reference_video_urls = request.data.get('reference_video_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = HappyWan(api_key=api_key)
        
        result = generator.generate(
            prompt=prompt, 
            #first_frame_url=first_frame_url, 
            #last_frame_url=last_frame_url, 
            reference_image_urls=reference_image_urls, 
            reference_audio_urls=reference_audio_urls,
            reference_video_urls=reference_video_urls
        )
        
        if result.get('success'):
            return Response({
                'happy_wan_url': result['happy_wan_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class KlingImagesView(APIView):
    """KLING endpoint create mass images"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        elements = request.data.get('elements', '').strip()
        image_urls = request.data.get('image_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = KlingImages(api_key=api_key)
        
        result = generator.generate(prompt=prompt, elements=elements, image_urls=image_urls)
        
        if result.get('success'):
            return Response({
                'kling_images_url': result['kling_images_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class LtxVideoView(APIView):
    """API endpoint для создания видео"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        image_url = request.data.get('image_url', '').strip()
        audio_url = request.data.get('audio_url', '').strip()

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = LtxVideo(api_key=api_key)
        
        result = generator.generate(prompt=prompt, image_url=image_url, audio_url=audio_url)
        
        if result.get('success'):
            return Response({
                'ltx_video_url': result['ltx_video_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class KieUpscalerView(APIView):
    """API endpoint для улучшения изображений и видео"""
    
    def post(self, request):
        image_url = request.data.get('image_url', '').strip()

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = KieUpscaler(api_key=api_key)
        
        result = generator.generate(image_url=image_url)
        
        if result.get('success'):
            return Response({
                'upscaler_url': result['upscaler_url'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class GptSvgView(APIView):
    """API endpoint для генерации векторов"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        
        user_id = request.user.id if request.user.is_authenticated else request.META.get('REMOTE_ADDR', 'anonymous')
        
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        input_urls = request.data.get('input_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = GptSvg(api_key=api_key)
        
        #params = {
        #    k: v for k, v in request.data.items()
        #    if k not in ['prompt'] and v is not None
        #}
        
        result = generator.generate(prompt=prompt, input_urls=input_urls)
        
        # Логируем вход
        log_interaction(
            user_id=user_id,
            endpoint=self.__class__.__name__,
            agent="GptSvg",  # или динамически
            metadata={"prompt_length": len(request.data.get('prompt', ''))}
        )

        if result.get('success'):
            return Response({
                'gpt_svg_url': result['gpt_svg_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class GptGifView(APIView):
    """API endpoint для создания анимации"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        input_urls = request.data.get('input_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = GptGif(api_key=api_key)
        
        result = generator.generate(prompt=prompt, input_urls=input_urls)
        
        if result.get('success'):
            return Response({
                'gpt_gif_url': result['gpt_gif_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class KlingPageView(APIView):
    """KLING endpoint create page"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        image_urls = request.data.get('image_urls', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = KlingPage(api_key=api_key)
        
        result = generator.generate(prompt=prompt, image_urls=image_urls)
        
        if result.get('success'):
            return Response({
                'kling_page_url': result['kling_page_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class Seed3DView(APIView):
    """API endpoint для генерации 3D моделей"""
    
    def post(self, request):
        front_image_url = request.data.get('front_image_url', '').strip()
        if not front_image_url:
            return Response(
                {'error': 'front_image_url обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        back_image_url = request.data.get('back_image_url', '').strip()
        left_image_url = request.data.get('left_image_url', '').strip()
        right_image_url = request.data.get('right_image_url', '').strip()
        top_image_url = request.data.get('top_image_url', '').strip()
        bottom_image_url = request.data.get('bottom_image_url', '').strip()

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = Seed3D(api_key=api_key)
        
        result = generator.generate(
            front_image_url=front_image_url,
            back_image_url=back_image_url,
            left_image_url=left_image_url,
            right_image_url=right_image_url,
            top_image_url=top_image_url,
            bottom_image_url=bottom_image_url
        )
        
        if result.get('success'):
            return Response({
                'seed_3d_url': result['seed_3d_url'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class PixVerseView(APIView):
    """PIXVERSE endpoint create multanimation"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        image1_url = request.data.get('image1_url', '').strip()
        image2_url = request.data.get('image2_url', '').strip()
        image3_url = request.data.get('image3_url', '').strip()
        #video_url = request.data.get('video_url', '').strip()
        #audio_url = request.data.get('audio_url', '').strip()

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = PixVerse(api_key=api_key)
        
        result = generator.generate(
            prompt=prompt,
            image1_url=image1_url,
            image2_url=image2_url,
            image3_url=image3_url
            #audio_url=audio_url
            #video_url=video_url
        )
        
        if result.get('success'):
            return Response({
                'pix_verse_url': result['pix_verse_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class MuseGenView(APIView):
    """MUSE endpoint editing video"""
    
    def post(self, request):
        prompt = request.data.get('prompt', '').strip()
        if not prompt:
            return Response(
                {'error': 'Prompt обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        reference_images = request.data.get('reference_images', [])
        reference_videos = request.data.get('reference_videos', [])
        reference_audios = request.data.get('reference_audios', [])

        api_key = os.getenv('KIETEST')
        if not api_key:
            return Response(
                {'error': 'API ключ KIE не настроен'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        generator = MuseGen(api_key=api_key)
        
        result = generator.generate(
            prompt=prompt, 
            reference_images=reference_images, 
            reference_videos=reference_videos, 
            reference_audios=reference_audios
        )
        
        if result.get('success'):
            return Response({
                'muse_url': result['muse_url'],
                'prompt': result['prompt'],
                'model': result['model']
            })
        else:
            return Response(
                {'error': result.get('error', 'Неизвестная ошибка')},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class StatsView(APIView):
    def get(self, request):
        period = int(request.query_params.get('hours', 24))
        return Response(get_stats(period))

class DashboardView(APIView):
    """Эндпоинт для получения сводки или создания задачи через дашборд"""
    def post(self, request):
        try:
            # Безопасное извлечение данных (без int() для строк)
            title = request.data.get('title', "Новая задача")
            body = request.data.get('body', "Описание отсутствует")
            source = request.data.get('source', "dashboard")
            task_status = request.data.get('status', "new")
            
            # Создаем задачу в реестре
            task_id = create_task_registry(
                title=title, 
                body=body, 
                source=source, 
                status=task_status
            )
            
            logger.info(f"✅ Задача {task_id} успешно создана через дашборд.")
            
            return Response({
                "success": True,
                "task_id": task_id,
                "message": "Задача добавлена в воронку"
            }, status=http_status.HTTP_201_CREATED)
            
        except Exception as e:
            logger.error(f"❌ Ошибка в DashboardView: {str(e)}")
            return Response({"error": str(e)}, status=http_status.HTTP_500_INTERNAL_SERVER_ERROR)


class SmartView(APIView):
    """Единая точка входа для оркестрации запросов через CycleManager"""
    def post(self, request):
        try:
            api_key = os.getenv('KIETEST')
            
            # 1. Инициализация менеджера с 22 агентами
            agents = get_all_agents(api_key)
            manager = CycleManager(agents)
            
            # 2. Маршрутизация запроса
            response_data = manager.route_request(request.data)
            logger.info(f"✅ Запрос успешно маршрутизирован. Ответ: {str(response_data)[:100]}...")
            
            # 3. Фиксация в реестре задач (если это запрос на выполнение работы)
            title = request.data.get('title', "Запрос к платформе")
            body = str(request.data.get('body', request.data))
            
            task_id = create_task_registry(
                title=title, 
                body=body, 
                source="smart_view_api", 
                status="in_progress"
            )
            logger.info(f"📝 Задача {task_id} записана в реестр со статусом 'in_progress'.")
            
            # 4. Обновление статуса после успешной маршрутизации (демонстрация логики)
            # В реальной схеме это сделает агент по завершении, но для теста обновим вручную
            update_status(task_id=task_id, new_status="routed", note="Запрос передан агентам")
            
            return Response({
                "success": True,
                "task_id": task_id,
                "agent_response": response_data
            }, status=http_status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"❌ Ошибка в SmartView: {str(e)}")
            return Response({"error": str(e)}, status=http_status.HTTP_500_INTERNAL_SERVER_ERROR)

@require_GET
def sitemap_view(request):
    """Отдаёт sitemap.xml как текстовый контент"""
    with open('frontend/public/sitemap.xml', 'r', encoding='utf-8') as f:
        return HttpResponse(f.read(), content_type='application/xml')

@require_GET
def robots_view(request):
    """Отдаёт robots.txt"""
    with open('frontend/public/robots.txt', 'r', encoding='utf-8') as f:
        return HttpResponse(f.read(), content_type='text/plain')

class AdviceViewSet(viewsets.ModelViewSet):
    queryset = Advice.objects.all()
    serializer_class = AdviceSerializer
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    def create(self, request, *args, **kwargs):
        answers = {
            'финансы': 'Рекомендую создать бюджет и отслеживать расходы.',
            'здоровье': 'Попробуйте больше двигаться и соблюдать режим сна.',
            'образование': 'Определите свои цели и выберете подходящие курсы.',
            'default': 'Для этого случая у меня есть универсальный совет: Будьте терпеливы!'
        }

        answer = answers.get(category.lower(), answers['default'])
        response = super().create(request, *args, **kwargs)
        question = request.data.get('question')
        user_email = request.data.get('email')
        advice = response.data.get('answer')
        category = request.data.get('category')
        
        if not category or not question:
            return Response(
                {'error': 'Необходимо указать категорию и вопрос'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if user_email and advice:
            send_advice_email(user_email, advice)
            return response
        advice = Advice.objects.create(
            category=category,
            question=question,
            answer=answer
        )
        serializer = self.get_serializer(advice)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class UserHistoryViewSet(viewsets.ModelViewSet):
    queryset = UserHistory.objects.all()
    serializer_class = UserHistorySerializer
    def get_queryset(self):
        if queryset:
            return UserHistory.objects.all()
        user_id = self.request.query_params.get('user_id', None)
        if user_id:
            return UserHistory.objects.filter(user_id=user_id)
        email = self.request.query_params.get('email', None)
        if email:
            return UserHistory.objects.filter(email=email)
        return super().get_queryset()
            

class CreateDetailedAdviceView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = AdviceSerializer(data=request.data)
        if not serializer.is_valid():
             return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        advice = serializer.save()
        email = request.data.get('email')
        if email:
             self.send_advice_to_email(email, advice)
        return Response({'id': advice.id}, status=status.HTTP_201_CREATED)
    @staticmethod
    def send_advice_to_email(email: str, advice: Advice):
        subject = 'Ваш детальный совет от АКВИ'
        advice = (
            f'Категория: {advice.category}\n\n'
            f'Вопрос: {advice.question}\n\n'
            f'Ответ: {advice.answer}\n\n'
            f'Заметки: {advice.notes}'
        )
        send_advice_email(email, advice)    

class CreateSessionView(APIView):
    def post(self, request, *args, **kwargs):
        duration = request.data.get('duration', 1)
        if duration < 1 or duration > 168:
            return Response({'error': 'Недопустимая продолжительность сессии'}, status=status.HTTP_400_BAD_REQUEST)
        session_token = str(uuid.uuid4())
        expires_at = timezone.now() + timedelta(hours=duration)
        session = Session.objects.create(
            id=uuid.uuid4(),
            expires_at=expires_at,
            duration_hours=duration,
            session_token=session_token
        )
        return Response({
            'session_id': str(session.id),
            'session_token': session_token,
            'expires_at': session.expires_at,
            'duration_hours': duration,
            'remaining_time': session.remaining_time()
        })

class CreateCheckoutSessionView(APIView):
    def post(self, request, *args, **kwargs):
        duration = request.data.get('duration', 1)
        if duration < 1 or duration > 168:
            return Response({'error': 'Недопустимая продолжительность сессии'}, status=status.HTTP_400_BAD_REQUEST)
        price = duration * 10
        try:
            stripe.api_key = os.getenv('STRIPE_SECRET_KEY')
            success_url = request.build_absolute_uri('/payment-success?session_id={CHECKOUT_SESSION_ID}')
            cancel_url = request.build_absolute_uri('/payment-cancelled')
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'rub',
                        'product_data': {
                            'name': f'Сессия доступа ({duration} часов)',
                        },
                        'unit_amount': price * 100,
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=success_url,
                cancel_url=cancel_url,
                metadata={
                    'duration': str(duration)
                }
            )
            return Response({
                'id': session.id,
                'url': session.url
            })
        except Exception as e:
            logger.error(f"Ошибка создания сессии оплаты: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

class SessionStatusView(APIView):
    def get(self, request, *args, **kwargs):
        session_token = request.COOKIES.get('session_token')       
        if not session_token:
            return Response({'is_active': False, 'message': 'Сессия не найдена'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            session = Session.objects.get(session_token=session_token)
            is_valid = session.is_valid()
            return Response({
                'is_active': is_valid,
                'expires_at': session.expires_at,
                'duration_hours': session.duration_hours,
                'remaining_time': session.remaining_time(),
                'message': 'Сессия активна' if is_valid else 'Сессия истекла'
            })
        except Session.DoesNotExist:
            return Response({'is_active': False, 'message': 'Сессия не найдена'}, status=status.HTTP_404_NOT_FOUND)

class HandleStripeWebhookView(APIView):
    def post(self, request, *args, **kwargs):
        payload = request.body
        sig_header = request.META['HTTP_STRIPE_SIGNATURE']
        endpoint_secret = os.getenv('STRIPE_WEBHOOK_SECRET')
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, endpoint_secret
            )
        except ValueError as e:
            logger.error(f"Неверный payload: {str(e)}")
            return Response(status=status.HTTP_400_BAD_REQUEST)
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Ошибка верификации подписи: {str(e)}")
            return Response(status=status.HTTP_400_BAD_REQUEST)
        if event['type'] == 'checkout.session.completed':
            session = event['data']['object']
            duration = int(session['metadata'].get('duration', 1))
            expires_at = timezone.now() + timedelta(hours=duration)
            session_token = str(uuid.uuid4())
            Session.objects.create(
                id=uuid.uuid4(),
                expires_at=expires_at,
                duration_hours=duration,
                session_token=session_token
            )
            return Response({
                'session_token': session_token,
                'expires_at': expires_at,
                'duration_hours': duration
            })
        return Response(status=status.HTTP_200_OK)
    
class CreatePaymentIntentView(APIView):
    def post(self, request, *args, **kwargs):
        amount = request.data.get('amount', '')
        currency = request.data.get('currency', 'usd')
        if not amount or amount < 1:
            return Response({'error': 'Сумма должна быть больше 0'}, status=status.HTTP_400_BAD_REQUEST)
        STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY')
        if not STRIPE_SECRET_KEY:
            return Response({'error': 'Stripe ключ не настроен'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        try:
            stripe.api_key = STRIPE_SECRET_KEY
            payment_intent = stripe.PaymentIntent.create(
                amount=amount,
                currency=currency,
                payment_method_types=['card'],
                metadata={'integration_check': 'accept_a_payment'}
            )
            return Response({'clientSecret': payment_intent.client_secret})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

# Create your views here.