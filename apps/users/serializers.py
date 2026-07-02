from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Student, Teacher, Coordinator, Parent, Principal

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'role_display', 'phone_number', 'date_of_birth',
            'address', 'city', 'state', 'postal_code', 'profile_image',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class StudentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    parent_name = serializers.CharField(source='parent.user.get_full_name', read_only=True)

    class Meta:
        model = Student
        fields = ['user', 'roll_number', 'class_section', 'enrollment_date', 'parent', 'parent_name']
        read_only_fields = ['user']


class TeacherSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Teacher
        fields = ['user', 'employee_id', 'subject', 'department', 'qualification', 'experience_years', 'joining_date']
        read_only_fields = ['user']


class CoordinatorSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    coordinator_type_display = serializers.CharField(source='get_coordinator_type_display', read_only=True)

    class Meta:
        model = Coordinator
        fields = ['user', 'employee_id', 'coordinator_type', 'coordinator_type_display', 'department', 'responsibility', 'joining_date']
        read_only_fields = ['user']


class ParentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    relationship_display = serializers.CharField(source='get_relationship_to_student_display', read_only=True)

    class Meta:
        model = Parent
        fields = ['user', 'relationship_to_student', 'relationship_display', 'occupation', 'emergency_contact']
        read_only_fields = ['user']


class PrincipalSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Principal
        fields = ['user', 'employee_id', 'qualification', 'experience_years', 'joining_date', 'school_name']
        read_only_fields = ['user']
