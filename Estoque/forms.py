from django import forms
from .models import Produto, Movimentacao

class ProdutoForm(forms.ModelForm):
    class Meta:
        model = Produto
        fields = ['nome', 'material', 'quantidade', 'estoque_minimo']

    def clean_quantidade(self):
        q = self.cleaned_data['quantidade']
        if q < 0:
            raise forms.ValidationError("Quantidade não pode ser negativa.")
        return q

class MovimentacaoForm(forms.Form):
    produto = forms.ModelChoiceField(queryset=Produto.objects.all())
    tipo = forms.ChoiceField(choices=Movimentacao.TIPO_CHOICES)
    quantidade = forms.IntegerField(min_value=1)
    observacao = forms.CharField(required=False, widget=forms.Textarea)
