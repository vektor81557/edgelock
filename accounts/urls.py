from django.urls import path
from . import views

urlpatterns = [
    path('register/',                views.register_view,         name='register'),
    path('login/',                   views.login_view,            name='login'),
    path('logout/',                  views.logout_view,           name='logout'),

    # Journal
    path('journal/upload/',          views.journal_upload_view,   name='journal_upload'),
    path('journal/delete/<int:pk>/', views.journal_delete_view,   name='journal_delete'),

    # Rules
    path('rules/',                   views.rules_view,            name='rules'),
    path('rules/create/',            views.rule_create_view,      name='rule_create'),
    path('rules/edit/<int:pk>/',     views.rule_edit_view,        name='rule_edit'),
    path('rules/lock/<int:pk>/',     views.rule_lock_view,        name='rule_lock'),
    path('rules/delete/<int:pk>/',   views.rule_delete_view,      name='rule_delete'),

    # Trade Sessions
    path('session/log/',             views.trade_session_view,    name='trade_session'),
    path('session/history/',         views.session_history_view,  name='session_history'),

    # Discipline Chart
    path('chart/',                   views.discipline_chart_view, name='discipline_chart'),

    # Support
    path('support/',                 views.support_view,          name='support'),
]