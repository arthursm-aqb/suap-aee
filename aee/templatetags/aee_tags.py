from django import template

from aee.models import PEI

register = template.Library()

_SITUACAO_PEI_LABELS = dict(PEI.Situacao.choices)


@register.filter
def em_grupo(user, nome_grupo):
    if not user or not user.is_authenticated:
        return False
    if not hasattr(user, '_grupos_cache'):
        user._grupos_cache = set(user.groups.values_list('name', flat=True))
    return nome_grupo in user._grupos_cache


@register.filter
def rotulo_situacao_pei(valor):
    return _SITUACAO_PEI_LABELS.get(valor, 'Sem PEI')
