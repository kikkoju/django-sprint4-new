from django import forms

from .models import Post, Comment
from .moderation import is_toxic

MODERATION_ERROR = 'Комментарий не проходит модерацию. ' \
    'Пожалуйста, сформулируйте мысль корректнее.'


class PostForm(forms.ModelForm):

    class Meta:
        model = Post
        fields = {
            'title',
            'text',
            'pub_date',
            'category',
            'location',
            'image'
        }
        widgets = {
            'pub_date': forms.DateInput(attrs={'type': 'date'})
        }


class CommentForm(forms.ModelForm):

    def clean_text(self):
        text = self.cleaned_data['text']
        if is_toxic(text):
            raise forms.ValidationError(MODERATION_ERROR)
        return text

    class Meta:
        model = Comment
        fields = (
            'text',
        )
