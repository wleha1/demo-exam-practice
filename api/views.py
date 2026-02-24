from django.contrib.auth import authenticate, login, logout
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import OrderForm, OrderItemFormSet, ProductForm
from .models import Category, Order, Product


def _is_admin(user):
    return user.groups.filter(name="Администратор").exists()


def _is_manager(user):
    return user.groups.filter(name="Менеджер").exists()


def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("product_list")
        return render(request, "login.html", {"error": "Неверный логин или пароль"})
    return render(request, "login.html")


def logout_view(request):
    logout(request)
    return redirect("login")


def guest_products(request):
    products = Product.objects.select_related("category").all()
    return render(request, "guest_products.html", {"products": products})


def product_list(request):
    if not request.user.is_authenticated:
        return redirect("guest_products")

    products = Product.objects.select_related("category", "manufacturer", "supplier")
    user = request.user
    show_filters = _is_admin(user) or _is_manager(user)

    if show_filters:
        search = request.GET.get("search", "")
        category_id = request.GET.get("category", "")
        sort = request.GET.get("sort", "")

        if search:
            products = products.filter(name__icontains=search)
        if category_id:
            products = products.filter(category_id=category_id)
        if sort == "price_asc":
            products = products.order_by("price")
        elif sort == "price_desc":
            products = products.order_by("-price")

        categories = Category.objects.all()
        return render(request, "products.html", {
            "products": products,
            "categories": categories,
            "search": search,
            "selected_category": category_id,
            "sort": sort,
            "show_filters": True,
            "show_admin_controls": _is_admin(user),
        })

    return render(request, "products.html", {
        "products": products,
        "show_filters": False,
        "show_admin_controls": _is_admin(user),
    })


def product_create(request):
    if not request.user.is_authenticated or not _is_admin(request.user):
        return redirect("product_list")

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("product_list")
    else:
        form = ProductForm()

    return render(request, "product_form.html", {"form": form, "title": "Добавить товар"})


def product_edit(request, pk):
    if not request.user.is_authenticated or not _is_admin(request.user):
        return redirect("product_list")

    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            return redirect("product_list")
    else:
        form = ProductForm(instance=product)

    return render(request, "product_form.html", {"form": form, "title": "Редактировать товар"})


def product_delete(request, pk):
    if not request.user.is_authenticated or not _is_admin(request.user):
        return redirect("product_list")

    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        try:
            product.delete()
            return redirect("product_list")
        except ProtectedError:
            return render(request, "product_confirm_delete.html", {
                "product": product,
                "error": "Невозможно удалить товар: он используется в существующих заказах.",
            })

    return render(request, "product_confirm_delete.html", {"product": product})


def order_list(request):
    if not request.user.is_authenticated:
        return redirect("login")

    user = request.user
    if _is_admin(user) or _is_manager(user):
        orders = Order.objects.select_related("client", "pickup_point").prefetch_related("items__product")
    else:
        orders = Order.objects.filter(client=user).select_related("pickup_point").prefetch_related("items__product")

    return render(request, "orders.html", {"orders": orders})


def order_create(request):
    if not request.user.is_authenticated or not _is_admin(request.user):
        return redirect("order_list")

    if request.method == "POST":
        form = OrderForm(request.POST)
        formset = OrderItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            order = form.save()
            formset.instance = order
            formset.save()
            return redirect("order_list")
    else:
        form = OrderForm()
        formset = OrderItemFormSet()

    return render(request, "order_form.html", {"form": form, "formset": formset, "title": "Добавить заказ"})


def order_edit(request, pk):
    if not request.user.is_authenticated or not _is_admin(request.user):
        return redirect("order_list")

    order = get_object_or_404(Order, pk=pk)

    if request.method == "POST":
        form = OrderForm(request.POST, instance=order)
        formset = OrderItemFormSet(request.POST, instance=order)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            return redirect("order_list")
    else:
        form = OrderForm(instance=order)
        formset = OrderItemFormSet(instance=order)

    return render(request, "order_form.html", {"form": form, "formset": formset, "title": "Редактировать заказ"})


def order_delete(request, pk):
    if not request.user.is_authenticated or not _is_admin(request.user):
        return redirect("order_list")

    order = get_object_or_404(Order, pk=pk)

    if request.method == "POST":
        order.delete()
        return redirect("order_list")

    return render(request, "order_confirm_delete.html", {"order": order})
