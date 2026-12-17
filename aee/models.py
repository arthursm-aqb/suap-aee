from django.contrib.auth.models import User
from django.db import models


class Estudante(models.Model):
    class Necessidade(models.TextChoices):
        DEFICIENCIA_VISUAL = 'DEFICIENCIA_VISUAL', 'Deficiência Visual'
        DEFICIENCIA_AUDITIVA = 'DEFICIENCIA_AUDITIVA', 'Deficiência Auditiva'
        DEFICIENCIA_FISICA = 'DEFICIENCIA_FISICA', 'Deficiência Física'
        DEFICIENCIA_INTELECTUAL = 'DEFICIENCIA_INTELECTUAL', 'Deficiência Intelectual'
        TEA = 'TEA', 'Transtorno do Espectro Autista (TEA)'
        TDAH = 'TDAH', 'TDAH'
        ALTAS_HABILIDADES = 'ALTAS_HABILIDADES', 'Altas Habilidades / Superdotação'
        OUTRA = 'OUTRA', 'Outra'

    matricula = models.CharField('Matrícula', max_length=14, unique=True)
    nome = models.CharField('Nome', max_length=200)
    data_nascimento = models.DateField('Data de nascimento')
    curso = models.CharField('Curso', max_length=150)
    necessidade = models.CharField(
        'Necessidade',
        max_length=50,
        choices=Necessidade.choices,
    )
    ativo = models.BooleanField('Ativo', default=True)
    docentes = models.ManyToManyField(
        User,
        verbose_name='Docentes',
        related_name='estudantes_aee',
        blank=True,
    )

    class Meta:
        verbose_name = 'Estudante'
        verbose_name_plural = 'Estudantes'
        ordering = ['nome']

    def __str__(self):
        return f'{self.nome} ({self.matricula})'


class PEI(models.Model):
    class Situacao(models.TextChoices):
        RASCUNHO = 'RASCUNHO', 'Rascunho'
        EM_ANALISE = 'EM_ANALISE', 'Em análise'
        APROVADO = 'APROVADO', 'Aprovado'
        DEVOLVIDO = 'DEVOLVIDO', 'Devolvido'

    estudante = models.ForeignKey(
        Estudante,
        on_delete=models.CASCADE,
        related_name='peis',
        verbose_name='Estudante',
    )
    periodo = models.CharField(
        'Período',
        max_length=6,
        help_text='Formato ano.semestre (ex: 2026.2)',
    )
    objetivos = models.TextField('Objetivos')
    adaptacoes = models.TextField('Adaptações')
    situacao = models.CharField(
        'Situação',
        max_length=20,
        choices=Situacao.choices,
        default=Situacao.RASCUNHO,
    )
    versao = models.PositiveIntegerField('Versão', default=1)
    autor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='peis_criados',
        verbose_name='Autor',
    )

    class Meta:
        verbose_name = 'PEI'
        verbose_name_plural = 'PEIs'
        ordering = ['-periodo', '-versao']

    def __str__(self):
        return f'PEI {self.periodo} v{self.versao} - {self.estudante.nome}'


class HistoricoPEI(models.Model):
    pei = models.ForeignKey(
        PEI,
        on_delete=models.CASCADE,
        related_name='historicos',
        verbose_name='PEI',
    )
    situacao_anterior = models.CharField(
        'Situação anterior',
        max_length=20,
        choices=PEI.Situacao.choices,
        blank=True,
    )
    situacao_nova = models.CharField(
        'Situação nova',
        max_length=20,
        choices=PEI.Situacao.choices,
    )
    usuario = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='historicos_pei',
        verbose_name='Usuário',
    )
    data_hora = models.DateTimeField('Data/Hora', auto_now_add=True)
    justificativa = models.TextField('Justificativa', blank=True)

    class Meta:
        verbose_name = 'Histórico do PEI'
        verbose_name_plural = 'Históricos dos PEIs'
        ordering = ['-data_hora']

    def __str__(self):
        return f'{self.pei} ({self.situacao_anterior} -> {self.situacao_nova})'


class Acompanhamento(models.Model):
    estudante = models.ForeignKey(
        Estudante,
        on_delete=models.CASCADE,
        related_name='acompanhamentos',
        verbose_name='Estudante',
    )
    data = models.DateField('Data')
    autor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='acompanhamentos_criados',
        verbose_name='Autor',
    )
    orientacao_pedagogica = models.TextField('Orientação pedagógica')
    observacao_sigilosa = models.TextField('Observação sigilosa', blank=True)

    class Meta:
        verbose_name = 'Acompanhamento'
        verbose_name_plural = 'Acompanhamentos'
        ordering = ['-data', '-id']

    def __str__(self):
        return f'Acompanhamento de {self.estudante.nome} em {self.data}'
