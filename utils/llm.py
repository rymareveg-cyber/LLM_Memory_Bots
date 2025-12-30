"""
Утилиты для работы с OpenAI LLM
"""
from typing import List, Dict, Optional
from openai import AsyncOpenAI
import config


class LLMClient:
    """Клиент для работы с OpenAI API"""

    def __init__(self):
        # Создаем клиент OpenAI с правильными версиями httpx и openai
        # Используем минимальные параметры для избежания конфликтов
        if config.OPENAI_BASE_URL and config.OPENAI_BASE_URL.strip():
            # Если указан base_url, используем его (для прокси или альтернативных API)
            self.client = AsyncOpenAI(
                api_key=config.OPENAI_API_KEY,
                base_url=config.OPENAI_BASE_URL.strip()
            )
        else:
            # Стандартный OpenAI API - только api_key
            self.client = AsyncOpenAI(api_key=config.OPENAI_API_KEY)
        self.model = config.OPENAI_MODEL

    async def generate_response(
        self,
        user_message: str,
        context: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> tuple[str, int]:
        """Сгенерировать ответ с использованием контекста"""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # Добавляем контекст
        messages.extend(context)

        # Добавляем текущее сообщение пользователя
        messages.append({"role": "user", "content": user_message})

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
            )

            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else 0

            return content, tokens_used
        except Exception as e:
            error_msg = str(e)
            
            # Обработка специфичных ошибок OpenAI
            if "401" in error_msg or "invalid_api_key" in error_msg.lower() or "Incorrect API key" in error_msg:
                return (
                    "❌ **Ошибка: Неверный API ключ OpenAI**\n\n"
                    "Проверьте файл `.env` и убедитесь, что:\n"
                    "1. `OPENAI_API_KEY` установлен правильно\n"
                    "2. Ключ начинается с `sk-`\n"
                    "3. Ключ не истек и имеет доступ к API\n\n"
                    "Получить новый ключ: https://platform.openai.com/account/api-keys",
                    0
                )
            elif "429" in error_msg or "rate limit" in error_msg.lower():
                return (
                    "⚠️ **Превышен лимит запросов**\n\n"
                    "Подождите немного и попробуйте снова.",
                    0
                )
            elif "insufficient_quota" in error_msg.lower():
                return (
                    "❌ **Недостаточно средств на счету OpenAI**\n\n"
                    "Пополните баланс на https://platform.openai.com/account/billing",
                    0
                )
            else:
                # Общая ошибка
                return (
                    f"❌ **Ошибка при генерации ответа**\n\n"
                    f"Детали: {error_msg}\n\n"
                    f"Проверьте настройки в файле `.env`",
                    0
                )

