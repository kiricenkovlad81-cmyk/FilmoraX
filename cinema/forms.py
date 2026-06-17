from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Movie, Review, Genre, Comment, Message, Person


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Email')
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'


class MovieForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = ['title', 'content_type', 'mood', 'description', 'release_year', 'poster', 'poster_url', 'trailer_url', 'video_url', 'video_file', 'genres', 'actors', 'directors']
        widgets = {
            'title':        forms.TextInput(attrs={'class': 'form-control'}),
            'content_type': forms.Select(attrs={'class': 'form-select'}),
            'mood':         forms.Select(attrs={'class': 'form-select'}),
            'description':  forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'release_year': forms.NumberInput(attrs={'class': 'form-control'}),
            'poster':       forms.FileInput(attrs={'class': 'form-control'}),
            'poster_url':   forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://... ссылка на картинку'}),
            'trailer_url':  forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://youtu.be/...'}),
            'video_url':    forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://youtu.be/... полное видео (если без файла)'}),
            'video_file':   forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'video/*'}),
            'genres':       forms.CheckboxSelectMultiple(),
            'actors':       forms.CheckboxSelectMultiple(),
            'directors':    forms.CheckboxSelectMultiple(),
        }


class PersonForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = ['name', 'role', 'bio', 'birth_date', 'photo']
        widgets = {
            'name':       forms.TextInput(attrs={'class': 'form-control'}),
            'role':       forms.Select(attrs={'class': 'form-select'}),
            'bio':        forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'birth_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'photo':      forms.FileInput(attrs={'class': 'form-control'}),
        }


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'text']
        widgets = {
            'rating': forms.NumberInput(attrs={
                'class': 'form-range', 'type': 'range', 'min': 1, 'max': 10,
                'oninput': 'document.getElementById("ratingVal").innerText = this.value'
            }),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Ваш отзыв...'}),
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Написать комментарий...'})
        }
        labels = {'text': ''}


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Написать сообщение...'})
        }
        labels = {'text': ''}
