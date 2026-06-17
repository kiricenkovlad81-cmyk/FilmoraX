from django import template
register = template.Library()

@register.filter
def poster_color(value):
    """Возвращает класс цвета постера на основе id фильма (1-8)"""
    try:
        return f"gp-c{(int(value) % 8) + 1}"
    except (ValueError, TypeError):
        return "gp-c1"

@register.filter
def mod(value, arg):
    """Остаток от деления — лесенка задержек для анимации появления"""
    try:
        return int(value) % int(arg)
    except (ValueError, TypeError, ZeroDivisionError):
        return 0
