from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Max, OuterRef, Q, Subquery
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from .forms import AcompanhamentoForm, DevolverPEIForm, EstudanteForm, PEIForm
from .models import Acompanhamento, Estudante, HistoricoPEI, PEI


class HomeView(LoginRequiredMixin, TemplateView):
    template_name = 'aee/home.html'


class GrupoRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    grupos_permitidos = ()

    def test_func(self):
        return self.request.user.groups.filter(
            name__in=self.grupos_permitidos
        ).exists()

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied
        return super().handle_no_permission()


class EquipeAEEMixin(GrupoRequiredMixin):
    grupos_permitidos = ('equipe_aee',)


class CoordenacaoAEEMixin(GrupoRequiredMixin):
    grupos_permitidos = ('coordenacao_aee',)


class EquipeOuCoordenacaoAEEMixin(GrupoRequiredMixin):
    grupos_permitidos = ('equipe_aee', 'coordenacao_aee')


class DocenteAEEMixin(GrupoRequiredMixin):
    grupos_permitidos = ('docente',)


class AEEOuDocenteMixin(GrupoRequiredMixin):
    grupos_permitidos = ('equipe_aee', 'coordenacao_aee', 'docente')


class EstudanteListView(EquipeAEEMixin, ListView):
    model = Estudante
    template_name = 'aee/estudante_list.html'
    context_object_name = 'estudantes'
    paginate_by = 10

    def get_queryset(self):
        queryset = Estudante.objects.prefetch_related('docentes')
        mostrar_inativos = self.request.GET.get('inativos') == '1'
        if not mostrar_inativos:
            queryset = queryset.filter(ativo=True)

        busca = self.request.GET.get('q', '').strip()
        if busca:
            queryset = queryset.filter(
                Q(nome__icontains=busca) | Q(matricula__icontains=busca)
            )

        necessidade = self.request.GET.get('necessidade', '').strip()
        if necessidade:
            queryset = queryset.filter(necessidade=necessidade)

        return queryset.order_by('nome')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['busca'] = self.request.GET.get('q', '').strip()
        context['necessidade_selecionada'] = self.request.GET.get('necessidade', '').strip()
        context['mostrar_inativos'] = self.request.GET.get('inativos') == '1'
        context['necessidades'] = Estudante.Necessidade.choices

        query_params = self.request.GET.copy()
        query_params.pop('page', None)
        context['query_string'] = query_params.urlencode()
        return context


class EstudanteCreateView(EquipeAEEMixin, CreateView):
    model = Estudante
    form_class = EstudanteForm
    template_name = 'aee/estudante_form.html'
    success_url = reverse_lazy('aee:estudante_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Cadastrar estudante'
        context['acao'] = 'Cadastrar'
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'Estudante {self.object.nome} cadastrado com sucesso.',
        )
        return response


class EstudanteUpdateView(EquipeAEEMixin, UpdateView):
    model = Estudante
    form_class = EstudanteForm
    template_name = 'aee/estudante_form.html'
    success_url = reverse_lazy('aee:estudante_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar estudante: {self.object.nome}'
        context['acao'] = 'Salvar alterações'
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'Cadastro de {self.object.nome} atualizado com sucesso.',
        )
        return response


class EstudanteInativarView(EquipeAEEMixin, View):
    def post(self, request, pk):
        estudante = get_object_or_404(Estudante, pk=pk)
        if estudante.ativo:
            estudante.ativo = False
            estudante.save(update_fields=['ativo'])
            messages.success(
                request,
                f'Estudante {estudante.nome} foi inativado (registro mantido).',
            )
        else:
            messages.info(
                request,
                f'Estudante {estudante.nome} já está inativo.',
            )
        return redirect('aee:estudante_list')


class MeusEstudantesListView(DocenteAEEMixin, ListView):
    model = Estudante
    template_name = 'aee/meus_estudantes_list.html'
    context_object_name = 'estudantes'
    paginate_by = 10

    def get_queryset(self):
        return (
            Estudante.objects.filter(ativo=True, docentes=self.request.user)
            .order_by('nome')
        )


class EstudanteDetailView(AEEOuDocenteMixin, DetailView):
    model = Estudante
    template_name = 'aee/estudante_detail.html'
    context_object_name = 'estudante'

    def _is_equipe_ou_coordenacao(self):
        return self.request.user.groups.filter(
            name__in=('equipe_aee', 'coordenacao_aee')
        ).exists()

    def get_object(self, queryset=None):
        estudante = super().get_object(queryset)
        if not self._is_equipe_ou_coordenacao():
            if not estudante.docentes.filter(pk=self.request.user.pk).exists():
                raise PermissionDenied(
                    'Você não está vinculado a este estudante.'
                )
        return estudante

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        grupos = set(self.request.user.groups.values_list('name', flat=True))
        is_equipe = 'equipe_aee' in grupos
        is_coord = 'coordenacao_aee' in grupos
        pode_ver_sigilo = is_equipe or is_coord

        acompanhamentos = (
            self.object.acompanhamentos.select_related('autor')
            .order_by('-data', '-id')
        )
        if not pode_ver_sigilo:
            acompanhamentos = acompanhamentos.defer('observacao_sigilosa')

        context['acompanhamentos'] = acompanhamentos
        context['pode_ver_sigilo'] = pode_ver_sigilo
        context['pode_registrar_acompanhamento'] = is_equipe
        context['pode_editar_estudante'] = is_equipe
        return context


class AcompanhamentoCreateView(EquipeAEEMixin, CreateView):
    model = Acompanhamento
    form_class = AcompanhamentoForm
    template_name = 'aee/acompanhamento_form.html'

    def get_estudante(self):
        if not hasattr(self, '_estudante'):
            self._estudante = get_object_or_404(Estudante, pk=self.kwargs['pk'])
        return self._estudante

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['estudante'] = self.get_estudante()
        return context

    def form_valid(self, form):
        form.instance.estudante = self.get_estudante()
        form.instance.autor = self.request.user
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'Acompanhamento registrado para {self.object.estudante.nome}.',
        )
        return response

    def get_success_url(self):
        return reverse('aee:estudante_detail', kwargs={'pk': self.object.estudante.pk})


def _build_pei_detail_context(request, pei, devolver_form=None):
    grupos = set(request.user.groups.values_list('name', flat=True))
    is_equipe = 'equipe_aee' in grupos
    is_coord = 'coordenacao_aee' in grupos
    return {
        'pei': pei,
        'historicos': pei.historicos.select_related('usuario').all(),
        'devolver_form': devolver_form or DevolverPEIForm(),
        'pode_editar': is_equipe
        and pei.situacao in (PEI.Situacao.RASCUNHO, PEI.Situacao.DEVOLVIDO),
        'pode_enviar_analise': is_equipe
        and pei.situacao in (PEI.Situacao.RASCUNHO, PEI.Situacao.DEVOLVIDO),
        'pode_analisar': is_coord and pei.situacao == PEI.Situacao.EM_ANALISE,
        'pode_nova_versao': is_equipe and pei.situacao == PEI.Situacao.APROVADO,
    }


class PEIListView(EquipeOuCoordenacaoAEEMixin, ListView):
    model = PEI
    template_name = 'aee/pei_list.html'
    context_object_name = 'peis'
    paginate_by = 10

    def get_queryset(self):
        queryset = PEI.objects.select_related('estudante', 'autor')

        busca = self.request.GET.get('q', '').strip()
        if busca:
            queryset = queryset.filter(
                Q(estudante__nome__icontains=busca)
                | Q(estudante__matricula__icontains=busca)
                | Q(periodo__icontains=busca)
            )

        situacao = self.request.GET.get('situacao', '').strip()
        if situacao:
            queryset = queryset.filter(situacao=situacao)

        return queryset.order_by('-periodo', 'estudante__nome', '-versao')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['busca'] = self.request.GET.get('q', '').strip()
        context['situacao_selecionada'] = self.request.GET.get('situacao', '').strip()
        context['situacoes'] = PEI.Situacao.choices

        query_params = self.request.GET.copy()
        query_params.pop('page', None)
        context['query_string'] = query_params.urlencode()
        return context


class PEIDetailView(EquipeOuCoordenacaoAEEMixin, DetailView):
    model = PEI
    template_name = 'aee/pei_detail.html'
    context_object_name = 'pei'

    def get_queryset(self):
        return PEI.objects.select_related('estudante', 'autor')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_build_pei_detail_context(self.request, self.object))
        return context


class PEICreateView(EquipeAEEMixin, CreateView):
    model = PEI
    form_class = PEIForm
    template_name = 'aee/pei_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Novo PEI'
        context['acao'] = 'Criar PEI'
        return context

    def form_valid(self, form):
        form.instance.situacao = PEI.Situacao.RASCUNHO
        form.instance.versao = 1
        form.instance.autor = self.request.user
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'PEI {self.object.periodo} (v{self.object.versao}) criado como rascunho.',
        )
        return response

    def get_success_url(self):
        return reverse('aee:pei_detail', kwargs={'pk': self.object.pk})


class PEIUpdateView(EquipeAEEMixin, UpdateView):
    model = PEI
    form_class = PEIForm
    template_name = 'aee/pei_form.html'

    def get_object(self, queryset=None):
        pei = super().get_object(queryset)
        if pei.situacao not in (PEI.Situacao.RASCUNHO, PEI.Situacao.DEVOLVIDO):
            raise PermissionDenied(
                'PEI aprovado ou em análise não pode ser editado.'
            )
        return pei

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = (
            f'Editar PEI {self.object.periodo} v{self.object.versao} — {self.object.estudante.nome}'
        )
        context['acao'] = 'Salvar alterações'
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'PEI {self.object.periodo} (v{self.object.versao}) atualizado com sucesso.',
        )
        return response

    def get_success_url(self):
        return reverse('aee:pei_detail', kwargs={'pk': self.object.pk})


class PEIEnviarAnaliseView(EquipeAEEMixin, View):
    def post(self, request, pk):
        pei = get_object_or_404(PEI, pk=pk)
        if pei.situacao not in (PEI.Situacao.RASCUNHO, PEI.Situacao.DEVOLVIDO):
            return HttpResponseBadRequest(
                'Somente PEIs em rascunho ou devolvidos podem ser enviados para análise.'
            )

        with transaction.atomic():
            situacao_anterior = pei.situacao
            pei.situacao = PEI.Situacao.EM_ANALISE
            pei.save(update_fields=['situacao'])
            HistoricoPEI.objects.create(
                pei=pei,
                situacao_anterior=situacao_anterior,
                situacao_nova=PEI.Situacao.EM_ANALISE,
                usuario=request.user,
            )

        messages.success(
            request,
            f'PEI {pei.periodo} (v{pei.versao}) enviado para análise.',
        )
        return redirect('aee:pei_detail', pk=pei.pk)


class PEIAprovarView(CoordenacaoAEEMixin, View):
    def post(self, request, pk):
        pei = get_object_or_404(PEI, pk=pk)
        if pei.situacao != PEI.Situacao.EM_ANALISE:
            return HttpResponseBadRequest(
                'Somente PEIs em análise podem ser aprovados.'
            )

        with transaction.atomic():
            situacao_anterior = pei.situacao
            pei.situacao = PEI.Situacao.APROVADO
            pei.save(update_fields=['situacao'])
            HistoricoPEI.objects.create(
                pei=pei,
                situacao_anterior=situacao_anterior,
                situacao_nova=PEI.Situacao.APROVADO,
                usuario=request.user,
            )

        messages.success(
            request,
            f'PEI {pei.periodo} (v{pei.versao}) aprovado com sucesso.',
        )
        return redirect('aee:pei_detail', pk=pei.pk)


class PEIDevolverView(CoordenacaoAEEMixin, View):
    def post(self, request, pk):
        pei = get_object_or_404(PEI.objects.select_related('estudante', 'autor'), pk=pk)
        if pei.situacao != PEI.Situacao.EM_ANALISE:
            return HttpResponseBadRequest(
                'Somente PEIs em análise podem ser devolvidos.'
            )

        form = DevolverPEIForm(request.POST)
        if not form.is_valid():
            context = _build_pei_detail_context(request, pei, devolver_form=form)
            return render(request, 'aee/pei_detail.html', context, status=400)

        with transaction.atomic():
            situacao_anterior = pei.situacao
            pei.situacao = PEI.Situacao.DEVOLVIDO
            pei.save(update_fields=['situacao'])
            HistoricoPEI.objects.create(
                pei=pei,
                situacao_anterior=situacao_anterior,
                situacao_nova=PEI.Situacao.DEVOLVIDO,
                usuario=request.user,
                justificativa=form.cleaned_data['justificativa'],
            )

        messages.success(
            request,
            f'PEI {pei.periodo} (v{pei.versao}) devolvido para ajustes.',
        )
        return redirect('aee:pei_detail', pk=pei.pk)


class PEINovaVersaoView(EquipeAEEMixin, View):
    def post(self, request, pk):
        pei = get_object_or_404(PEI, pk=pk)
        if pei.situacao != PEI.Situacao.APROVADO:
            return HttpResponseBadRequest(
                'Somente PEIs aprovados podem gerar nova versão.'
            )

        with transaction.atomic():
            maior_versao = (
                PEI.objects.filter(
                    estudante=pei.estudante,
                    periodo=pei.periodo,
                ).aggregate(Max('versao'))['versao__max']
                or pei.versao
            )
            novo_pei = PEI.objects.create(
                estudante=pei.estudante,
                periodo=pei.periodo,
                objetivos=pei.objetivos,
                adaptacoes=pei.adaptacoes,
                situacao=PEI.Situacao.RASCUNHO,
                versao=maior_versao + 1,
                autor=request.user,
            )

        messages.success(
            request,
            f'Nova versão (v{novo_pei.versao}) criada como rascunho; versão anterior preservada.',
        )
        return redirect('aee:pei_detail', pk=novo_pei.pk)


class PainelEquipeView(EquipeOuCoordenacaoAEEMixin, ListView):
    model = Estudante
    template_name = 'aee/painel.html'
    context_object_name = 'estudantes'
    paginate_by = 10

    def get_queryset(self):
        ultimo_pei_situacao = Subquery(
            PEI.objects.filter(estudante=OuterRef('pk'))
            .order_by('-periodo', '-versao')
            .values('situacao')[:1]
        )
        return (
            Estudante.objects.filter(ativo=True)
            .annotate(
                total_acompanhamentos=Count('acompanhamentos', distinct=True),
                ultimo_acompanhamento=Max('acompanhamentos__data'),
                situacao_pei_atual=ultimo_pei_situacao,
            )
            .filter(total_acompanhamentos__gt=0)
            .order_by('ultimo_acompanhamento', 'nome')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        peis_resumo = PEI.objects.aggregate(
            em_analise=Count('id', filter=Q(situacao=PEI.Situacao.EM_ANALISE)),
            devolvidos=Count('id', filter=Q(situacao=PEI.Situacao.DEVOLVIDO)),
        )
        context['total_estudantes_painel'] = context['page_obj'].paginator.count
        context['peis_em_analise'] = peis_resumo['em_analise']
        context['peis_devolvidos'] = peis_resumo['devolvidos']
        context['situacao_labels'] = dict(PEI.Situacao.choices)
        return context
