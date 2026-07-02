from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

User = get_user_model()


class AuthFlowTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_student_user(self):
        response = self.client.post(
            reverse('users:register'),
            {
                'username': 'student1',
                'email': 'student1@example.com',
                'password': 'StrongPass123',
                'first_name': 'Jane',
                'last_name': 'Doe',
                'role': 'student',
                'roll_number': 'STU001',
                'class_section': '10-A',
                'enrollment_date': '2024-01-15',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(User.objects.filter(username='student1').exists())
        self.assertEqual(User.objects.get(username='student1').role, 'student')

    def test_login_existing_user(self):
        User.objects.create_user(
            username='teacher1',
            email='teacher1@example.com',
            password='StrongPass123',
            role='teacher',
            first_name='John',
            last_name='Smith',
        )

        response = self.client.post(
            reverse('users:login'),
            {
                'username': 'teacher1',
                'password': 'StrongPass123',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['user']['username'], 'teacher1')
