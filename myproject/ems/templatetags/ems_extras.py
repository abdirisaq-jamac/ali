from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get item from dictionary or form by key"""
    try:
        if hasattr(dictionary, '__getitem__'):
            return dictionary[key]
        return getattr(dictionary, key, None)
    except (KeyError, AttributeError, TypeError):
        return None

@register.filter
def split(value, arg):
    """Split string by delimiter"""
    return value.split(arg)

@register.filter
def replace(value, arg):
    """Replace string segment"""
    old, new = arg.split(',')
    return value.replace(old, new)

@register.filter
def hours_to_minutes(value):
    """Convert decimal hours to minutes"""
    try:
        if value:
            return int(float(value) * 60)
        return 0
    except (ValueError, TypeError):
        return 0
