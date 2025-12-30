"""
Утилиты для статистики
"""
from typing import Dict, Any
from datetime import datetime
import csv
import os
import config


async def export_stats_to_csv(user_id: int, stats: Dict[str, Any], mode: str) -> str:
    """Экспорт статистики в CSV"""
    os.makedirs(config.STATS_DIR, exist_ok=True)
    
    filename = f"{config.STATS_DIR}/stats_{user_id}_{mode}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Metric', 'Value'])
        
        for key, value in stats.items():
            if isinstance(value, dict):
                for sub_key, sub_value in value.items():
                    writer.writerow([f"{key}.{sub_key}", sub_value])
            else:
                writer.writerow([key, value])
    
    return filename


def format_stats(stats: Dict[str, Any]) -> str:
    """Форматирование статистики для вывода"""
    lines = []
    
    # Специальное форматирование для основных метрик
    main_metrics = {
        "messages_count": "📨 Сообщений",
        "tokens_used": "🔤 Токенов использовано",
        "memory_hits": "✅ Попаданий в память",
        "memory_misses": "❌ Промахов памяти",
    }
    
    for key, value in stats.items():
        if isinstance(value, dict):
            lines.append(f"📊 **{key.upper()}:**")
            for sub_key, sub_value in value.items():
                label = main_metrics.get(sub_key, sub_key)
                lines.append(f"  • {label}: {sub_value}")
        else:
            label = main_metrics.get(key, key)
            # Форматируем ключи с подчеркиванием
            formatted_key = label.replace("_", " ").title()
            lines.append(f"📊 {formatted_key}: {value}")
    
    return "\n".join(lines)

