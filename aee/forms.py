import re

from django import forms
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone

from .models import Acompanhamento, Estudante, PEI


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


class PEIForm(forms.ModelForm):
    class Meta:
        model = PEI
        fields = [
            'estudante',
            'periodo',
            'objetivos',
            'adaptacoes',
        ]
        widgets = {
            'periodo': forms.TextInput(
                attrs={
                    'maxlength': '6',
                    'pattern': '[0-9]{4}\\.[12]',
                    'placeholder': 'Ex.: 2026.2',
                    'autocomplete': 'off',
                }
            ),
            'objetivos': forms.Textarea(attrs={'rows': 4}),
            'adaptacoes': forms.Textarea(attrs={'rows': 4}),
        }
        help_texts = {
            'periodo': 'Informe no formato ano.semestre (ex: 2026.1 ou 2026.2).',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['estudante'].queryset = Estudante.objects.filter(
                Q(ativo=True) | Q(pk=self.instance.estudante_id)
            ).order_by('nome')
        else:
            self.fields['estudante'].queryset = Estudante.objects.filter(
                ativo=True
            ).order_by('nome')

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

    def clean_periodo(self):
        periodo = self.cleaned_data.get('periodo', '').strip()
        if not re.fullmatch(r'[0-9]{4}\.[12]', periodo):
            raise forms.ValidationError(
                'Informe o período no formato ano.semestre (ex: 2026.2).'
            )
        return periodo

    def clean(self):
        cleaned_data = super().clean()
        estudante = cleaned_data.get('estudante')
        periodo = cleaned_data.get('periodo')
        if estudante and periodo:
            if not self.instance.pk:
                if PEI.objects.filter(estudante=estudante, periodo=periodo).exists():
                    raise forms.ValidationError(
                        'Já existe um PEI cadastrado para este estudante neste período.'
                    )
            else:
                alterou_chave = (
                    estudante.pk != self.instance.estudante_id
                    or periodo != self.instance.periodo
                )
                if alterou_chave and PEI.objects.filter(
                    estudante=estudante, periodo=periodo
                ).exists():
                    raise forms.ValidationError(
                        'Já existe um PEI cadastrado para este estudante neste período.'
                    )
        return cleaned_data


class DevolverPEIForm(forms.Form):
    justificativa = forms.CharField(
        label='Justificativa da devolução',
        widget=forms.Textarea(
            attrs={
                'rows': 3,
                'placeholder': 'Informe o motivo da devolução e os ajustes necessários',
            }
        ),
        error_messages={
            'required': 'A justificativa é obrigatória para devolver o PEI.',
        },
    )

    def clean_justificativa(self):
        justificativa = self.cleaned_data.get('justificativa', '').strip()
        if not justificativa:
            raise forms.ValidationError(
                'A justificativa é obrigatória para devolver o PEI.'
            )
        return justificativa


class AcompanhamentoForm(forms.ModelForm):
    class Meta:
        model = Acompanhamento
        fields = [
            'data',
            'orientacao_pedagogica',
            'observacao_sigilosa',
        ]
        widgets = {
            'data': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d',
            ),
            'orientacao_pedagogica': forms.Textarea(
                attrs={
                    'rows': 4,
                    'placeholder': 'Orientações visíveis aos docentes vinculados ao estudante',
                }
            ),
            'observacao_sigilosa': forms.Textarea(
                attrs={
                    'rows': 4,
                    'placeholder': 'Informações restritas à equipe e coordenação do AEE (opcional)',
                }
            ),
        }
        help_texts = {
            'orientacao_pedagogica': 'Visível para os docentes vinculados a este estudante.',
            'observacao_sigilosa': 'Sigilosa: nunca exibida para docentes.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['data'].widget.attrs['max'] = timezone.localdate().isoformat()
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

    def clean_data(self):
        data = self.cleaned_data.get('data')
        if data and data > timezone.localdate():
            raise forms.ValidationError(
                'A data do acompanhamento não pode ser uma data futura.'
            )
        return data
