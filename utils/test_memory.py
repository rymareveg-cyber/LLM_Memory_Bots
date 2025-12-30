"""
Утилиты для тестирования памяти
"""
from typing import List, Dict, Any
from memory.base import BaseMemory


async def run_memory_test(memory: BaseMemory, test_questions: List[str]) -> Dict[str, Any]:
    """Запустить автотест памяти"""
    results = {
        "total_questions": len(test_questions),
        "correct_answers": 0,
        "memory_hits": 0,
        "memory_misses": 0,
        "details": [],
    }

    for i, question in enumerate(test_questions):
        # Получаем контекст
        import inspect
        if hasattr(memory, 'get_context') and callable(memory.get_context):
            sig = inspect.signature(memory.get_context)
            params = list(sig.parameters.keys())
            # Если есть параметр query (для vector/hybrid режимов)
            if 'query' in params:
                context = await memory.get_context(query=question)
            else:
                context = await memory.get_context()
        else:
            context = []

        # Проверяем наличие контекста
        has_context = len(context) > 0
        if has_context:
            results["memory_hits"] += 1
        else:
            results["memory_misses"] += 1

        results["details"].append({
            "question": question,
            "context_found": has_context,
            "context_size": len(context),
        })

    # Подсчитываем точность (упрощенная метрика)
    if results["total_questions"] > 0:
        results["accuracy"] = results["memory_hits"] / results["total_questions"]
    else:
        results["accuracy"] = 0.0

    return results


def get_test_questions() -> List[str]:
    """Получить список тестовых вопросов"""
    return [
        "Какой мой любимый цвет?",
        "Сколько мне лет?",
        "Где я живу?",
        "Какая моя профессия?",
        "Что я люблю делать в свободное время?",
    ]

