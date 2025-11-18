from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, TemplateView
from django.db import transaction, models

from .models import Produto, Movimentacao
from .forms import ProdutoForm, MovimentacaoForm


class HomeView(LoginRequiredMixin, TemplateView):
    """Página inicial após login, com alertas de estoque."""
    template_name = 'Estoque/home.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        # quantidade total de produtos
        ctx['total_produtos'] = Produto.objects.count()

        # alerta automático (estoque < mínimo)
        ctx['alertas'] = Produto.objects.filter(
            quantidade__lt=models.F('estoque_minimo')
        ).order_by('nome')

        return ctx

class ProdutoListView(LoginRequiredMixin, ListView):
    """Lista os produtos em ordem alfabética + busca."""
    model = Produto
    template_name = 'Estoque/produto_list.html'
    context_object_name = 'produtos'
    ordering = ['nome']

    def get_queryset(self):
        qs = super().get_queryset().order_by('nome')
        q = self.request.GET.get('q')

        # busca por nome ou código
        if q:
            qs = qs.filter(
                models.Q(nome__icontains=q) |
                models.Q(codigo__icontains=q)
            )
        return qs


class ProdutoCreateView(LoginRequiredMixin, CreateView):
    """Criação de produto."""
    model = Produto
    form_class = ProdutoForm
    template_name = 'Estoque/produto_form.html'
    success_url = reverse_lazy('produto_list')

    def form_valid(self, form):
        messages.success(self.request, "Produto criado com sucesso.")
        return super().form_valid(form)


class ProdutoUpdateView(LoginRequiredMixin, UpdateView):
    """Edição de produto."""
    model = Produto
    form_class = ProdutoForm
    template_name = 'Estoque/produto_form.html'
    success_url = reverse_lazy('produto_list')

    def form_valid(self, form):
        messages.success(self.request, "Produto atualizado com sucesso.")
        return super().form_valid(form)


class ProdutoDeleteView(LoginRequiredMixin, DeleteView):
    """Exclusão de produto com verificação de movimentações."""
    model = Produto
    template_name = 'Estoque/produto_delete.html'
    success_url = reverse_lazy('produto_list')

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()

        # impede excluir produto que já tem movimentações (boa prática)
        if self.object.movimentacoes.exists():
            messages.error(request, "Não é permitido excluir produto com movimentações.")
            return redirect('produto_list')

        messages.success(request, "Produto excluído com sucesso.")
        return super().delete(request, *args, **kwargs)



@login_required
def movimentar(request):

    if request.method == 'POST':
        form = MovimentacaoForm(request.POST)

        if form.is_valid():
            produto = form.cleaned_data['produto']
            tipo = form.cleaned_data['tipo']      # 'E' ou 'S'
            quantidade = form.cleaned_data['quantidade']
            observacao = form.cleaned_data.get('observacao', '')

            # delta > 0 para entrada, < 0 para saída
            delta = quantidade if tipo == 'E' else -quantidade

            try:
                # inicia transação
                with transaction.atomic():

                    # lock na linha do produto → evita concorrência
                    prod_locked = Produto.objects.select_for_update().get(pk=produto.pk)

                    novo_saldo = prod_locked.quantidade + delta

                    # evita estoque negativo
                    if novo_saldo < 0:
                        messages.error(request, "Operação inválida: estoque insuficiente.")
                        return redirect('movimentar')

                    # atualiza quantidade
                    prod_locked.quantidade = novo_saldo
                    prod_locked.save()

                    # registra movimentação no histórico
                    Movimentacao.objects.create(
                        produto=prod_locked,
                        usuario=request.user,
                        tipo=tipo,
                        quantidade=quantidade,
                        observacao=observacao
                    )

                # fora da transação — mensagens
                if prod_locked.quantidade < prod_locked.estoque_minimo:
                    messages.warning(
                        request,
                        f"Atenção: Estoque mínimo atingido para {prod_locked.nome}!"
                    )

                messages.success(request, "Movimentação registrada com sucesso.")
                return redirect('movimentar')

            except Exception as e:
                messages.error(request, "Erro inesperado ao movimentar estoque.")
                print(e)
                return redirect('movimentar')

    else:
        form = MovimentacaoForm()

        produtos = Produto.objects.all().order_by('nome')

    return render(request, 'Estoque/movimentar.html', {
        'form': form,
        'produtos': produtos 
    })


class HistoricoListView(LoginRequiredMixin, ListView):
    """Mostra o histórico completo de movimentações."""
    model = Movimentacao
    template_name = 'Estoque/historico.html'
    context_object_name = 'movimentos'
    ordering = ['-data']

    def get_queryset(self):
        qs = super().get_queryset().select_related('produto', 'usuario')
        return qs
