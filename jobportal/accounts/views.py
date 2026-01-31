from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Profile

def register(request):
    if request.method == "POST":
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        role = request.POST.get('role', '').strip()
        phone = request.POST.get('phone', '').strip()
        location = request.POST.get('location', '').strip()

        # Basic validation
        if not username:
            messages.error(request, 'Username is required.')
            return redirect('register')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken. Please choose another username.')
            return redirect('register')

        if not password or len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
            return redirect('register')

        if role not in ('worker', 'employer'):
            messages.error(request, 'Please select a valid role.')
            return redirect('register')

        if not phone:
            messages.error(request, 'Phone number is required.')
            return redirect('register')

        if not location:
            messages.error(request, 'Location is required.')
            return redirect('register')

        user = User.objects.create_user(username=username, password=password)
        Profile.objects.create(
            user=user,
            role=role,
            phone=phone,
            location=location
        )
        messages.success(request, 'Account created successfully. Please sign in.')
        return redirect('login')

    return render(request, 'register.html')


def user_login(request):
    if request.method == "POST":
        user = authenticate(
            username=request.POST['username'],
            password=request.POST['password']
        )
        if user:
            login(request, user)
            messages.success(request, 'Login successful. Welcome back!')
            return redirect('job_list')
        else:
            messages.error(request, 'Incorrect username or password.')
            return redirect('login')
    return render(request, 'login.html')


def user_logout(request):
    logout(request)
    return redirect('login')


@login_required
def settings(request):
    profile = Profile.objects.get(user=request.user)
    
    if request.method == "POST":
        profile.phone = request.POST.get('phone', profile.phone)
        profile.location = request.POST.get('location', profile.location)
        profile.skills = request.POST.get('skills', profile.skills)
        profile.save()
        
        request.user.first_name = request.POST.get('first_name', request.user.first_name)
        request.user.last_name = request.POST.get('last_name', request.user.last_name)
        request.user.save()
        
        return redirect('settings')
    
    return render(request, 'settings.html', {'profile': profile})
