from django.shortcuts import render

# Create your views here.
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.contrib.admin.views.decorators import staff_member_required

@login_required
def home(request):
    return render(request, 'accounts/home.html')

def user_logout(request):
    """
    Logout for normal users
    """
    logout(request)
    return redirect('/login/')


@staff_member_required
def admin_logout(request):
    """
    Logout for admin users
    """
    logout(request)
    return redirect('/admin/login/?next=/admin/')