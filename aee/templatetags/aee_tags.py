from django import template

register = template.Library()


@register.filter
def em_grupo(user, nome_grupo):
    if not user or not user.is_authenticated:
        return False
    return user.groups.filter(name=nome_grupo).exists()
