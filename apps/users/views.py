from django.contrib.auth import authenticate, logout, login, get_user_model
from django.shortcuts import redirect, render
from django.views.generic import TemplateView
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .serializers import (
    UserSerializer, StudentSerializer, TeacherSerializer,
    CoordinatorSerializer, ParentSerializer, PrincipalSerializer
)
from .models import Student, Teacher, Coordinator, Parent, Principal

User = get_user_model()


def build_home_payload(user):
    """Create role-based dashboard data for both the API and the web page."""
    response_data = {
        'message': f'Welcome to Huddle, {user.get_full_name() or user.username}!',
        'user': UserSerializer(user).data,
        'role': user.role,
        'role_display': user.get_role_display(),
    }

    if user.role == 'student':
        try:
            student = Student.objects.get(user=user)
            response_data['student_data'] = StudentSerializer(student).data
            response_data['dashboard_message'] = 'Welcome back! Check your classes and assignments.'
        except Student.DoesNotExist:
            pass

    elif user.role == 'teacher':
        try:
            teacher = Teacher.objects.get(user=user)
            response_data['teacher_data'] = TeacherSerializer(teacher).data
            response_data['dashboard_message'] = 'Welcome! Manage your classes and create assignments.'
        except Teacher.DoesNotExist:
            pass

    elif user.role == 'coordinator':
        try:
            coordinator = Coordinator.objects.get(user=user)
            response_data['coordinator_data'] = CoordinatorSerializer(coordinator).data
            response_data['dashboard_message'] = f'Welcome {coordinator.get_coordinator_type_display()}! Oversee your responsibilities.'
        except Coordinator.DoesNotExist:
            pass

    elif user.role == 'parent':
        try:
            parent = Parent.objects.get(user=user)
            response_data['parent_data'] = ParentSerializer(parent).data
            students = Student.objects.filter(parent=parent)
            response_data['student_children'] = StudentSerializer(students, many=True).data
            response_data['dashboard_message'] = f'Welcome! Track your {students.count()} child/children\'s progress.'
        except Parent.DoesNotExist:
            pass

    elif user.role == 'principal':
        try:
            principal = Principal.objects.get(user=user)
            response_data['principal_data'] = PrincipalSerializer(principal).data
            response_data['dashboard_message'] = 'Welcome Principal! Manage the entire school.'
            response_data['statistics'] = {
                'total_students': Student.objects.count(),
                'total_teachers': Teacher.objects.count(),
                'total_coordinators': Coordinator.objects.count(),
                'total_parents': Parent.objects.count(),
            }
        except Principal.DoesNotExist:
            pass

    return response_data


class HomeView(TemplateView):
    template_name = 'users/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if not self.request.user.is_authenticated:
            context['is_authenticated'] = False
            context['message'] = 'Please log in to access your school dashboard.'
            return context

        context['is_authenticated'] = True
        context.update(build_home_payload(self.request.user))
        return context


def register_page(request):
    if request.user.is_authenticated:
        return redirect('users:home')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email', '')
        role = request.POST.get('role', 'student')

        if not username or not password:
            return render(request, 'users/register.html', {'message': 'Username and password are required.'})

        if User.objects.filter(username=username).exists():
            return render(request, 'users/register.html', {'message': 'That username is already taken.'})

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=request.POST.get('first_name', ''),
            last_name=request.POST.get('last_name', ''),
            role=role,
        )

        if role == 'student':
            Student.objects.create(user=user, roll_number=f'STU{user.id:03d}', class_section='N/A', enrollment_date='2024-01-01')
        elif role == 'teacher':
            Teacher.objects.create(user=user, employee_id=f'TCH{user.id:03d}', subject='General', department='Academic', qualification='N/A', experience_years=0, joining_date='2024-01-01')
        elif role == 'coordinator':
            Coordinator.objects.create(user=user, employee_id=f'CRD{user.id:03d}', coordinator_type='academic', department='Academic', responsibility='General coordination', joining_date='2024-01-01')
        elif role == 'parent':
            Parent.objects.create(user=user, relationship_to_student='father', occupation='N/A', emergency_contact='')
        elif role == 'principal':
            Principal.objects.create(user=user, employee_id=f'PRN{user.id:03d}', qualification='N/A', experience_years=0, joining_date='2024-01-01', school_name='Huddle School')

        login(request, user)
        return redirect('users:home')

    return render(request, 'users/register.html')


def login_page(request):
    if request.user.is_authenticated:
        return redirect('users:home')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('users:home')
        return render(request, 'users/login.html', {'message': 'Invalid username or password.'})

    return render(request, 'users/login.html')


def logout_user(request):
    logout(request)
    return redirect('users:login_page')


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def home_api(request):
    """Home API endpoint that returns user-specific dashboard data."""
    return Response(build_home_payload(request.user), status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    """Register a new user and create role-specific profile data."""
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email', '')
    role = request.data.get('role', 'student')

    if not username or not password:
        return Response({'error': 'username and password are required.'}, status=status.HTTP_400_BAD_REQUEST)

    if User.objects.filter(username=username).exists():
        return Response({'error': 'A user with that username already exists.'}, status=status.HTTP_400_BAD_REQUEST)

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=request.data.get('first_name', ''),
        last_name=request.data.get('last_name', ''),
        role=role,
    )

    # Create role-specific profile
    if role == 'student':
        Student.objects.create(
            user=user,
            roll_number=request.data.get('roll_number', f'STU{user.id:03d}'),
            class_section=request.data.get('class_section', 'N/A'),
            enrollment_date=request.data.get('enrollment_date', '2024-01-01'),
        )
    elif role == 'teacher':
        Teacher.objects.create(
            user=user,
            employee_id=request.data.get('employee_id', f'TCH{user.id:03d}'),
            subject=request.data.get('subject', 'General'),
            department=request.data.get('department', 'Academic'),
            qualification=request.data.get('qualification', 'N/A'),
            experience_years=request.data.get('experience_years', 0),
            joining_date=request.data.get('joining_date', '2024-01-01'),
        )
    elif role == 'coordinator':
        Coordinator.objects.create(
            user=user,
            employee_id=request.data.get('employee_id', f'CRD{user.id:03d}'),
            coordinator_type=request.data.get('coordinator_type', 'academic'),
            department=request.data.get('department', 'Academic'),
            responsibility=request.data.get('responsibility', 'General coordination'),
            joining_date=request.data.get('joining_date', '2024-01-01'),
        )
    elif role == 'parent':
        Parent.objects.create(
            user=user,
            relationship_to_student=request.data.get('relationship_to_student', 'father'),
            occupation=request.data.get('occupation', 'N/A'),
            emergency_contact=request.data.get('emergency_contact', ''),
        )
    elif role == 'principal':
        Principal.objects.create(
            user=user,
            employee_id=request.data.get('employee_id', f'PRN{user.id:03d}'),
            qualification=request.data.get('qualification', 'N/A'),
            experience_years=request.data.get('experience_years', 0),
            joining_date=request.data.get('joining_date', '2024-01-01'),
            school_name=request.data.get('school_name', 'Huddle School'),
        )

    login(request, user)
    return Response({'success': True, 'message': 'User registered successfully.', 'user': UserSerializer(user).data}, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    """Log in a user using username and password."""
    username = request.data.get('username')
    password = request.data.get('password')

    if not username or not password:
        return Response({'error': 'username and password are required.'}, status=status.HTTP_400_BAD_REQUEST)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response({'error': 'Invalid username or password.'}, status=status.HTTP_401_UNAUTHORIZED)

    login(request, user)
    return Response({'success': True, 'message': 'Login successful.', 'user': UserSerializer(user).data}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def app_info(request):
    """Returns general information about the Huddle app."""
    return Response({
        'name': 'Huddle',
        'description': 'A comprehensive school management system for Students, Teachers, Coordinators, Parents, and Principals',
        'version': '1.0.0',
        'api_endpoints': {
            'home': '/api/home/',
            'user_profile': '/api/user-profile/',
            'register': '/api/register/',
            'login': '/api/login/',
        },
        'supported_roles': [
            'Student',
            'Teacher',
            'Coordinator',
            'Parent',
            'Principal',
        ]
    }, status=status.HTTP_200_OK)


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def user_profile(request):
    """
    Get or update the current user's profile information
    """
    user = request.user

    if request.method == 'GET':
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)

    elif request.method == 'PUT':
        serializer = UserSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)