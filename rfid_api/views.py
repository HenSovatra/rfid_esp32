# rfid_api/views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import *
from .serializers import StudentSerializer
from django.http import JsonResponse
import json
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.db.models import Count, Case, When, Value, CharField, Q # Import Q for complex filters
from django.db.models.functions import TruncDate
from datetime import timedelta, date
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.utils.decorators import method_decorator 

latest_rfid_scan_info = {
    'rfid_uid': None,
    'status': None, # e.g., "Registered", "Unauthorized", "Already Authorized"
    'timestamp': None # To help with freshness, though not strictly used by frontend polling logic here
}

class RegisterStudentView(APIView):
    """
    API endpoint to handle RFID scans (registration or attendance).
    """
    def post(self, request, *args, **kwargs):
        global latest_rfid_scan_info # Declare global here to modify the module-level variable

        rfid_uid = request.data.get('rfid_uid')
        name = request.data.get('name') # Only used for new registrations from web UI
        student_id = request.data.get('student_id') # Only used for new registrations from web UI
        image = request.FILES.get('image') # Only used for new registrations from web UI
        is_authorized_from_web = request.data.get('is_authorized', 'false').lower() == 'true'

        if not rfid_uid:
            return Response(
                {"error": "RFID UID is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            student, created = Student.objects.get_or_create(rfid_uid=rfid_uid)
            message = ""
            current_scan_status = ""
            now = timezone.now() # Get current timezone-aware datetime
            today = (now - timedelta(days=1)).date() # Get just the date part for attendance record
            
            attendance_record = None # Initialize attendance_record to None

            if not created:
                # Student already exists
                if student.is_authorized:
                    # --- Handle attendance for authorized student ---
                    attendance_record, attendance_created = Attendance.objects.get_or_create(
                        student=student,
                        date=today,
                        defaults={'check_in_time': now} # Set check_in_time if record is newly created
                    )

                    if attendance_created:
                        message = f"Student {student.name} checked in successfully."
                        current_scan_status = "Checked In"
                    elif attendance_record.check_out_time:
                        # Already checked in and checked out today
                        message = f"Student {student.name} already checked in and out today."
                        current_scan_status = "Already Checked Out"
                    elif attendance_record.check_in_time and not attendance_record.check_out_time:
                        # Already checked in, now checking out
                        attendance_record.check_out_time = now
                        attendance_record.save()
                        message = f"Student {student.name} checked out successfully."
                        current_scan_status = "Checked Out"
                    else:
                        # Fallback for unexpected state (e.g., check_in_time is null but not created)
                        message = f"Student {student.name} scanned. Attendance updated."
                        current_scan_status = "Attendance Updated"

                    # For authorized students, clear the latest_rfid_scan_info
                    # so it doesn't trigger a notification on page refresh for an authorized scan.
                    latest_rfid_scan_info = {
                        'rfid_uid': None,
                        'status': None,
                        'timestamp': None
                    }

                else:
                    # Student exists but is unauthorized (e.g., from a previous unauthorized scan)
                    if is_authorized_from_web:
                        # This path is for when we register an unauthorized student from the web UI
                        student.name = name
                        student.student_id = student_id
                        if image:
                            student.image = image
                        student.is_authorized = True # Authorize from web UI
                        student.save()
                        message = "Student authorized and updated successfully."
                        current_scan_status = "Registered & Authorized"
                        # Clear notification for this RFID as it's now authorized
                        latest_rfid_scan_info = {
                            'rfid_uid': None,
                            'status': None,
                            'timestamp': None
                        }
                    else:
                        # Card scanned by ESP32, student is still unauthorized
                        message = "Card scanned. Student is unauthorized."
                        current_scan_status = "Unauthorized"
                        # Update latest scan info for notification
                        latest_rfid_scan_info = {
                            'rfid_uid': rfid_uid,
                            'status': current_scan_status,
                            'timestamp': now
                        }

            else: # New student created (rfid_uid was not found in DB)
                if is_authorized_from_web:
                    # New student registered from web UI (should be authorized immediately)
                    student.name = name
                    student.student_id = student_id
                    if image:
                        student.image = image
                    student.is_authorized = True
                    student.save()
                    message = "New student registered and authorized."
                    current_scan_status = "Registered & Authorized"
                    # Clear notification as it's now authorized
                    latest_rfid_scan_info = {
                        'rfid_uid': None,
                        'status': None,
                        'timestamp': None
                    }
                else:
                    # New RFID scanned by ESP32, student is unauthorized by default
                    message = "New RFID registered as unauthorized."
                    current_scan_status = "Unauthorized"
                    # Update latest scan info for notification
                    latest_rfid_scan_info = {
                        'rfid_uid': rfid_uid,
                        'status': current_scan_status,
                        'timestamp': now
                    }

            # Prepare the response data, including student_name and timestamp
            response_data = {
                "message": message,
                "rfid_uid": rfid_uid,
                "status": current_scan_status,
                "student_name": student.name if student.name else "Unnamed Student" # Always include student name
            }

            if attendance_record: # Only add timestamp if an attendance record was involved
                if current_scan_status == "Checked In" and attendance_record.check_in_time:
                    response_data["timestamp"] = attendance_record.check_in_time.isoformat()
                elif current_scan_status == "Checked Out" and attendance_record.check_out_time:
                    response_data["timestamp"] = attendance_record.check_out_time
            
            # If no specific attendance timestamp, use the current time for new registrations/unauthorized scans
            if "timestamp" not in response_data:
                response_data["timestamp"] = now.isoformat()

            return Response(response_data, status=status.HTTP_200_OK if not created else status.HTTP_201_CREATED)

        except Exception as e:
            # If an error occurs during processing, still update scan info for debugging/notification
            latest_rfid_scan_info = {
                'rfid_uid': rfid_uid,
                'status': f"Error: {str(e)}",
                'timestamp': now.isoformat()
            }
            return Response(
                {'message': f'An error occurred: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


def latest_scan_status_api(request):
    """
    API endpoint to get the status of the last scanned RFID card.
    """
    latest_rfid_scan_info
    print(latest_rfid_scan_info)
    return JsonResponse(latest_rfid_scan_info)


# You could also add a view to list all students, if needed
class StudentListView(APIView):
    """
    API endpoint to list all registered students.
    """
    def get(self, request, *args, **kwargs):
        students = Student.objects.all().filter(is_authorized=True)
        serializer = StudentSerializer(students, many=True) # many=True for a list
        return Response(serializer.data, status=status.HTTP_200_OK)


def register_student_api(request):
    # This endpoint handles both initial RFID scan and web UI authorization/update
    if request.META.get('CONTENT_TYPE', '').startswith('multipart/form-data'):
        # This is likely from the web UI form submission (with file upload)
        rfid_uid = request.POST.get('rfid_uid')
        name = request.POST.get('name')
        student_id = request.POST.get('student_id')
        image = request.FILES.get('image') # Get the uploaded file
        is_authorized = request.POST.get('is_authorized', 'false').lower() == 'true'

    else:
        # This is likely from the ESP32 (JSON payload)
        try:
            data = json.loads(request.body)
            rfid_uid = data.get('rfid_uid')
            name = data.get('name')
            student_id = data.get('student_id')
            # Image and is_authorized won't be in ESP32 payload
            image = None
            is_authorized = False # Default for ESP32 scan
        except json.JSONDecodeError:
            return JsonResponse({'message': 'Invalid JSON payload'}, status=400)

    if not rfid_uid:
        return JsonResponse({'message': 'RFID UID is required.'}, status=400)

    try:
        student, created = Student.objects.get_or_create(rfid_uid=rfid_uid)

        if not created:
            # If student already exists, update fields only if provided from web UI
            if name:
                student.name = name
            if student_id:
                student.student_id = student_id
            if image:
                student.image = image
            if is_authorized: # Only set to true if explicitly requested
                student.is_authorized = True
            student.save()
            message = "Student updated successfully."
        else:
            # New student created (likely from ESP32 scan)
            # If created by web UI, update fields
            if name:
                student.name = name
            if student_id:
                student.student_id = student_id
            if image:
                student.image = image
            if is_authorized:
                student.is_authorized = True
            student.save()
            message = "Student registered successfully."

        return JsonResponse({'message': message, 'rfid_uid': rfid_uid}, status=200)

    except Exception as e:
        return JsonResponse({'message': f'An error occurred: {str(e)}'}, status=500)


def remove_student_api(request):
    global latest_rfid_scan_info # Declare global here

    try:
        data = json.loads(request.body)
        rfid_uid = data.get('rfid_uid')

        if not rfid_uid:
            return JsonResponse({'message': 'RFID UID is required.'}, status=400)

        student = Student.objects.get(rfid_uid=rfid_uid)
        student.delete()

        # Clear the latest_rfid_scan_info after successful removal
        latest_rfid_scan_info = {
            'rfid_uid': None,
            'status': None,
            'timestamp': None
        }

        return JsonResponse({'message': 'Student removed successfully.'}, status=200)
    except Student.DoesNotExist:
        return JsonResponse({'message': 'Student not found.'}, status=404)
    except Exception as e:
        return JsonResponse({'message': f'An error occurred: {str(e)}'}, status=500)


class UnauthorizedStudentsListAPIView(APIView):
    def get(self, request, *args, **kwargs):
        unauthorized_students = Student.objects.filter(is_authorized=False).order_by('registered_at')
        data = []
        for student in unauthorized_students:
            data.append({
                'rfid_uid': student.rfid_uid,
                'name': student.name or '', # Ensure string for JS
                'student_id': student.student_id or '', # Ensure string for JS
                'image_url': student.image.url if student.image else '', # Get URL if image exists
                'registered_at': student.registered_at.isoformat() if student.registered_at else '' # ISO format for JS parsing
            })
        return Response(data, status=status.HTTP_200_OK)
    

class UpdateStudentAPIView(APIView):
    def post(self, request, *args, **kwargs):
        rfid_uid = request.data.get('rfid_uid')
        name = request.data.get('name')
        student_id = request.data.get("student_id")
        image = request.FILES.get('image')

        if not rfid_uid or not name or not student_id:
            return Response({"message": "RFID UID, Student Id and Name are required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            student = get_object_or_404(Student, rfid_uid=rfid_uid)
            student.name = name
            student.student_id = student_id
            if image:
                student.image = image
            student.save()
            return Response({"message": "Student updated successfully."}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"message": f"Error updating student: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class DeleteStudentAPIView(APIView):
    def post(self, request, *args, **kwargs):
        rfid_uid = request.data.get('rfid_uid')

        if not rfid_uid:
            return Response({"message": "RFID UID is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            student = get_object_or_404(Student, rfid_uid=rfid_uid)
            student.delete()
            return Response({"message": "Student deleted successfully."}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"message": f"Error deleting student: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

from datetime import timedelta 
class DailyAttendanceSummaryAPIView(APIView):
    """
    API endpoint to get daily check-in and check-out counts for the attendance chart.
    """
    def get(self, request, *args, **kwargs):
        # Define the date range for the last 7 days
        today = (timezone.now() - timedelta(days=-1)).date()
        start_date = today - timedelta(days=6) # Get data for today and the past 6 days

        # Fetch all attendance records within the date range
        # Order by date to ensure proper processing
        all_records_in_range = Attendance.objects.filter(
            date__range=[start_date, today]
        ).order_by('date')

        # Aggregate data in Python
        daily_summary = {} # {date_obj: {'checked_in': count, 'checked_out': count}}

        for record in all_records_in_range:
            record_date = record.date
            if record_date not in daily_summary:
                daily_summary[record_date] = {'checked_in': 0, 'checked_out': 0}
            
            if record.check_in_time:
                daily_summary[record_date]['checked_in'] += 1
            if record.check_out_time:
                daily_summary[record_date]['checked_out'] += 1
        
        # Ensure all days in the range are present, even if no attendance
        # and sort them for the chart
        dates_in_range = [start_date + timedelta(days=i) for i in range(7)]
        dates_in_range.sort() # Ensure ascending order

        dates = []
        checked_in_data = []
        checked_out_data = []

        for d in dates_in_range:
            dates.append(d.strftime('%a, %b %d')) # Format date for x-axis
            summary = daily_summary.get(d, {'checked_in': 0, 'checked_out': 0})
            checked_in_data.append(summary['checked_in'])
            checked_out_data.append(summary['checked_out'])

        return Response({
            'categories': dates,
            'series': [
                {
                    'name': 'Checked In',
                    'data': checked_in_data
                },
                {
                    'name': 'Checked Out',
                    'data': checked_out_data
                }
            ]
        }, status=status.HTTP_200_OK)
    

class AttendanceByDateAPIView(APIView):
    """
    API endpoint to get checked-in attendance records for a specific date.
    """
    def get(self, request, *args, **kwargs):
        date_str = request.query_params.get('date') # Get date from query parameter
        
        if date_str:
            try:
                # Parse the date string (e.g., 'YYYY-MM-DD')
                selected_date = date.fromisoformat(date_str)
            except ValueError:
                return Response({"message": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        else:
            selected_date = timezone.now().date() # Default to today if no date is provided

        # Filter for students who checked in on the selected date
        # The 'check_out_time__isnull=True' filter is removed here
        # because the "Checked-In Students by Date" table should show
        # all students who checked in on that day, regardless of whether they checked out.
        attendance_records = Attendance.objects.filter(
            date=selected_date,
            check_in_time__isnull=False
        ).select_related('student').order_by('check_in_time')
        
        data = []
        for record in attendance_records:
            data.append({
                'rfid_uid': record.student.rfid_uid,
                'student_name': record.student.name or 'Unnamed Student',
                'student_id': record.student.student_id or 'N/A',
                'image_url': record.student.image.url if record.student.image else '',
                'check_in_time': record.check_in_time.isoformat() if record.check_in_time else 'N/A',
                'check_out_time': record.check_out_time.isoformat() if record.check_out_time else 'N/A', # Include for completeness, even if not displayed
                'date': record.date.isoformat() # Ensure date is returned
            })
        return Response(data, status=status.HTTP_200_OK)
    

class AttendanceCheckOutByDateAPIView(APIView):
    """
    API endpoint to get checked-in attendance records for a specific date.
    """
    def get(self, request, *args, **kwargs):
        date_str = request.query_params.get('date') # Get date from query parameter
        
        if date_str:
            try:
                # Parse the date string (e.g., 'YYYY-MM-DD')
                selected_date = date.fromisoformat(date_str)
            except ValueError:
                return Response({"message": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        else:
            selected_date = timezone.now().date() # Default to today if no date is provided

        # Filter for students who checked in on the selected date
        # The 'check_out_time__isnull=True' filter is removed here
        # because the "Checked-In Students by Date" table should show
        # all students who checked in on that day, regardless of whether they checked out.
        attendance_records = Attendance.objects.filter(
            date=selected_date,
            check_out_time__isnull=False
        ).select_related('student').order_by('check_out_time')
        
        data = []
        for record in attendance_records:
            data.append({
                'rfid_uid': record.student.rfid_uid,
                'student_name': record.student.name or 'Unnamed Student',
                'student_id': record.student.student_id or 'N/A',
                'image_url': record.student.image.url if record.student.image else '',
                'check_in_time': record.check_in_time.isoformat() if record.check_in_time else 'N/A',
                'check_out_time': record.check_out_time.isoformat() if record.check_out_time else 'N/A', # Include for completeness, even if not displayed
                'date': record.date.isoformat() # Ensure date is returned
            })
        return Response(data, status=status.HTTP_200_OK)
    

class LoginAPIView(APIView):
    """
    API endpoint for student login using RFID UID.
    Verifies if the student exists and is authorized.
    """
    def post(self, request, *args, **kwargs):
        username = request.data.get('username') # Changed from rfid_uid to username
        password = request.data.get('password')

        if not username or not password:
            return Response(
                {"message": "Username and password are required for login."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = authenticate(request, username=username, password=password)

            if user is not None:
                if user.is_staff:
                    login(request, user)
                    return Response(
                        {
                            "message": f"Login successful for {user.username}.",
                            "username": user.username,
                            "is_staff": True,
                            "redirect_url": "/" # Redirect to your dashboard page
                        },
                        status=status.HTTP_200_OK
                    )
                else:
                    return Response(
                        {
                            "message": "Access denied. Only staff users can log in.",
                            "username": user.username,
                            "is_staff": False
                        },
                        status=status.HTTP_403_FORBIDDEN # 403 Forbidden for non-staff users
                    )
            else:
                return Response(
                    {"message": "Invalid username or password."},
                    status=status.HTTP_401_UNAUTHORIZED # 401 Unauthorized for failed authentication
                )
        except Exception as e:
            return Response(
                {"message": f"An error occurred during login: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

@method_decorator(csrf_protect, name='dispatch') # Apply csrf_protect to the dispatch method
class LogoutAPIView(APIView):
    """
    API endpoint for logging out a user.
    Requires CSRF token for POST requests.
    """
    def post(self, request, *args, **kwargs):
        try:
            logout(request) # Log the user out
            return Response(
                {"message": "Logged out successfully.", "redirect_url": "/login-view/"}, # Redirect to login page
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"message": f"An error occurred during logout: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
