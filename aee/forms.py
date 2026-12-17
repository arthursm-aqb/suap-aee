import re

from django import forms
from django.utils import timezone

from .models import Estudante


class EstudanteForm(forms.ModelForm):
    class Meta:
        model = Estudante
        fields = [
            'matricula',
            'nome',
            'data_nascimento',
            'curso',
            'necessidade',
            'ativo',
            'docentes',
        ]
        widgets = {
            'data_nascimento': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d',
            ),
            'matricula': forms.TextInput(
                attrs={
                    'maxlength': '14',
                    'inputmode': 'numeric',
                    'pattern': '[0-9]{14}',
                    'placeholder': 'Somente 14 dígitos',
                }
            ),
        }

    def clean_matricula(self):
        matricula = self.cleaned_data.get('matricula', '')
        if not re.fullmatch(r'[0-9]{14}', matricula):
            raise forms.ValidationError(
                'A matrícula deve conter exatamente 14 dígitos numéricos.'
            )
        return matricula

    def clean_data_nascimento(self):
        data_nascimento = self.cleaned_data.get('data_nascimento')
        if data_nascimento and data_nascimento > timezone.localdate():
            raise forms.ValidationError(
                'A data de nascimento não pode ser uma data futura.'
            )
        return data_nascimento
