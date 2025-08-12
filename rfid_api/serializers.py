
from rest_framework import serializers
from .models import Student

class StudentSerializer(serializers.ModelSerializer):
    """
    Serializer for the Student model.
    Converts Student model instances to JSON and vice-versa.
    """
    class Meta:
        model = Student
        fields = ['id', 'rfid_uid','image', 'name', 'student_id', 'registered_at']
        read_only_fields = ['registered_at'] # registered_at is set automatically
