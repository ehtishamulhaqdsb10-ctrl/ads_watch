from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Deposit, Withdrawal

class CustomUserCreationForm(UserCreationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'placeholder': 'e.g., john_doe123'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'example@gmail.com'}))
    password1 = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Pass123!'}))
    password2 = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Pass123!'}))
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

class DepositForm(forms.ModelForm):
    class Meta:
        model = Deposit
        fields = ('amount', 'method', 'transaction_id')
        widgets = {
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter amount'}),
            'method': forms.Select(attrs={'class': 'form-control'}, choices=[('easypaisa','Easypaisa'),('jazzcash','JazzCash'),('bank','Bank Transfer')]),
            'transaction_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Transaction ID (optional)'}),
        }

class WithdrawalForm(forms.ModelForm):
    class Meta:
        model = Withdrawal
        fields = ('amount', 'method', 'account_number')
        widgets = {
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter amount'}),
            'method': forms.Select(attrs={'class': 'form-control'}, choices=[('easypaisa','Easypaisa'),('jazzcash','JazzCash'),('bank','Bank Transfer')]),
            'account_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your account number'}),
        }