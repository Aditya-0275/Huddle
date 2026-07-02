from django.urls import path
from . import views

app_name = 'classrooms'

urlpatterns = [
    # Dashboard and Classroom Actions
    path('', views.classroom_list, name='classroom_list'),
    path('create/', views.create_classroom, name='create_classroom'),
    path('join/', views.join_classroom, name='join_classroom'),
    path('<int:classroom_id>/', views.classroom_detail, name='classroom_detail'),
    
    # Join Request Actions
    path('<int:classroom_id>/join-requests/', views.join_requests_list, name='join_requests_list'),
    path('join-requests/<int:request_id>/<str:action>/', views.handle_join_request, name='handle_join_request'),
    
    # Materials, Notices, Assignments
    path('<int:classroom_id>/materials/create/', views.create_material, name='create_material'),
    path('<int:classroom_id>/notices/create/', views.create_notice, name='create_notice'),
    path('<int:classroom_id>/assignments/create/', views.create_assignment, name='create_assignment'),
    
    # Submissions and Homework doubts
    path('assignments/<int:assignment_id>/submit/', views.submit_assignment, name='submit_assignment'),
    path('assignments/<int:assignment_id>/submissions/', views.view_submissions, name='view_submissions'),
    path('assignments/<int:assignment_id>/doubts/create/', views.create_assignment_doubt, name='create_assignment_doubt'),
    
    # Exams and Private Marks
    path('<int:classroom_id>/exams/create/', views.create_exam, name='create_exam'),
    path('exams/<int:exam_id>/marks/enter/', views.enter_marks, name='enter_marks'),
    
    # Parent read-only Dashboard
    path('parent/dashboard/', views.parent_dashboard, name='parent_dashboard'),
    
    # HTMX Dynamic Live Doubt Queue Endpoints
    path('<int:classroom_id>/hx/doubts/', views.classroom_doubts_hx, name='classroom_doubts_hx'),
    path('<int:classroom_id>/hx/doubts/submit/', views.submit_doubt_hx, name='submit_doubt_hx'),
    path('hx/doubts/<int:doubt_id>/upvote/', views.upvote_doubt_hx, name='upvote_doubt_hx'),
    path('hx/doubts/<int:doubt_id>/status/<str:new_status>/', views.update_doubt_status_hx, name='update_doubt_status_hx'),
    path('hx/doubts/<int:doubt_id>/deanonymize/', views.de_anonymize_doubt_hx, name='de_anonymize_doubt_hx'),
]
