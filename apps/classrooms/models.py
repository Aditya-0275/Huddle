import random
import string
from django.db import models
from django.conf import settings
from django.utils import timezone


class Classroom(models.Model):
    """
    Represents a classroom created by a Teacher.
    """
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=6, unique=True, db_index=True)
    description = models.TextField(blank=True)
    teacher = models.ForeignKey('users.Teacher', on_delete=models.CASCADE, related_name='classrooms')
    students = models.ManyToManyField('users.Student', through='Enrollment', related_name='enrolled_classrooms')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.code})"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = self.generate_unique_code()
        super().save(*args, **kwargs)

    @classmethod
    def generate_unique_code(cls):
        while True:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            if not cls.objects.filter(code=code).exists():
                return code


class Enrollment(models.Model):
    """
    Association table between Student and Classroom.
    """
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE)
    student = models.ForeignKey('users.Student', on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('classroom', 'student')

    def __str__(self):
        return f"{self.student.user.get_full_name()} in {self.classroom.name}"


class JoinRequest(models.Model):
    """
    Handles join requests submitted by students to a classroom.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='join_requests')
    student = models.ForeignKey('users.Student', on_delete=models.CASCADE, related_name='classroom_join_requests')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('classroom', 'student')

    def __str__(self):
        return f"{self.student.user.get_full_name()} -> {self.classroom.name} ({self.status})"


class ClassroomMaterial(models.Model):
    """
    Pre-class notes/materials posted by a teacher.
    """
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='materials')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='materials/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.classroom.name}"


class LiveDoubt(models.Model):
    """
    Anonymous doubts raised during class session.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('addressed', 'Addressed'),
        ('resolved', 'Resolved'),
        ('explain_again', 'Explain Again'),
    ]
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='doubts')
    student = models.ForeignKey('users.Student', on_delete=models.CASCADE, related_name='live_doubts')
    content = models.CharField(max_length=280)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_anonymous = models.BooleanField(default=True)
    is_flagged = models.BooleanField(default=False)
    flagged_reason = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']  # Oldest doubts first in the queue

    def __str__(self):
        anon_str = "Anonymous" if self.is_anonymous else self.student.user.get_full_name()
        return f"Doubt by {anon_str} in {self.classroom.name} (Status: {self.status})"


class DoubtUpvote(models.Model):
    """
    Allows students to upvote doubts anonymously.
    """
    doubt = models.ForeignKey(LiveDoubt, on_delete=models.CASCADE, related_name='upvotes')
    student = models.ForeignKey('users.Student', on_delete=models.CASCADE, related_name='doubt_upvotes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('doubt', 'student')


class DeAnonymizationLog(models.Model):
    """
    Audit log created when a teacher de-anonymizes a doubt.
    """
    doubt = models.ForeignKey(LiveDoubt, on_delete=models.CASCADE, related_name='de_anonymizations')
    teacher = models.ForeignKey('users.Teacher', on_delete=models.CASCADE)
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"De-anonymized Doubt #{self.doubt.id} by {self.teacher.user.get_full_name()}"


class Assignment(models.Model):
    """
    Homework assignment created by a teacher.
    """
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='assignments')
    title = models.CharField(max_length=200)
    description = models.TextField()
    file = models.FileField(upload_to='assignments/', blank=True, null=True)
    deadline = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.classroom.name}"


class Submission(models.Model):
    """
    Student homework submission.
    """
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('late', 'Late'),
    ]
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey('users.Student', on_delete=models.CASCADE, related_name='submissions')
    text_submission = models.TextField(blank=True, null=True)
    file_submission = models.FileField(upload_to='submissions/', blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted')

    class Meta:
        unique_together = ('assignment', 'student')
        ordering = ['-submitted_at']

    def __str__(self):
        return f"Submission by {self.student.user.get_full_name()} for {self.assignment.title}"

    def save(self, *args, **kwargs):
        # Set submission status based on deadline
        if self.submitted_at and self.assignment:
            if self.submitted_at > self.assignment.deadline:
                self.status = 'late'
            else:
                self.status = 'submitted'
        super().save(*args, **kwargs)


class AssignmentDoubt(models.Model):
    """
    Non-anonymous doubts linked to a homework assignment.
    """
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='assignment_doubts')
    student = models.ForeignKey('users.Student', on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Homework doubt by {self.student.user.get_full_name()} on {self.assignment.title}"


class Notice(models.Model):
    """
    Notices/Announcements on noticeboard.
    """
    CATEGORY_CHOICES = [
        ('exam', 'Exam'),
        ('assignment', 'Assignment'),
        ('circular', 'Circular'),
        ('syllabus', 'Syllabus'),
        ('other', 'Other'),
    ]
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='notices')
    title = models.CharField(max_length=200)
    content = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    is_urgent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_category_display()}] {self.title}"


class Exam(models.Model):
    """
    Exam created by a teacher.
    """
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='exams')
    title = models.CharField(max_length=200)
    date = models.DateField()
    total_marks = models.IntegerField()
    answer_key = models.FileField(upload_to='answer_keys/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.title} ({self.total_marks} marks) - {self.classroom.name}"


class Mark(models.Model):
    """
    Marks obtained by a student in an exam.
    Only accessible privately by the student or the teacher.
    """
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='marks')
    student = models.ForeignKey('users.Student', on_delete=models.CASCADE, related_name='marks')
    obtained_marks = models.DecimalField(max_digits=5, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('exam', 'student')

    def __str__(self):
        return f"{self.student.user.get_full_name()}: {self.obtained_marks}/{self.exam.total_marks} in {self.exam.title}"
