from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import JournalEntry, TradingRule


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model  = User
        fields = ['username', 'email', 'password1', 'password2']


class JournalEntryForm(forms.ModelForm):
    class Meta:
        model  = JournalEntry
        fields = ['title', 'note', 'image']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. BTC breakout setup'}),
            'note':  forms.Textarea(attrs={'placeholder': 'What did you observe?', 'rows': 3}),
        }


class TradingRuleForm(forms.ModelForm):
    class Meta:
        model  = TradingRule
        fields = ['main_rule', 'alternative_rule']
        widgets = {
            'main_rule': forms.Textarea(attrs={
                'placeholder': 'e.g. Never risk more than 2% per trade.',
                'rows': 3,
            }),
            'alternative_rule': forms.Textarea(attrs={
                'placeholder': 'e.g. In high volatility, reduce to 1%.',
                'rows': 3,
            }),
        }
        labels = {
            'main_rule':        'Main Rule',
            'alternative_rule': 'Alternative Rule (optional)',
        }


class TradeSessionForm(forms.Form):
    """
    Dynamically builds one checkbox per rule owned by the user.
    Passed the user's queryset at instantiation time.
    """
    def __init__(self, *args, rules_queryset=None, **kwargs):
        super().__init__(*args, **kwargs)
        if rules_queryset is not None:
            for rule in rules_queryset:
                self.fields[f'rule_{rule.pk}'] = forms.BooleanField(
                    required=False,
                    label=rule.main_rule,
                )