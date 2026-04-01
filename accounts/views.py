from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .forms import RegisterForm, JournalEntryForm, TradingRuleForm, TradeSessionForm
from .models import JournalEntry, TradingRule, TradeSession
import json
from django.core.serializers.json import DjangoJSONEncoder


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to EdgeLock, {user.username}!')
            return redirect('dashboard')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user     = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def dashboard_view(request):
    entries  = JournalEntry.objects.filter(user=request.user)
    rules    = TradingRule.objects.filter(user=request.user)
    sessions = TradeSession.objects.filter(user=request.user)[:5]
    return render(request, 'dashboard.html', {
        'entries':  entries,
        'rules':    rules,
        'sessions': sessions,
    })


# ── Journal ────────────────────────────────────────────────────────────────────

@login_required
def journal_upload_view(request):
    if request.method == 'POST':
        form = JournalEntryForm(request.POST, request.FILES)
        if form.is_valid():
            entry      = form.save(commit=False)
            entry.user = request.user
            entry.save()
            messages.success(request, 'Chart uploaded successfully.')
            return redirect('dashboard')
    else:
        form = JournalEntryForm()

    return render(request, 'accounts/journal_upload.html', {'form': form})


@login_required
def journal_delete_view(request, pk):
    entry = get_object_or_404(JournalEntry, pk=pk, user=request.user)
    if request.method == 'POST':
        entry.image.delete(save=False)
        entry.delete()
        messages.success(request, 'Entry deleted.')
    return redirect('dashboard')


# ── Trading Rules ──────────────────────────────────────────────────────────────

def check_and_unlock_rules(user):
    locked_rules = TradingRule.objects.filter(user=user, is_locked=True)
    for rule in locked_rules:
        rule.unlock_if_expired()


@login_required
def rules_view(request):
    check_and_unlock_rules(request.user)
    rules = TradingRule.objects.filter(user=request.user)
    return render(request, 'accounts/rules.html', {'rules': rules})


@login_required
def rule_create_view(request):
    if request.method == 'POST':
        form = TradingRuleForm(request.POST)
        if form.is_valid():
            rule      = form.save(commit=False)
            rule.user = request.user
            rule.save()
            messages.success(request, 'Rule created.')
            return redirect('rules')
    else:
        form = TradingRuleForm()

    return render(request, 'accounts/rule_form.html', {
        'form':  form,
        'title': 'Create Rule',
    })


@login_required
def rule_edit_view(request, pk):
    rule = get_object_or_404(TradingRule, pk=pk, user=request.user)

    if rule.is_locked:
        messages.error(request, 'This rule is locked and cannot be edited.')
        return redirect('rules')

    if request.method == 'POST':
        form = TradingRuleForm(request.POST, instance=rule)
        if form.is_valid():
            form.save()
            messages.success(request, 'Rule updated.')
            return redirect('rules')
    else:
        form = TradingRuleForm(instance=rule)

    return render(request, 'accounts/rule_form.html', {
        'form':  form,
        'title': 'Edit Rule',
        'rule':  rule,
    })


@login_required
def rule_lock_view(request, pk):
    rule = get_object_or_404(TradingRule, pk=pk, user=request.user)

    if request.method == 'POST':
        if not rule.is_locked:
            rule.is_locked = True
            rule.lock_date = timezone.now()
            rule.save()
            messages.success(request, 'Rule locked for 30 days.')
        else:
            messages.info(request, 'Rule is already locked.')

    return redirect('rules')


@login_required
def rule_delete_view(request, pk):
    rule = get_object_or_404(TradingRule, pk=pk, user=request.user)

    if request.method == 'POST':
        if rule.is_locked:
            messages.error(request, 'Locked rules cannot be deleted.')
            return redirect('rules')
        rule.delete()
        messages.success(request, 'Rule deleted.')

    return redirect('rules')


# ── Trade Session ──────────────────────────────────────────────────────────────

@login_required
def trade_session_view(request):
    rules = TradingRule.objects.filter(user=request.user)

    if not rules.exists():
        messages.error(request, 'You need at least one rule before logging a session.')
        return redirect('rules')

    if request.method == 'POST':
        form = TradeSessionForm(request.POST, rules_queryset=rules)
        if form.is_valid():
            total_rules    = rules.count()
            followed_pks   = [
                rule.pk for rule in rules
                if form.cleaned_data.get(f'rule_{rule.pk}')
            ]
            followed_count   = len(followed_pks)
            percentage_score = round((followed_count / total_rules) * 100, 2)

            session = TradeSession.objects.create(
                user             = request.user,
                total_rules      = total_rules,
                followed_rules   = followed_count,
                percentage_score = percentage_score,
            )
            session.rules_followed.set(followed_pks)

            messages.success(
                request,
                f'Session logged — you followed {percentage_score}% of your rules.'
            )
            return redirect('session_history')
    else:
        form = TradeSessionForm(rules_queryset=rules)

    return render(request, 'accounts/trade_session.html', {
        'form':  form,
        'rules': rules,
    })


@login_required
def session_history_view(request):
    sessions_qs = TradeSession.objects.filter(user=request.user)

    sessions = []
    for session in sessions_qs:
        sessions.append({
            'session': session,
            'missed':  session.total_rules - session.followed_rules,
        })

    return render(request, 'accounts/session_history.html', {'sessions': sessions})



@login_required
def discipline_chart_view(request):
    sessions = TradeSession.objects.filter(user=request.user).order_by('date')

    labels = [session.date.strftime("%b %d, %Y") for session in sessions]
    scores = [float(session.percentage_score) for session in sessions]

    return render(request, 'accounts/discipline_chart.html', {
        'labels':   json.dumps(labels, cls=DjangoJSONEncoder),
        'scores':   json.dumps(scores, cls=DjangoJSONEncoder),
        'sessions': sessions,
    })

@login_required
def support_view(request):
    return render(request, 'accounts/support.html')    
