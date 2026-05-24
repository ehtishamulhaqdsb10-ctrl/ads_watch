from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from datetime import timedelta
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from .forms import CustomUserCreationForm, DepositForm, WithdrawalForm
from .models import SiteSettings, Package, Ad, UserPackage, Deposit, Withdrawal, UserBalance, AdWatch
from django.db.models import Sum

def site_settings(request):
    settings = SiteSettings.objects.first()
    return {'site_settings': settings}

def landing(request):
    settings = SiteSettings.objects.first()
    packages = Package.objects.filter(is_active=True)[:3]
    
    # Use manual stats from SiteSettings if set
    if settings and settings.landing_total_users > 0:
        total_users = settings.landing_total_users
    else:
        total_users = User.objects.count()
    
    if settings and settings.landing_total_withdrawn > 0:
        total_withdrawn = float(settings.landing_total_withdrawn)
    else:
        total_withdrawn = Withdrawal.objects.filter(status='approved').aggregate(Sum('amount'))['amount__sum'] or 0
    
    if settings and settings.landing_total_ads_watched > 0:
        total_ads_watched = settings.landing_total_ads_watched
    else:
        total_ads_watched = AdWatch.objects.count()
    
    if settings and settings.landing_active_plans > 0:
        active_plans = settings.landing_active_plans
    else:
        active_plans = Package.objects.filter(is_active=True).count()
    
    context = {
        'settings': settings,
        'packages': packages,
        'total_users': total_users,
        'total_withdrawn': total_withdrawn,
        'total_ads_watched': total_ads_watched,
        'active_plans': active_plans,
    }
    return render(request, 'landing.html', context)

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserBalance.objects.create(user=user, balance=0)
            ref_code = request.GET.get('ref')
            if ref_code:
                try:
                    referrer = User.objects.get(username=ref_code)
                    request.session['referred_by'] = referrer.id
                except User.DoesNotExist:
                    pass
            login(request, user)
            request.session['show_welcome_popup'] = True
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    return render(request, 'register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            request.session['show_welcome_popup'] = True
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid credentials')
    return render(request, 'login.html')

@login_required
def dashboard(request):
    balance_obj, created = UserBalance.objects.get_or_create(user=request.user, defaults={'balance': 0})
    balance = balance_obj.balance
    
    total_deposit = Deposit.objects.filter(user=request.user, status='approved').aggregate(Sum('amount'))['amount__sum'] or 0
    total_withdrawal = Withdrawal.objects.filter(user=request.user, status='approved').aggregate(Sum('amount'))['amount__sum'] or 0
    today_earn = AdWatch.objects.filter(user_package__user=request.user, watched_date=timezone.now().date()).aggregate(Sum('earned_amount'))['earned_amount__sum'] or 0
    pending_withdraw = Withdrawal.objects.filter(user=request.user, status='pending').count()
    transactions = Deposit.objects.filter(user=request.user).count() + Withdrawal.objects.filter(user=request.user).count()
    invite_link = f"{request.build_absolute_uri('/')}register?ref={request.user.username}"
    invite_count = UserPackage.objects.filter(referred_by=request.user).values('user').distinct().count()
    
    user_packages = UserPackage.objects.filter(user=request.user, expires_at__gt=timezone.now())
    for up in user_packages:
        up.reset_daily_ads()
    
    available_packages = Package.objects.filter(is_active=True)
    
    context = {
        'balance': balance,
        'total_deposit': total_deposit,
        'total_withdrawal': total_withdrawal,
        'today_earn': today_earn,
        'pending_withdraw': pending_withdraw,
        'transactions': transactions,
        'invite_link': invite_link,
        'invite_count': invite_count,
        'user_packages': user_packages,
        'available_packages': available_packages,
        'user': request.user,
    }
    return render(request, 'dashboard.html', context)

@login_required
def ads_watch(request):
    user_packages = UserPackage.objects.filter(user=request.user, expires_at__gt=timezone.now(), package__isnull=False)
    selected_package_id = request.GET.get('package_id')
    if selected_package_id:
        current_package = get_object_or_404(UserPackage, id=selected_package_id, user=request.user)
    else:
        current_package = user_packages.first()
    
    if not current_package:
        messages.warning(request, 'You have no active packages. Buy one first.')
        return redirect('dashboard')
    
    current_package.reset_daily_ads()
    package = current_package.package
    ads = package.ads.all()
    total_ads_today = package.daily_ads
    watched_today = current_package.ads_watched_today
    remaining_ads = max(0, total_ads_today - watched_today)
    
    ad_list = list(ads)
    next_ad = None
    if ad_list and remaining_ads > 0:
        next_index = watched_today % len(ad_list)
        next_ad = ad_list[next_index]
    
    context = {
        'user_packages': user_packages,
        'current_package': current_package,
        'remaining_ads': remaining_ads,
        'next_ad': next_ad,
        'total_ads_today': total_ads_today,
        'watched_today': watched_today,
    }
    return render(request, 'ads_watch.html', context)

@login_required
def watch_ad_ajax(request):
    if request.method == 'POST':
        package_id = request.POST.get('package_id')
        user_package = get_object_or_404(UserPackage, id=package_id, user=request.user)
        user_package.reset_daily_ads()
        package = user_package.package
        ads = list(package.ads.all())
        total_daily = package.daily_ads
        watched = user_package.ads_watched_today
        
        if watched >= total_daily:
            return JsonResponse({'success': False, 'message': 'You have watched all ads for today. Come back tomorrow.'})
        
        if not ads:
            return JsonResponse({'success': False, 'message': 'No ads configured for this package.'})
        
        ad_index = watched % len(ads)
        ad = ads[ad_index]
        
        return JsonResponse({
            'success': True,
            'ad_id': ad.id,
            'ad_title': ad.title,
            'ad_image': ad.image.url if ad.image else None,
            'ad_external_url': ad.external_url,
        })
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@login_required
def complete_ad_ajax(request):
    if request.method == 'POST':
        package_id = request.POST.get('package_id')
        ad_id = request.POST.get('ad_id')
        user_package = get_object_or_404(UserPackage, id=package_id, user=request.user)
        ad = get_object_or_404(Ad, id=ad_id)
        user_package.reset_daily_ads()
        package = user_package.package
        total_daily = package.daily_ads
        
        if user_package.ads_watched_today >= total_daily:
            return JsonResponse({'success': False, 'message': 'Already completed today.'})
        
        today = timezone.now().date()
        already = AdWatch.objects.filter(user_package=user_package, ad=ad, watched_date=today).exists()
        if already:
            return JsonResponse({'success': False, 'message': 'This ad already watched today.'})
        
        earnings_per_ad = 5
        AdWatch.objects.create(user_package=user_package, ad=ad, earned_amount=earnings_per_ad)
        user_package.ads_watched_today += 1
        user_package.save()
        
        balance = UserBalance.objects.get(user=request.user)
        balance.balance += earnings_per_ad
        balance.save()
        
        remaining = total_daily - user_package.ads_watched_today
        return JsonResponse({'success': True, 'remaining_ads': remaining, 'earned': earnings_per_ad, 'new_balance': float(balance.balance)})
    return JsonResponse({'success': False})

@login_required
def deposit(request):
    settings = SiteSettings.objects.first()
    if request.method == 'POST':
        form = DepositForm(request.POST)
        if form.is_valid():
            deposit = form.save(commit=False)
            deposit.user = request.user
            deposit.status = 'pending'
            deposit.save()
            messages.success(request, 'Deposit request submitted. Awaiting admin approval.')
            return redirect('deposit')
    else:
        form = DepositForm()
    return render(request, 'deposit.html', {'form': form, 'settings': settings})

@login_required
def withdrawal(request):
    settings = SiteSettings.objects.first()
    if request.method == 'POST':
        form = WithdrawalForm(request.POST)
        if form.is_valid():
            wd = form.save(commit=False)
            wd.user = request.user
            wd.status = 'pending'
            wd.save()
            messages.success(request, 'Withdrawal request submitted.')
            return redirect('withdrawal')
    else:
        form = WithdrawalForm()
    return render(request, 'withdrawal.html', {'form': form, 'settings': settings})

@login_required
def contact(request):
    settings = SiteSettings.objects.first()
    return render(request, 'contact.html', {'settings': settings})

@login_required
def history(request):
    deposits = Deposit.objects.filter(user=request.user).order_by('-created_at')
    withdrawals = Withdrawal.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'history_modal.html', {'deposits': deposits, 'withdrawals': withdrawals})

@login_required
def history_data(request):
    deposits = Deposit.objects.filter(user=request.user).order_by('-created_at')
    withdrawals = Withdrawal.objects.filter(user=request.user).order_by('-created_at')
    
    def time_ago(date):
        delta = timezone.now() - date
        if delta.days > 0:
            return f"{delta.days} day{'s' if delta.days > 1 else ''} ago"
        elif delta.seconds > 3600:
            return f"{delta.seconds // 3600} hour{'s' if delta.seconds // 3600 > 1 else ''} ago"
        else:
            return f"{delta.seconds // 60} minute{'s' if delta.seconds // 60 > 1 else ''} ago"
    
    return JsonResponse({
        'deposits': [{'amount': float(d.amount), 'status': d.status, 'date': d.created_at.strftime('%Y-%m-%d %H:%M'), 'time_ago': time_ago(d.created_at), 'method': d.method} for d in deposits],
        'withdrawals': [{'amount': float(w.amount), 'status': w.status, 'date': w.created_at.strftime('%Y-%m-%d %H:%M'), 'time_ago': time_ago(w.created_at), 'method': w.method} for w in withdrawals],
    })

@login_required
def logout_view(request):
    logout(request)
    return redirect('landing')

@csrf_exempt
@login_required
def buy_plan_api(request, package_id):
    if request.method == 'POST':
        package = get_object_or_404(Package, id=package_id, is_active=True)
        balance = UserBalance.objects.get(user=request.user)
        
        if balance.balance >= package.price:
            balance.balance -= package.price
            balance.save()
            
            expires_at = timezone.now() + timedelta(days=package.duration_days)
            user_package = UserPackage.objects.create(
                user=request.user,
                package=package,
                expires_at=expires_at
            )
            
            referred_by_id = request.session.get('referred_by')
            if referred_by_id:
                try:
                    referrer = User.objects.get(id=referred_by_id)
                    user_package.referred_by = referrer
                    user_package.save()
                    bonus = (package.referral_bonus / 100) * float(package.price)
                    if bonus > 0:
                        referrer_balance = UserBalance.objects.get(user=referrer)
                        referrer_balance.balance += bonus
                        referrer_balance.save()
                    del request.session['referred_by']
                except:
                    pass
            
            return JsonResponse({'success': True, 'message': f'Purchased {package.name}!'})
        else:
            return JsonResponse({'success': False, 'message': 'Insufficient balance! Please deposit first.'})
    return JsonResponse({'success': False, 'message': 'Invalid request'})

def api_packages(request):
    packages = Package.objects.filter(is_active=True).values('id', 'name', 'price', 'duration_days', 'daily_ads', 'withdrawal_min', 'withdrawal_max', 'referral_bonus', 'earning_details')
    return JsonResponse(list(packages), safe=False)

@login_required
def api_task_progress(request):
    user_packages = UserPackage.objects.filter(user=request.user, expires_at__gt=timezone.now(), package__isnull=False)
    total_ads = sum([up.package.daily_ads for up in user_packages])
    watched = sum([up.ads_watched_today for up in user_packages])
    return JsonResponse({'total_ads': total_ads, 'watched': watched})

def clear_popup_flag(request):
    if 'show_welcome_popup' in request.session:
        del request.session['show_welcome_popup']
    return JsonResponse({'status': 'ok'})

@login_required
def my_plans(request):
    user_packages = UserPackage.objects.filter(user=request.user, expires_at__gt=timezone.now())
    for up in user_packages:
        up.reset_daily_ads()
    return render(request, 'my_plans.html', {'user_packages': user_packages})

@login_required
def profile_view(request):
    balance_obj, _ = UserBalance.objects.get_or_create(user=request.user)
    invite_link = f"{request.build_absolute_uri('/')}register?ref={request.user.username}"
    return render(request, 'profile.html', {
        'user': request.user,
        'balance': balance_obj.balance,
        'invite_link': invite_link,
    })

@login_required
def all_transactions(request):
    deposits = Deposit.objects.filter(user=request.user).order_by('-created_at')
    withdrawals = Withdrawal.objects.filter(user=request.user).order_by('-created_at')
    # Combine and sort by date
    transactions = []
    for d in deposits:
        transactions.append({'type': 'Deposit', 'amount': float(d.amount), 'status': d.status, 'date': d.created_at, 'method': d.method})
    for w in withdrawals:
        transactions.append({'type': 'Withdrawal', 'amount': float(w.amount), 'status': w.status, 'date': w.created_at, 'method': w.method})
    transactions.sort(key=lambda x: x['date'], reverse=True)
    return render(request, 'transactions.html', {'transactions': transactions})

@login_required
def commissions(request):
    # For now, show referral bonuses earned (from UserPackage where referred_by = request.user)
    referred_packages = UserPackage.objects.filter(referred_by=request.user).select_related('user', 'package')
    total_commission = 0
    commissions_list = []
    for up in referred_packages:
        bonus = (up.package.referral_bonus / 100) * float(up.package.price)
        total_commission += bonus
        commissions_list.append({
            'from_user': up.user.username,
            'package': up.package.name,
            'amount': bonus,
            'date': up.purchased_at
        })
    return render(request, 'commissions.html', {'commissions': commissions_list, 'total_commission': total_commission})