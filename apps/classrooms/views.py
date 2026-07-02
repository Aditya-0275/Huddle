from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q
from django.views.decorators.http import require_POST
from apps.users.models import Student, Teacher, Parent
from .models import (
    Classroom, Enrollment, JoinRequest, ClassroomMaterial,
    LiveDoubt, DoubtUpvote, DeAnonymizationLog, Assignment,
    Submission, AssignmentDoubt, Notice, Exam, Mark
)


def mock_ai_moderation_check(text):
    """
    Simulates AI pre-moderation. Flags doubts containing offensive keywords.
    """
    prohibited_keywords = ['abusive', 'offensive', 'vulgar', 'spam', 'hack', 'stupid', 'cheat', 'crap']
    lower_text = text.lower()
    for word in prohibited_keywords:
        if word in lower_text:
            return True, f"Flagged by AI: Contains potentially inappropriate language '{word}'."
    return False, None


@login_required
def classroom_list(request):
    """
    Lists classrooms based on user role and handles classroom creation (Teacher)
    and classroom joining (Student).
    """
    user = request.user
    
    if user.role == 'parent':
        return redirect('classrooms:parent_dashboard')

    if user.role == 'teacher':
        try:
            teacher = Teacher.objects.get(user=user)
            classrooms = Classroom.objects.filter(teacher=teacher)
            pending_requests_count = JoinRequest.objects.filter(classroom__teacher=teacher, status='pending').count()
        except Teacher.DoesNotExist:
            classrooms = []
            pending_requests_count = 0
            messages.error(request, "Teacher profile not found.")
            
        return render(request, 'classrooms/classroom_list.html', {
            'classrooms': classrooms,
            'pending_requests_count': pending_requests_count,
        })
        
    elif user.role == 'student':
        try:
            student = Student.objects.get(user=user)
            classrooms = student.enrolled_classrooms.all()
            pending_requests = JoinRequest.objects.filter(student=student, status='pending')
        except Student.DoesNotExist:
            classrooms = []
            pending_requests = []
            messages.error(request, "Student profile not found.")
            
        return render(request, 'classrooms/classroom_list.html', {
            'classrooms': classrooms,
            'pending_requests': pending_requests,
        })
        
    else:
        # Fallback for principal/coordinators
        classrooms = Classroom.objects.all()
        return render(request, 'classrooms/classroom_list.html', {
            'classrooms': classrooms,
        })


@login_required
@require_POST
def create_classroom(request):
    """
    Allows teachers to create a new classroom.
    """
    if request.user.role != 'teacher':
        return HttpResponseForbidden("Only teachers can create classrooms.")
        
    teacher = get_object_or_404(Teacher, user=request.user)
    name = request.POST.get('name')
    description = request.POST.get('description', '')
    
    if not name:
        messages.error(request, "Classroom name is required.")
        return redirect('classrooms:classroom_list')
        
    classroom = Classroom.objects.create(
        name=name,
        description=description,
        teacher=teacher
    )
    messages.success(request, f"Classroom '{classroom.name}' created successfully with code: {classroom.code}")
    return redirect('classrooms:classroom_detail', classroom_id=classroom.id)


@login_required
@require_POST
def join_classroom(request):
    """
    Allows students to submit a request to join a classroom using the 6-char code.
    """
    if request.user.role != 'student':
        return HttpResponseForbidden("Only students can join classrooms.")
        
    student = get_object_or_404(Student, user=request.user)
    code = request.POST.get('code', '').strip().upper()
    
    if not code:
        messages.error(request, "Classroom code is required.")
        return redirect('classrooms:classroom_list')
        
    try:
        classroom = Classroom.objects.get(code=code)
    except Classroom.DoesNotExist:
        messages.error(request, "Invalid classroom code.")
        return redirect('classrooms:classroom_list')
        
    # Check if already enrolled
    if Enrollment.objects.filter(classroom=classroom, student=student).exists():
        messages.warning(request, "You are already enrolled in this classroom.")
        return redirect('classrooms:classroom_list')
        
    # Check if request already pending
    join_req, created = JoinRequest.objects.get_or_create(
        classroom=classroom,
        student=student
    )
    
    if created:
        messages.success(request, f"Join request sent for classroom '{classroom.name}'. Waiting for teacher approval.")
    else:
        if join_req.status == 'approved':
            messages.warning(request, "You are already approved. Please refresh.")
        elif join_req.status == 'rejected':
            join_req.status = 'pending'
            join_req.save()
            messages.success(request, f"Join request re-sent for '{classroom.name}'.")
        else:
            messages.info(request, "Join request is already pending.")
            
    return redirect('classrooms:classroom_list')


@login_required
def classroom_detail(request, classroom_id):
    """
    Detailed classroom page. Layout depends on user role.
    """
    user = request.user
    classroom = get_object_or_404(Classroom, id=classroom_id)
    
    if user.role == 'teacher':
        if classroom.teacher.user != user:
            return HttpResponseForbidden("You are not the teacher of this classroom.")
            
        join_requests = classroom.join_requests.filter(status='pending')
        materials = classroom.materials.all()
        assignments = classroom.assignments.all()
        notices = classroom.notices.all()
        exams = classroom.exams.all()
        deanonymization_logs = DeAnonymizationLog.objects.filter(doubt__classroom=classroom)
        
        return render(request, 'classrooms/classroom_detail_teacher.html', {
            'classroom': classroom,
            'join_requests': join_requests,
            'materials': materials,
            'assignments': assignments,
            'notices': notices,
            'exams': exams,
            'deanonymization_logs': deanonymization_logs,
        })
        
    elif user.role == 'student':
        student = get_object_or_404(Student, user=user)
        
        # Verify enrollment
        if not Enrollment.objects.filter(classroom=classroom, student=student).exists():
            return HttpResponseForbidden("You are not enrolled in this classroom.")
            
        materials = classroom.materials.all()
        assignments = classroom.assignments.all()
        notices = classroom.notices.all()
        
        # Fetch student marks in this classroom
        student_marks = Mark.objects.filter(exam__classroom=classroom, student=student)
        
        # Check student submissions
        submissions = Submission.objects.filter(assignment__classroom=classroom, student=student)
        submission_dict = {sub.assignment_id: sub for sub in submissions}
        
        # Attach submission details directly to assignments
        for assignment in assignments:
            assignment.student_submission = submission_dict.get(assignment.id)
            
        return render(request, 'classrooms/classroom_detail_student.html', {
            'classroom': classroom,
            'materials': materials,
            'assignments': assignments,
            'notices': notices,
            'student_marks': student_marks,
        })
        
    else:
        return HttpResponseForbidden("Access Denied.")


@login_required
def join_requests_list(request, classroom_id):
    """
    Lists pending join requests for a teacher.
    """
    if request.user.role != 'teacher':
        return HttpResponseForbidden("Only teachers can manage join requests.")
        
    classroom = get_object_or_404(Classroom, id=classroom_id, teacher__user=request.user)
    join_requests = classroom.join_requests.filter(status='pending')
    
    return render(request, 'classrooms/join_requests.html', {
        'classroom': classroom,
        'join_requests': join_requests,
    })


@login_required
def handle_join_request(request, request_id, action):
    """
    Approves or rejects a student join request.
    """
    if request.user.role != 'teacher':
        return HttpResponseForbidden("Only teachers can approve/reject join requests.")
        
    join_req = get_object_or_404(JoinRequest, id=request_id, classroom__teacher__user=request.user)
    
    if action == 'approve':
        join_req.status = 'approved'
        join_req.save()
        # Create enrollment
        Enrollment.objects.get_or_create(classroom=join_req.classroom, student=join_req.student)
        messages.success(request, f"Approved {join_req.student.user.get_full_name()} to join class.")
    elif action == 'reject':
        join_req.status = 'rejected'
        join_req.save()
        messages.warning(request, f"Rejected {join_req.student.user.get_full_name()}'s request.")
        
    return redirect('classrooms:classroom_detail', classroom_id=join_req.classroom.id)


@login_required
@require_POST
def create_material(request, classroom_id):
    """
    Allows teacher to post prep/class materials.
    """
    classroom = get_object_or_404(Classroom, id=classroom_id, teacher__user=request.user)
    title = request.POST.get('title')
    description = request.POST.get('description', '')
    file = request.FILES.get('file')
    
    if not title:
        messages.error(request, "Material title is required.")
        return redirect('classrooms:classroom_detail', classroom_id=classroom.id)
        
    ClassroomMaterial.objects.create(
        classroom=classroom,
        title=title,
        description=description,
        file=file
    )
    messages.success(request, f"Material '{title}' posted successfully.")
    return redirect('classrooms:classroom_detail', classroom_id=classroom.id)


@login_required
@require_POST
def create_notice(request, classroom_id):
    """
    Allows teacher to post notices to the noticeboard.
    """
    classroom = get_object_or_404(Classroom, id=classroom_id, teacher__user=request.user)
    title = request.POST.get('title')
    content = request.POST.get('content')
    category = request.POST.get('category', 'other')
    is_urgent = request.POST.get('is_urgent') == 'on'
    
    if not title or not content:
        messages.error(request, "Notice title and content are required.")
        return redirect('classrooms:classroom_detail', classroom_id=classroom.id)
        
    Notice.objects.create(
        classroom=classroom,
        title=title,
        content=content,
        category=category,
        is_urgent=is_urgent
    )
    messages.success(request, f"Notice Board post '{title}' published.")
    return redirect('classrooms:classroom_detail', classroom_id=classroom.id)


@login_required
@require_POST
def create_assignment(request, classroom_id):
    """
    Allows teacher to post assignments.
    """
    classroom = get_object_or_404(Classroom, id=classroom_id, teacher__user=request.user)
    title = request.POST.get('title')
    description = request.POST.get('description')
    deadline_str = request.POST.get('deadline')
    file = request.FILES.get('file')
    
    if not title or not description or not deadline_str:
        messages.error(request, "All fields (title, description, deadline) are required.")
        return redirect('classrooms:classroom_detail', classroom_id=classroom.id)
        
    try:
        deadline = timezone.datetime.fromisoformat(deadline_str)
        # Handle timezone awareness
        if timezone.is_naive(deadline):
            deadline = timezone.make_aware(deadline)
    except ValueError:
        messages.error(request, "Invalid date/time format for deadline.")
        return redirect('classrooms:classroom_detail', classroom_id=classroom.id)
        
    Assignment.objects.create(
        classroom=classroom,
        title=title,
        description=description,
        deadline=deadline,
        file=file
    )
    messages.success(request, f"Assignment '{title}' posted successfully.")
    return redirect('classrooms:classroom_detail', classroom_id=classroom.id)


@login_required
@require_POST
def submit_assignment(request, assignment_id):
    """
    Allows student to submit homework.
    """
    if request.user.role != 'student':
        return HttpResponseForbidden("Only students can submit assignments.")
        
    student = get_object_or_404(Student, user=request.user)
    assignment = get_object_or_404(Assignment, id=assignment_id)
    
    # Check if student is enrolled
    if not Enrollment.objects.filter(classroom=assignment.classroom, student=student).exists():
        return HttpResponseForbidden("You are not enrolled in this classroom.")
        
    text_submission = request.POST.get('text_submission', '')
    file_submission = request.FILES.get('file_submission')
    
    if not text_submission and not file_submission:
        messages.error(request, "Please enter a text response or upload a file.")
        return redirect('classrooms:classroom_detail', classroom_id=assignment.classroom.id)
        
    submission, created = Submission.objects.update_or_create(
        assignment=assignment,
        student=student,
        defaults={
            'text_submission': text_submission,
            'file_submission': file_submission,
            'submitted_at': timezone.now()  # Force update submitted_at
        }
    )
    
    # Force recalculation of late status in save()
    submission.save()
    
    status_msg = "late!" if submission.status == 'late' else "on time."
    messages.success(request, f"Homework submitted successfully! Timestamp: {submission.submitted_at.strftime('%Y-%m-%d %H:%M:%S')} - Status: {status_msg}")
    
    return redirect('classrooms:classroom_detail', classroom_id=assignment.classroom.id)


@login_required
def view_submissions(request, assignment_id):
    """
    Teacher view to inspect all student submissions for an assignment.
    """
    if request.user.role != 'teacher':
        return HttpResponseForbidden("Only teachers can view submissions.")
        
    assignment = get_object_or_404(Assignment, id=assignment_id, classroom__teacher__user=request.user)
    submissions = assignment.submissions.all().select_related('student__user')
    
    # Get all students enrolled in the class to see who hasn't submitted yet
    enrolled_students = assignment.classroom.students.all().select_related('user')
    submitted_student_ids = submissions.values_list('student_id', flat=True)
    unsubmitted_students = enrolled_students.exclude(user_id__in=submitted_student_ids)
    
    return render(request, 'classrooms/submissions_list.html', {
        'assignment': assignment,
        'submissions': submissions,
        'unsubmitted_students': unsubmitted_students,
    })


@login_required
@require_POST
def create_assignment_doubt(request, assignment_id):
    """
    Non-anonymous doubts raised under homework.
    """
    if request.user.role != 'student':
        return HttpResponseForbidden("Only students can raise assignment doubts.")
        
    student = get_object_or_404(Student, user=request.user)
    assignment = get_object_or_404(Assignment, id=assignment_id)
    content = request.POST.get('content')
    
    if not content:
        messages.error(request, "Doubt content cannot be empty.")
        return redirect('classrooms:classroom_detail', classroom_id=assignment.classroom.id)
        
    AssignmentDoubt.objects.create(
        assignment=assignment,
        student=student,
        content=content
    )
    messages.success(request, "Homework doubt posted.")
    return redirect('classrooms:classroom_detail', classroom_id=assignment.classroom.id)


@login_required
@require_POST
def create_exam(request, classroom_id):
    """
    Teacher records an offline exam and optional answer key.
    """
    classroom = get_object_or_404(Classroom, id=classroom_id, teacher__user=request.user)
    title = request.POST.get('title')
    date_str = request.POST.get('date')
    total_marks = request.POST.get('total_marks')
    answer_key = request.FILES.get('answer_key')
    
    if not title or not date_str or not total_marks:
        messages.error(request, "Title, date, and total marks are required.")
        return redirect('classrooms:classroom_detail', classroom_id=classroom.id)
        
    try:
        total_marks = int(total_marks)
    except ValueError:
        messages.error(request, "Total marks must be an integer.")
        return redirect('classrooms:classroom_detail', classroom_id=classroom.id)
        
    Exam.objects.create(
        classroom=classroom,
        title=title,
        date=date_str,
        total_marks=total_marks,
        answer_key=answer_key
    )
    messages.success(request, f"Exam '{title}' created successfully.")
    return redirect('classrooms:classroom_detail', classroom_id=classroom.id)


@login_required
@require_POST
def enter_marks(request, exam_id):
    """
    Allows teacher to enter private marks for a student in an exam.
    """
    if request.user.role != 'teacher':
        return HttpResponseForbidden("Only teachers can enter marks.")
        
    exam = get_object_or_404(Exam, id=exam_id, classroom__teacher__user=request.user)
    student_id = request.POST.get('student_id')
    obtained_marks_str = request.POST.get('obtained_marks')
    
    if not student_id or not obtained_marks_str:
        messages.error(request, "Student and marks are required.")
        return redirect('classrooms:classroom_detail', classroom_id=exam.classroom.id)
        
    student = get_object_or_404(Student, user_id=student_id)
    
    try:
        obtained_marks = float(obtained_marks_str)
        if obtained_marks > exam.total_marks:
            messages.error(request, f"Obtained marks cannot exceed total exam marks ({exam.total_marks}).")
            return redirect('classrooms:classroom_detail', classroom_id=exam.classroom.id)
    except ValueError:
        messages.error(request, "Invalid marks value.")
        return redirect('classrooms:classroom_detail', classroom_id=exam.classroom.id)
        
    Mark.objects.update_or_create(
        exam=exam,
        student=student,
        defaults={'obtained_marks': obtained_marks}
    )
    
    messages.success(request, f"Marks updated for {student.user.get_full_name()}.")
    return redirect('classrooms:classroom_detail', classroom_id=exam.classroom.id)


@login_required
def parent_dashboard(request):
    """
    Parent-only read-only dashboard showing notices and assignment deadlines.
    Strictly keeps grades and doubts private.
    """
    if request.user.role != 'parent':
        return HttpResponseForbidden("Access limited to parents.")
        
    parent = get_object_or_404(Parent, user=request.user)
    children = student_children = Student.objects.filter(parent=parent).select_related('user')
    
    data = []
    for child in children:
        child_classrooms = child.enrolled_classrooms.all()
        classrooms_data = []
        for cr in child_classrooms:
            notices = cr.notices.all()[:5]  # last 5 notices
            assignments = cr.assignments.all()
            
            # Check submission status for child
            child_subs = Submission.objects.filter(assignment__in=assignments, student=child)
            submission_map = {sub.assignment_id: sub.status for sub in child_subs}
            
            assignments_info = []
            for ass in assignments:
                sub_status = submission_map.get(ass.id, 'Pending')
                assignments_info.append({
                    'assignment': ass,
                    'status': sub_status
                })
                
            classrooms_data.append({
                'classroom': cr,
                'notices': notices,
                'assignments': assignments_info
            })
            
        data.append({
            'child': child,
            'classrooms': classrooms_data
        })
        
    return render(request, 'classrooms/parent_dashboard.html', {
        'data': data,
    })


# ----------------- HTMX Doubt Queue Endpoints -----------------

def get_doubts_context(request, classroom, is_teacher):
    """
    Helper to compile sorted doubt lists and upvote statuses.
    """
    if is_teacher:
        # Teachers see all live doubts including flagged ones
        doubts = LiveDoubt.objects.filter(classroom=classroom).exclude(status='resolved')
    else:
        # Students see only non-flagged doubts
        doubts = LiveDoubt.objects.filter(classroom=classroom, is_flagged=False).exclude(status='resolved')
        
    # Annotate upvote counts
    doubts = doubts.annotate(num_upvotes=Count('upvotes'))
    # Sort: highest upvotes first, then oldest created_at first
    doubts = doubts.order_by('-num_upvotes', 'created_at')
    
    # If student, track which doubts they have upvoted
    upvoted_doubt_ids = []
    if request.user.role == 'student':
        try:
            student = Student.objects.get(user=request.user)
            upvoted_doubt_ids = DoubtUpvote.objects.filter(
                doubt__in=doubts, student=student
            ).values_list('doubt_id', flat=True)
        except Student.DoesNotExist:
            pass
            
    return {
        'doubts': doubts,
        'upvoted_doubt_ids': upvoted_doubt_ids,
        'is_teacher': is_teacher,
        'classroom': classroom,
    }


@login_required
def classroom_doubts_hx(request, classroom_id):
    """
    Renders/refreshes the doubt queue HTML fragment.
    """
    classroom = get_object_or_404(Classroom, id=classroom_id)
    is_teacher = (request.user.role == 'teacher' and classroom.teacher.user == request.user)
    
    # Check authorization
    if not is_teacher:
        try:
            student = Student.objects.get(user=request.user)
            if not Enrollment.objects.filter(classroom=classroom, student=student).exists():
                return HttpResponseForbidden("Not enrolled.")
        except Student.DoesNotExist:
            return HttpResponseForbidden("Access Denied.")
            
    ctx = get_doubts_context(request, classroom, is_teacher)
    return render(request, 'classrooms/fragments/doubt_queue.html', ctx)


@login_required
@require_POST
def submit_doubt_hx(request, classroom_id):
    """
    Handles doubt submission from a student and returns the refreshed doubt list.
    """
    if request.user.role != 'student':
        return HttpResponseForbidden("Only students can raise doubts.")
        
    student = get_object_or_404(Student, user=request.user)
    classroom = get_object_or_404(Classroom, id=classroom_id)
    
    # Verify enrollment
    if not Enrollment.objects.filter(classroom=classroom, student=student).exists():
        return HttpResponseForbidden("You are not enrolled in this classroom.")
        
    content = request.POST.get('content', '').strip()
    is_anonymous = request.POST.get('is_anonymous') == 'on'
    
    if not content:
        return HttpResponse("Doubt content cannot be empty.", status=400)
        
    # Moderation Check
    is_flagged, flagged_reason = mock_ai_moderation_check(content)
    
    LiveDoubt.objects.create(
        classroom=classroom,
        student=student,
        content=content,
        is_anonymous=is_anonymous,
        is_flagged=is_flagged,
        flagged_reason=flagged_reason
    )
    
    ctx = get_doubts_context(request, classroom, is_teacher=False)
    # Return updated list
    response = render(request, 'classrooms/fragments/doubt_queue.html', ctx)
    # Add trigger header to clear form on frontend
    response['HX-Trigger'] = 'clear-doubt-form'
    return response


@login_required
@require_POST
def upvote_doubt_hx(request, doubt_id):
    """
    Handles anonymous student upvoting of a doubt.
    """
    if request.user.role != 'student':
        return HttpResponseForbidden("Only students can upvote doubts.")
        
    student = get_object_or_404(Student, user=request.user)
    doubt = get_object_or_404(LiveDoubt, id=doubt_id, is_flagged=False)
    
    # Verify enrollment
    if not Enrollment.objects.filter(classroom=doubt.classroom, student=student).exists():
        return HttpResponseForbidden("Not enrolled.")
        
    # Handle upvote toggle (create if not exist)
    DoubtUpvote.objects.get_or_create(doubt=doubt, student=student)
    
    ctx = get_doubts_context(request, doubt.classroom, is_teacher=False)
    return render(request, 'classrooms/fragments/doubt_queue.html', ctx)


@login_required
@require_POST
def update_doubt_status_hx(request, doubt_id, new_status):
    """
    Updates the doubt status ('addressed', 'resolved', 'explain_again').
    Teachers can mark 'addressed'. Students can mark 'resolved' or 'explain_again'.
    """
    user = request.user
    doubt = get_object_or_404(LiveDoubt, id=doubt_id)
    classroom = doubt.classroom
    
    is_teacher = (user.role == 'teacher' and classroom.teacher.user == user)
    
    if is_teacher:
        if new_status not in ['addressed', 'pending']:
            return HttpResponse("Invalid status for teacher.", status=400)
        doubt.status = new_status
        doubt.save()
    elif user.role == 'student':
        student = get_object_or_404(Student, user=user)
        # Check if this student raised the doubt
        if doubt.student != student:
            return HttpResponseForbidden("You can only change status of your own doubts.")
        if new_status not in ['resolved', 'explain_again']:
            return HttpResponse("Invalid status for student.", status=400)
        doubt.status = new_status
        doubt.save()
    else:
        return HttpResponseForbidden("Access Denied.")
        
    ctx = get_doubts_context(request, classroom, is_teacher)
    return render(request, 'classrooms/fragments/doubt_queue.html', ctx)


@login_required
@require_POST
def de_anonymize_doubt_hx(request, doubt_id):
    """
    Audited de-anonymization. Teacher reveals student name. Creates log.
    """
    if request.user.role != 'teacher':
        return HttpResponseForbidden("Only teachers can de-anonymize doubts.")
        
    teacher = get_object_or_404(Teacher, user=request.user)
    doubt = get_object_or_404(LiveDoubt, id=doubt_id, classroom__teacher=teacher)
    reason = request.POST.get('reason', '').strip()
    
    if not reason:
        return HttpResponse("You must provide a valid audit reason for de-anonymization.", status=400)
        
    # Log de-anonymization action
    DeAnonymizationLog.objects.create(
        doubt=doubt,
        teacher=teacher,
        reason=reason
    )
    
    # Change doubt to non-anonymous
    doubt.is_anonymous = False
    doubt.save()
    
    ctx = get_doubts_context(request, doubt.classroom, is_teacher=True)
    return render(request, 'classrooms/fragments/doubt_queue.html', ctx)
