from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import Application, Category
from .forms import (CustomUserCreationForm, CustomAuthenticationForm,
                    ApplicationForm, CategoryForm, ApplicationStatusForm)


def home(request):
    completed_applications = Application.objects.filter(status='completed')[:4]
    in_progress_count = Application.objects.filter(status='in_progress').count()

    context = {
        'completed_applications': completed_applications,
        'in_progress_count': in_progress_count,
    }
    return render(request, 'main/home.html', context)


def register(request):
    if request.user.is_authenticated:
        messages.info(request, 'Вы уже авторизованы')
        return redirect('profile')

    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                login(request, user)
                messages.success(request, f'Добро пожаловать, {user.first_name}! Регистрация прошла успешно!')
                return redirect('profile')
            except Exception as e:
                messages.error(request, f'Ошибка при создании пользователя: {str(e)}')
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме')
    else:
        form = CustomUserCreationForm()

    return render(request, 'main/register.html', {'form': form})


def user_login(request):
    if request.user.is_authenticated:
        messages.info(request, 'Вы уже авторизованы')
        if request.user.is_superuser:
            return redirect('admin_dashboard')
        return redirect('profile')

    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, f'Добро пожаловать, {user.first_name or user.username}!')

                if user.is_superuser:
                    return redirect('admin_dashboard')
                else:
                    return redirect('profile')
            else:
                messages.error(request, 'Неверный логин или пароль')
        else:

            pass

    else:
        form = CustomAuthenticationForm()

    return render(request, 'main/login.html', {'form': form})


@login_required
def user_logout(request):
    username = request.user.username
    logout(request)
    messages.success(request, f'Вы успешно вышли из системы. До свидания, {username}!')
    return redirect('home')


@login_required
def profile(request):
    applications = Application.objects.filter(user=request.user).select_related('category')

    status_filter = request.GET.get('status')
    if status_filter:
        applications = applications.filter(status=status_filter)

    context = {
        'applications': applications,
        'status_filter': status_filter,
    }
    return render(request, 'main/profile.html', context)


@login_required
def create_application(request):
    if request.method == 'POST':
        form = ApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save(commit=False)
            application.user = request.user
            application.save()
            messages.success(request, 'Заявка успешно создана!')
            return redirect('profile')
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме')
    else:
        form = ApplicationForm()

    categories = Category.objects.all()
    context = {
        'form': form,
        'categories': categories,
    }
    return render(request, 'main/create_application.html', context)


@login_required
def delete_application(request, pk):
    application = get_object_or_404(Application, pk=pk, user=request.user)

    if application.status not in ['new']:
        messages.error(request, 'Нельзя удалить заявку, которая уже в работе или выполнена')
        return redirect('profile')

    if request.method == 'POST':
        application.delete()
        messages.success(request, 'Заявка успешно удалена')
        return redirect('profile')

    return render(request, 'main/confirm_delete.html', {'application': application})


def is_admin(user):
    return user.is_superuser


@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    applications = Application.objects.all().select_related('user', 'category')
    categories = Category.objects.all()

    stats = {
        'total': applications.count(),
        'new': applications.filter(status='new').count(),
        'in_progress': applications.filter(status='in_progress').count(),
        'completed': applications.filter(status='completed').count(),
    }

    context = {
        'applications': applications,
        'categories': categories,
        'stats': stats,
    }
    return render(request, 'main/admin_dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def update_application_status(request, pk):
    application = get_object_or_404(Application, pk=pk)

    if request.method == 'POST':
        form = ApplicationStatusForm(request.POST, request.FILES, instance=application)
        if form.is_valid():
            application = form.save()
            messages.success(request,
                             f'Статус заявки "{application.title}" успешно изменен на "{application.get_status_display()}"')
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме')
    else:
        form = ApplicationStatusForm(instance=application)

    context = {
        'form': form,
        'application': application,
    }
    return render(request, 'main/update_status.html', context)

@login_required
def delete_application(request, pk):
    application = get_object_or_404(Application, pk=pk, user=request.user)

    if application.status != 'new':
        messages.error(request, 'Нельзя удалить заявку, которая уже в работе или выполнена')
        return redirect('profile')

    if request.method == 'POST':
        application.delete()
        messages.success(request, 'Заявка успешно удалена')
        return redirect('profile')

    return render(request, 'main/confirm_delete.html', {'application': application})

def create_application(request):
    try:
        if request.method == 'POST':
            form = ApplicationForm(request.POST, request.FILES)
            if form.is_valid():
                application = form.save(commit=False)
                application.user = request.user
                application.save()
                messages.success(request, 'Заявка успешно создана!')
                return redirect('profile')
            else:
                messages.error(request, 'Пожалуйста, исправьте ошибки в форме')
        else:
            form = ApplicationForm()

        context = {'form': form}
        return render(request, 'main/create_application.html', context)

    except Exception as e:
        messages.error(request, f'Произошла ошибка при создании заявки: {str(e)}')
        return redirect('profile')

@user_passes_test(is_admin)
def manage_categories(request):
    if request.method == 'POST':
        if 'add' in request.POST:
            form = CategoryForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, 'Категория добавлена')
                return redirect('manage_categories')
            else:
                messages.error(request, 'Ошибка при добавлении категории')
        elif 'delete' in request.POST:
            category_id = request.POST.get('category_id')
            category = get_object_or_404(Category, pk=category_id)

            if Application.objects.filter(category=category).exists():
                messages.error(request, 'Нельзя удалить категорию, в которой есть заявки')
            else:
                category.delete()
                messages.success(request, 'Категория удалена')
            return redirect('manage_categories')
    else:
        form = CategoryForm()

    categories = Category.objects.all()
    context = {
        'form': form,
        'categories': categories,
    }
    return render(request, 'main/manage_categories.html', context)

