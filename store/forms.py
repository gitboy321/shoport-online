from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Profile
class RegistrationForm(UserCreationForm):
    email=forms.EmailField(required=True)
    class Meta(UserCreationForm.Meta):
        model=User
        fields=('username','email')
    def clean_email(self):
        email=self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists(): raise forms.ValidationError('Email already registered.')
        return email
class ProfileForm(forms.ModelForm):
    class Meta:
        model=Profile
        fields=('full_name','mobile','address','city','state','postal_code')
        widgets={'address':forms.Textarea(attrs={'rows':3})}
