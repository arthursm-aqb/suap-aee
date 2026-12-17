from datetime import date

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from aee.models import Estudante


class Command(BaseCommand):
    help = 'Popula o banco de dados com grupos, usuários e estudantes iniciais do AEE.'

    def handle(self, *args, **options):
        grupos_nomes = ['equipe_aee', 'coordenacao_aee', 'docente']
        grupos = {}
        for nome in grupos_nomes:
            grupo, _ = Group.objects.get_or_create(name=nome)
            grupos[nome] = grupo

        usuarios_spec = [
            ('aee1', 'Equipe', 'AEE', 'equipe_aee'),
            ('coord1', 'Coordenação', 'AEE', 'coordenacao_aee'),
            ('prof1', 'Docente', 'Um', 'docente'),
            ('prof2', 'Docente', 'Dois', 'docente'),
        ]

        usuarios = {}
        for username, first_name, last_name, grupo_nome in usuarios_spec:
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'email': f'{username}@suap.edu.br',
                },
            )
            user.first_name = first_name
            user.last_name = last_name
            user.set_password('prova123')
            user.save()
            user.groups.set([grupos[grupo_nome]])
            usuarios[username] = user

        estudantes_spec = [
            {
                'matricula': '20261014040001',
                'nome': 'Ana Clara Silva',
                'data_nascimento': date(2007, 3, 15),
                'curso': 'Técnico em Informática',
                'necessidade': Estudante.Necessidade.TEA,
                'ativo': True,
                'docentes': [usuarios['prof1']],
            },
            {
                'matricula': '20261014040002',
                'nome': 'Bruno Henrique Souza',
                'data_nascimento': date(2006, 8, 22),
                'curso': 'Técnico em Eletrônica',
                'necessidade': Estudante.Necessidade.DEFICIENCIA_VISUAL,
                'ativo': True,
                'docentes': [usuarios['prof2']],
            },
            {
                'matricula': '20261014040003',
                'nome': 'Carla Beatriz Oliveira',
                'data_nascimento': date(2008, 1, 10),
                'curso': 'Técnico em Administração',
                'necessidade': Estudante.Necessidade.TDAH,
                'ativo': True,
                'docentes': [usuarios['prof2']],
            },
            {
                'matricula': '20261014040004',
                'nome': 'Daniel Lucas Pereira',
                'data_nascimento': date(2005, 11, 5),
                'curso': 'Técnico em Mecânica',
                'necessidade': Estudante.Necessidade.DEFICIENCIA_AUDITIVA,
                'ativo': True,
                'docentes': [],
            },
            {
                'matricula': '20251014040005',
                'nome': 'Eduarda Fernandes Lima',
                'data_nascimento': date(2004, 6, 30),
                'curso': 'Técnico em Informática',
                'necessidade': Estudante.Necessidade.DEFICIENCIA_FISICA,
                'ativo': False,
                'docentes': [],
            },
            {
                'matricula': '20261014040006',
                'nome': 'Felipe Augusto Mendes',
                'data_nascimento': date(2007, 2, 18),
                'curso': 'Técnico em Informática',
                'necessidade': Estudante.Necessidade.TEA,
                'ativo': True,
                'docentes': [usuarios['prof2']],
            },
            {
                'matricula': '20261014040007',
                'nome': 'Gabriela Rocha Martins',
                'data_nascimento': date(2006, 9, 12),
                'curso': 'Técnico em Edificações',
                'necessidade': Estudante.Necessidade.DEFICIENCIA_INTELECTUAL,
                'ativo': True,
                'docentes': [],
            },
            {
                'matricula': '20261014040008',
                'nome': 'Heitor Carvalho Nunes',
                'data_nascimento': date(2008, 4, 25),
                'curso': 'Técnico em Eletrônica',
                'necessidade': Estudante.Necessidade.ALTAS_HABILIDADES,
                'ativo': True,
                'docentes': [usuarios['prof2']],
            },
            {
                'matricula': '20261014040009',
                'nome': 'Isabela Almeida Costa',
                'data_nascimento': date(2007, 7, 3),
                'curso': 'Técnico em Química',
                'necessidade': Estudante.Necessidade.DEFICIENCIA_VISUAL,
                'ativo': True,
                'docentes': [],
            },
            {
                'matricula': '20261014040010',
                'nome': 'João Pedro Ribeiro',
                'data_nascimento': date(2005, 12, 19),
                'curso': 'Técnico em Mecânica',
                'necessidade': Estudante.Necessidade.DEFICIENCIA_FISICA,
                'ativo': True,
                'docentes': [],
            },
            {
                'matricula': '20261014040011',
                'nome': 'Larissa Teixeira Gomes',
                'data_nascimento': date(2006, 5, 28),
                'curso': 'Técnico em Administração',
                'necessidade': Estudante.Necessidade.OUTRA,
                'ativo': True,
                'docentes': [usuarios['prof2']],
            },
        ]

        for item in estudantes_spec:
            docentes = item['docentes']
            defaults = {k: v for k, v in item.items() if k not in ('matricula', 'docentes')}
            estudante, _ = Estudante.objects.update_or_create(
                matricula=item['matricula'],
                defaults=defaults,
            )
            estudante.docentes.set(docentes)

        self.stdout.write(
            self.style.SUCCESS(
                'Dados iniciais populados com sucesso: '
                f'{len(grupos)} grupos, {len(usuarios)} usuários e {len(estudantes_spec)} estudantes.'
            )
        )
