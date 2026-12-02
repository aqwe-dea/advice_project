import os
from datetime import datetime
from pathlib import Path

TASKS_FILE = Path("docs") / "tasksandrulesandgoals.md"

STATUS_MAP = {
    "new": "🆕", "qualified": "✅", "task_created": "📝", "routed": "🔀",
    "in_progress": "⚙️", "done": "🎉", "await_payment": "💰",
    "completed": "🏁", "on_hold": "⏸️", "rejected": "❌",
}

# Словарь стоимости инструментов в кредитах (примерные значения)
TOOLS_CREDIT_COST = {
    "web_search": 5,
    "read_file": 2,
    "canvas": 15,          # Дешево, так как это наш локальный генератор
    "generate_image_flux": 50,
    "generate_video_wan": 150,
    "talk_avatar_pro": 20, # Тот самый урок с 46 секундами!
    "talk_avatar_std": 10,
    "self_improve_loop": 30
}

def estimate_task_cost(agent_name: str, tools_used: list) -> int:
    """Пример функции оценки стоимости задачи до её запуска"""
    total = 10 # Базовая стоимость вызова LLM
    for tool in tools_used:
        total += TOOLS_CREDIT_COST.get(tool, 5) # Если инструмента нет в списке, берем 5
    return total

def create_task_registry(title: str, body: str, source: str = "business_card", status: str = "new") -> str:
    """Создаёт запись-задачу в MD-реестре (файл НЕ для агентов, а для НАС)."""
    tid = datetime.now().strftime("T%Y%m%d%H%M%S")
    header = os.path.exists(TASKS_FILE)
    with open(TASKS_FILE, "a", encoding="utf-8") as f:
        if not header:
            f.write("# 🗂️ Реестр задач воронки\n\n")
        f.write(
            f"\n## [{tid}] {title}\n"
            f"- **Источник:** {source}\n"
            f"- **Статус:** {STATUS_MAP.get(status, status)} {status}\n"
            f"- **Создано:** {datetime.now().isoformat(timespec='minutes')}\n\n"
            f"{body}\n\n---\n"
        )
    return tid

def update_status(task_id: str, new_status: str, note: str = "") -> bool:
    """Меняет статус задачи в реестре. Возвращает True, если задача найдена."""
    if not os.path.exists(TASKS_FILE):
        return False
    text = TASKS_FILE.read_text(encoding="utf-8")
    anchor = f"## [{task_id}]"
    if anchor not in text:
        return False
    start = text.index(anchor)
    end = text.index("---", start) if "---" in text[start:] else len(text)
    block = text[start:end]
    replaced = block.replace(
        "Статус:**", "Статус:** [AUTO]\u200b"  # маркер: ниже перезапись строки
    )
    new_block = _rewrite_status_line(replaced, new_status, note)
    text = text[:start] + new_block + text[end:]
    TASKS_FILE.write_text(text, encoding="utf-8")
    return True

def _rewrite_status_line(block: str, status: str, note: str) -> str:
    lines = block.split("\n")
    for i, ln in enumerate(lines):
        if "Статус:**" in ln:
            lines[i] = (
                f"- **Статус:** {STATUS_MAP.get(status, status)} {status}"
                + (f" — {note}" if note else "")
            )
    return "\n".join(lines)