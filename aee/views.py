from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from .forms import EstudanteForm
from .models import Estudante


class HomeView(LoginRequiredMixin, TemplateView):
    template_name = 'aee/home.html'


class EquipeAEEMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.groups.filter(name='equipe_aee').exists()

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied
        return super().handle_no_permission()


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
