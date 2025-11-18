from django.urls import path
from . import views
from .views import (
    HomeView, 
    ProdutoListView,
    ProdutoCreateView,
    ProdutoUpdateView,
    ProdutoDeleteView,
    HistoricoListView 
)

urlpatterns = [

    path('produtos/', ProdutoListView.as_view(), name='produto_list'),
    path('produtos/novo/', ProdutoCreateView.as_view(), name='produto_create'),
    path('produtos/<int:pk>/editar/', ProdutoUpdateView.as_view(), name='produto_edit'),
    path('produtos/<int:pk>/deletar/', ProdutoDeleteView.as_view(), name='produto_delete'),
    
   
    path('', HomeView.as_view(), name='home' ), 
    path('movimentar/', views.movimentar, name='movimentar'),
    path('historico/', HistoricoListView.as_view(), name='historico'),
]