from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('ads/', views.ads_watch, name='ads_watch'),
    path('my-plans/', views.my_plans, name='my_plans'),
    path('profile/', views.profile_view, name='profile'),
    path('ajax/watch-ad/', views.watch_ad_ajax, name='watch_ad_ajax'),
    path('ajax/complete-ad/', views.complete_ad_ajax, name='complete_ad_ajax'),
    path('deposit/', views.deposit, name='deposit'),
    path('withdrawal/', views.withdrawal, name='withdrawal'),
    path('contact/', views.contact, name='contact'),
    path('history/', views.history, name='history'),
    path('history-data/', views.history_data, name='history_data'),
    path('logout/', views.logout_view, name='logout'),
    path('api/packages/', views.api_packages, name='api_packages'),
    path('api/task-progress/', views.api_task_progress, name='api_task_progress'),
    path('buy-plan/<int:package_id>/', views.buy_plan_api, name='buy_plan_api'),
    path('clear-popup-flag/', views.clear_popup_flag, name='clear_popup_flag'),
    path('transactions/', views.all_transactions, name='transactions'),
    path('commissions/', views.commissions, name='commissions'),
]