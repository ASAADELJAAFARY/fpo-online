from django import forms
from django.contrib.auth.models import User
import re

class AdminRegistrationForm(forms.ModelForm):
    full_name = forms.CharField(max_length=100, label='Nom Complet', required=True)
    email = forms.EmailField(label='Adresse Gmail Académique', required=True)
    password = forms.CharField(widget=forms.PasswordInput, label='Mot de passe', required=True)
    confirm_password = forms.CharField(widget=forms.PasswordInput, label='Confirmer le mot de passe', required=True)

    class Meta:
        model = User
        fields = ['full_name', 'email', 'password']

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if not email.endswith('@edu.uiz.ac.ma'):
            raise forms.ValidationError("L'adresse email doit être une adresse académique valide (@uiz.ac.ma).")
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Cet email est déjà utilisé.")
        return email

    def clean_full_name(self):
        full_name = self.cleaned_data.get('full_name')
        if len(full_name.split()) < 2:
            raise forms.ValidationError("Veuillez entrer votre prénom et votre nom.")
        return full_name

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return cleaned_data

class VerificationForm(forms.Form):
    code = forms.CharField(max_length=6, label='Code de vérification', required=True)
