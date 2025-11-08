from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from .models import Application, Category


class CustomUserCreationForm(UserCreationForm):
    full_name = forms.CharField(
        max_length=100,
        label='ФИО',
        widget=forms.TextInput(attrs={'placeholder': 'Иванов Иван Иванович'}),
        validators=[RegexValidator(r'^[а-яА-ЯёЁ\s-]+$', 'Только кириллические буквы, дефис и пробелы')]
    )

    email = forms.EmailField(
        label='Email',
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'example@mail.ru',
            'class': 'form-control'
        })
    )

    agree_to_terms = forms.BooleanField(
        label='Я согласен на обработку персональных данных',
        required=True,
        error_messages={'required': 'Вы должны согласиться на обработку персональных данных'}
    )

    def clean_full_name(self):
        full_name = self.cleaned_data['full_name']
        if len(full_name.strip().split()) < 2:
            raise ValidationError('Введите полное ФИО (минимум 2 слова)')
        return full_name

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email=email).exists():
            raise ValidationError('Пользователь с таким email уже существует')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        name_parts = self.cleaned_data['full_name'].strip().split()
        user.first_name = name_parts[0] if name_parts else ''
        user.last_name = ' '.join(name_parts[1:]) if len(name_parts) > 1 else ''
        if commit:
            user.save()
        return user

class CustomAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label='Логин',
        widget=forms.TextInput(attrs={
            'placeholder': 'Введите ваш логин',
            'class': 'form-control'
        }),
        validators=[RegexValidator(r'^[a-zA-Z]*$', 'Только латинские буквы')]
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Введите ваш пароль',
            'class': 'form-control'
        })
    )
    error_messages = {
        'invalid_login': "Неверный логин или пароль.",
        'inactive': "Этот аккаунт неактивен.",
    }

class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['title', 'description', 'category', 'photo']
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Название заявки',
                'class': 'form-control'
            }),
            'description': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Опишите ваше помещение...',
                'class': 'form-control'
            }),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'photo': forms.FileInput(attrs={'class': 'form-control'})
        }

    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        if photo:
            if photo.size > 2 * 1024 * 1024:  # 2MB
                raise ValidationError('Размер файла не должен превышать 2MB')
            return photo
        return photo

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'Название категории',
                'class': 'form-control'
            })
        }


class ApplicationStatusForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['status', 'design_image', 'comment']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
            'design_image': forms.FileInput(attrs={'class': 'form-control'}),
            'comment': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Комментарий для пользователя...',
                'class': 'form-control'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


        current_status = self.instance.status if self.instance else 'new'

        if current_status == 'new':

            self.fields['status'].choices = [
                ('in_progress', 'Принято в работу'),
                ('completed', 'Выполнено')
            ]
        else:

            self.fields['status'].widget.attrs['disabled'] = True
            self.fields['status'].required = False

    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        design_image = cleaned_data.get('design_image')
        comment = cleaned_data.get('comment')
        current_status = self.instance.status if self.instance else 'new'


        if current_status != 'new':
            raise ValidationError('Нельзя изменить статус заявки, которая уже в работе или выполнена')


        if status == 'completed':
            if not design_image:
                raise ValidationError({
                    'design_image': 'Для статуса "Выполнено" необходимо прикрепить изображение дизайна'
                })


        if status == 'in_progress':
            if not comment or not comment.strip():
                raise ValidationError({
                    'comment': 'Для статуса "Принято в работу" необходим комментарий'
                })

        return cleaned_data

    def save(self, commit=True):

        if 'status' in self.fields and self.fields['status'].widget.attrs.get('disabled'):
            self.fields['status'].widget.attrs.pop('disabled')
            self.instance.status = self.cleaned_data.get('status')

        instance = super().save(commit=False)


        if self.instance.status in ['in_progress', 'completed'] and self.instance.status != self.initial.get('status'):

            pass

        if commit:
            instance.save()
        return instance