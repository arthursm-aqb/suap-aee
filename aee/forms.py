import re

from django import forms
from django.contrib.auth.models import User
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
                    'autocomplete': 'off',
                }
            ),
            'nome': forms.TextInput(attrs={'autocomplete': 'name'}),
            'curso': forms.TextInput(attrs={'placeholder': 'Ex.: Técnico em Informática'}),
            'docentes': forms.CheckboxSelectMultiple(),
        }
        help_texts = {
            'matricula': 'Informe exatamente 14 dígitos numéricos.',
            'docentes': 'Selecione os docentes vinculados ao estudante.',
        }
        error_messages = {
            'matricula': {
                'unique': 'Já existe um estudante cadastrado com esta matrícula.',
                'max_length': 'A matrícula deve conter exatamente 14 dígitos numéricos.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['docentes'].queryset = User.objects.filter(
            groups__name='docente'
        ).order_by('first_name', 'username')
        self.fields['data_nascimento'].widget.attrs['max'] = (
            timezone.localdate().isoformat()
        )
        for name, field in self.fields.items():
            described_by = []
            if field.help_text:
                described_by.append(f'id_{name}_help')
            if self.is_bound and name in self.errors:
                field.widget.attrs['aria-invalid'] = 'true'
                described_by.append(f'id_{name}_error')
            if described_by:
                field.widget.attrs['aria-describedby'] = ' '.join(described_by)

    def full_clean(self):
        super().full_clean()
        for name, field in self.fields.items():
            if name in self.errors:
                field.widget.attrs['aria-invalid'] = 'true'
                existing = field.widget.attrs.get('aria-describedby', '').split()
                err_id = f'id_{name}_error'
                if err_id not in existing:
                    existing.append(err_id)
                field.widget.attrs['aria-describedby'] = ' '.join(existing)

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
