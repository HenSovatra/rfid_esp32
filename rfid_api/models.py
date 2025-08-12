from django.db import models
from django.utils import timezone

class Student(models.Model):
    
    rfid_uid = models.CharField(max_length=20, unique=True, help_text="Unique RFID card identifier (hex string)")
    name = models.CharField(max_length=100, blank=True, null=True, help_text="Name of the student")
    student_id = models.CharField(max_length=50, unique=True, blank=True, null=True, help_text="Student ID number")
    image = models.ImageField(upload_to='student_images/', blank=True, null=True, help_text="Profile image of the student")
    is_authorized = models.BooleanField(default=False, help_text="Indicates if the student is authorized for access")
    
    registered_at = models.DateTimeField(auto_now_add=True, help_text="Timestamp of registration")
    def __str__(self):
        return f"{self.name or 'Unnamed Student'} (UID: {self.rfid_uid})"

    class Meta:
        verbose_name = "Student"
        verbose_name_plural = "Students"
        ordering = ['registered_at'] 


class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(default=timezone.now)
    check_in_time = models.DateTimeField(null=True, blank=True)
    check_out_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        # Ensures a student can only have one attendance record per specific date
        unique_together = ('student', 'date')
        ordering = ['date', 'check_in_time']
        verbose_name = "Attendance Record"
        verbose_name_plural = "Attendance Records"

    def __str__(self):
        check_in_str = self.check_in_time.strftime('%H:%M') if self.check_in_time else 'N/A'
        check_out_str = self.check_out_time.strftime('%H:%M') if self.check_out_time else 'N/A'
        return f"{self.student.name} ({self.student.rfid_uid}) - {self.date} (In: {check_in_str}, Out: {check_out_str})"
