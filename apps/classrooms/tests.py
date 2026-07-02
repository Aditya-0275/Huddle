from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.users.models import Student, Teacher
from apps.classrooms.models import (
    Classroom, Enrollment, JoinRequest, LiveDoubt,
    DoubtUpvote, DeAnonymizationLog, Exam, Mark, Notice
)

User = get_user_model()


class ClassloopMVPTests(TestCase):
    def setUp(self):
        # Create users
        self.teacher_user = User.objects.create_user(
            username='teacher1',
            email='teacher1@school.com',
            password='Password123',
            role='teacher',
            first_name='John',
            last_name='Doe'
        )
        self.teacher = Teacher.objects.create(
            user=self.teacher_user,
            employee_id='T001',
            subject='Maths',
            joining_date='2024-01-01'
        )

        self.student_user1 = User.objects.create_user(
            username='student1',
            email='student1@school.com',
            password='Password123',
            role='student',
            first_name='Alice',
            last_name='Smith'
        )
        self.student1 = Student.objects.create(
            user=self.student_user1,
            roll_number='S001',
            class_section='10-A',
            enrollment_date='2024-01-01'
        )

        self.student_user2 = User.objects.create_user(
            username='student2',
            email='student2@school.com',
            password='Password123',
            role='student',
            first_name='Bob',
            last_name='Jones'
        )
        self.student2 = Student.objects.create(
            user=self.student_user2,
            roll_number='S002',
            class_section='10-A',
            enrollment_date='2024-01-01'
        )

        # Clients for request testing
        self.teacher_client = Client()
        self.teacher_client.login(username='teacher1', password='Password123')

        self.student_client1 = Client()
        self.student_client1.login(username='student1', password='Password123')

        self.student_client2 = Client()
        self.student_client2.login(username='student2', password='Password123')

    def test_classroom_creation(self):
        """Verify classrooms generate unique 6-character alphanumeric codes."""
        classroom = Classroom.objects.create(
            name="Physics 10-A",
            description="Introduction to Mechanics",
            teacher=self.teacher
        )
        self.assertIsNotNone(classroom.code)
        self.assertEqual(len(classroom.code), 6)
        self.assertTrue(classroom.code.isalnum())

    def test_join_request_flow(self):
        """Verify join request submission and teacher approval enrollment flow."""
        classroom = Classroom.objects.create(
            name="Chemistry 10-A",
            teacher=self.teacher
        )

        # Student sends join request
        response = self.student_client1.post(
            reverse('classrooms:join_classroom'),
            {'code': classroom.code}
        )
        self.assertEqual(response.status_code, 302)  # redirects

        # Check request in DB
        join_req = JoinRequest.objects.get(classroom=classroom, student=self.student1)
        self.assertEqual(join_req.status, 'pending')

        # Teacher approves request
        response = self.teacher_client.get(
            reverse('classrooms:handle_join_request', args=[join_req.id, 'approve'])
        )
        self.assertEqual(response.status_code, 302)

        # Verify enrollment
        self.assertTrue(Enrollment.objects.filter(classroom=classroom, student=self.student1).exists())
        join_req.refresh_from_db()
        self.assertEqual(join_req.status, 'approved')

    def test_live_doubt_upvoting_and_addressing(self):
        """Verify doubt upvoting uniqueness and status transitions."""
        classroom = Classroom.objects.create(name="Biology 10-A", teacher=self.teacher)
        Enrollment.objects.create(classroom=classroom, student=self.student1)
        Enrollment.objects.create(classroom=classroom, student=self.student2)

        # Student 1 raises a doubt
        doubt = LiveDoubt.objects.create(
            classroom=classroom,
            student=self.student1,
            content="What is photosynthesis?",
            is_anonymous=True
        )

        # Student 2 upvotes the doubt
        self.student_client2.post(reverse('classrooms:upvote_doubt_hx', args=[doubt.id]))
        self.assertEqual(DoubtUpvote.objects.filter(doubt=doubt).count(), 1)

        # Student 2 tries to upvote again (should be ignored due to DB unique constraints)
        self.student_client2.post(reverse('classrooms:upvote_doubt_hx', args=[doubt.id]))
        self.assertEqual(DoubtUpvote.objects.filter(doubt=doubt).count(), 1)

        # Teacher marks doubt as Addressed
        self.teacher_client.post(
            reverse('classrooms:update_doubt_status_hx', args=[doubt.id, 'addressed'])
        )
        doubt.refresh_from_db()
        self.assertEqual(doubt.status, 'addressed')

        # Student marks doubt as Resolved
        self.student_client1.post(
            reverse('classrooms:update_doubt_status_hx', args=[doubt.id, 'resolved'])
        )
        doubt.refresh_from_db()
        self.assertEqual(doubt.status, 'resolved')

    def test_deanonymization_auditing(self):
        """Verify de-anonymization logs are populated when teacher unmasks identity."""
        classroom = Classroom.objects.create(name="Maths 10-A", teacher=self.teacher)
        Enrollment.objects.create(classroom=classroom, student=self.student1)

        doubt = LiveDoubt.objects.create(
            classroom=classroom,
            student=self.student1,
            content="Test anonymous doubt content",
            is_anonymous=True
        )

        # Teacher de-anonymizes
        response = self.teacher_client.post(
            reverse('classrooms:de_anonymize_doubt_hx', args=[doubt.id]),
            {'reason': 'Spam check'}
        )
        self.assertEqual(response.status_code, 200)

        # Audit check
        self.assertTrue(DeAnonymizationLog.objects.filter(doubt=doubt, teacher=self.teacher).exists())
        log = DeAnonymizationLog.objects.get(doubt=doubt)
        self.assertEqual(log.reason, 'Spam check')

        doubt.refresh_from_db()
        self.assertFalse(doubt.is_anonymous)  # No longer anonymous

    def test_ai_pre_moderation_flagging(self):
        """Verify AI pre-filter holds/flags vulgar doubts."""
        classroom = Classroom.objects.create(name="Maths 10-A", teacher=self.teacher)
        Enrollment.objects.create(classroom=classroom, student=self.student1)

        # Student submits doubt containing flagged keyword
        self.student_client1.post(
            reverse('classrooms:submit_doubt_hx', args=[classroom.id]),
            {'content': 'This is offensive and abusive content', 'is_anonymous': 'on'}
        )

        doubt = LiveDoubt.objects.get(classroom=classroom)
        self.assertTrue(doubt.is_flagged)
        self.assertIn("Flagged by AI", doubt.flagged_reason)

    def test_private_marks_visibility(self):
        """Verify student can only access their own private marks."""
        classroom = Classroom.objects.create(name="History 10-A", teacher=self.teacher)
        Enrollment.objects.create(classroom=classroom, student=self.student1)
        Enrollment.objects.create(classroom=classroom, student=self.student2)

        exam = Exam.objects.create(
            classroom=classroom,
            title="French Revolution Test",
            date="2024-02-15",
            total_marks=20
        )

        # Teacher record marks
        mark1 = Mark.objects.create(exam=exam, student=self.student1, obtained_marks=18.5)
        mark2 = Mark.objects.create(exam=exam, student=self.student2, obtained_marks=14.0)

        # Student 1 fetches details page
        response = self.student_client1.get(reverse('classrooms:classroom_detail', args=[classroom.id]))
        self.assertEqual(response.status_code, 200)
        
        # Verify student1 can see their own mark but not student2's mark
        self.assertContains(response, "18.5")
        self.assertNotContains(response, "14.0")
