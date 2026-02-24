from django import forms

from .models import Order, OrderItem, Product


class LoginForm(forms.Form):
    username = forms.CharField(label="Логин")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["article", "name", "price", "discount", "quantity", "description", "image", "category", "manufacturer", "supplier"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["number", "client", "order_date", "delivery_date", "pickup_point", "status", "code"]
        widgets = {
            "order_date": forms.DateInput(attrs={"type": "date"}),
            "delivery_date": forms.DateInput(attrs={"type": "date"}),
        }


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ["product", "quantity"]


OrderItemFormSet = forms.inlineformset_factory(
    Order,
    OrderItem,
    form=OrderItemForm,
    extra=1,
    can_delete=True,
)
