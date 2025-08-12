from django.shortcuts import render, redirect, get_object_or_404, HttpResponse
from rfid_api.views import *
from django.contrib.auth.decorators import login_required

@login_required(login_url='/login-view/')
def dashboard(request):
    today = (timezone.now() - timedelta(days=-1)).date()
    wrongtoday = timezone.now().date()
    students = Student.objects.all().filter(is_authorized=True)
    unauthorized = Student.objects.all().filter(is_authorized=False)
    today_registered_students = Student.objects.filter(registered_at__date=wrongtoday, is_authorized=True)
    attendance_records = Attendance.objects.filter(
            date=today,
            check_in_time__isnull=False
        ).select_related('student').order_by('check_in_time')
    context = {
        "unauthorizeds":unauthorized,
        "students":students,
        "todayRegister":today_registered_students,
        "attendance_records":attendance_records
    }
    return render(request, 'index.html',context)

@login_required(login_url='/login-view/')
def students(request):
    students = Student.objects.all().filter(is_authorized=True)
    context = {
        "students":students
    }
    return render(request,'students.html',context)

@login_required(login_url='/login-view/')
def unauthorized(request):
    unauthorized = Student.objects.all().filter(is_authorized=False)
    context = {
        "unauthorizeds":unauthorized
    }
    return render(request,'unauthorized.html',context)

@login_required(login_url='/login-view/')
def latest_scan_status_api(request):
    """
    API endpoint to get the status of the last scanned RFID card.
    """
    global latest_rfid_scan_info
    return JsonResponse(latest_rfid_scan_info)

@login_required(login_url='/login-view/')
def check_in_view(request):
    return render(request,'check-in.html')

@login_required(login_url='/login-view/')
def check_out_view(request):
    return render(request,'check-out.html')


def login_view(request):
    return render(request,'authentication-login.html')