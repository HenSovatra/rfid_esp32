
from django.urls import path
from .views import *

urlpatterns = [
    path('register-student/', RegisterStudentView.as_view(), name='register_student'),
    path('students/', StudentListView.as_view(), name='student_list'),
    path('register-student-new/', register_student_api, name='register_student_api'),
    path('remove-student/', remove_student_api, name='remove_student_api'),
    path('latest-scan-status/', latest_scan_status_api, name='latest_scan_status_api'),
    path('unauthorized-students/', UnauthorizedStudentsListAPIView.as_view(), name='unauthorized_students_api'),
    path('update-student/', UpdateStudentAPIView.as_view(), name='update_student_api'), # NEW
    path('delete-student/', DeleteStudentAPIView.as_view(), name='delete_student_api'), # NEW
    path('daily-attendance-summary/', DailyAttendanceSummaryAPIView.as_view(), name='daily_attendance_summary_api'), 
    path('attendance-by-date/', AttendanceByDateAPIView.as_view(), name='attendance_by_date_api'),
    path('attendance-checkout-by-date/', AttendanceCheckOutByDateAPIView.as_view(), name='attendance_checkout_by_date_api'),
    path('login/', LoginAPIView.as_view(), name='login'),
    path('logout/', LogoutAPIView.as_view(), name='logout_api'),
]
