from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Student, Teacher, Coordinator, Parent, Principal


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'get_full_name', 'role', 'is_active', 'created_at')
    list_filter = ('role', 'is_active', 'created_at')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'phone_number')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('role', 'phone_number', 'date_of_birth', 'address', 'city', 'state', 'postal_code', 'profile_image')}),
    )


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('user', 'roll_number', 'class_section', 'enrollment_date', 'parent')
    list_filter = ('class_section', 'enrollment_date')
    search_fields = ('user__first_name', 'user__last_name', 'roll_number')
    readonly_fields = ('user',)


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('user', 'employee_id', 'subject', 'department', 'experience_years', 'joining_date')
    list_filter = ('subject', 'department', 'joining_date')
    search_fields = ('user__first_name', 'user__last_name', 'employee_id', 'subject')
    readonly_fields = ('user',)


@admin.register(Coordinator)
class CoordinatorAdmin(admin.ModelAdmin):
    list_display = ('user', 'employee_id', 'coordinator_type', 'department', 'joining_date')
    list_filter = ('coordinator_type', 'department', 'joining_date')
    search_fields = ('user__first_name', 'user__last_name', 'employee_id')
    readonly_fields = ('user',)


@admin.register(Parent)
class ParentAdmin(admin.ModelAdmin):
    list_display = ('user', 'relationship_to_student', 'occupation', 'emergency_contact')
    list_filter = ('relationship_to_student',)
    search_fields = ('user__first_name', 'user__last_name', 'occupation')
    readonly_fields = ('user',)


@admin.register(Principal)
class PrincipalAdmin(admin.ModelAdmin):
    list_display = ('user', 'employee_id', 'school_name', 'experience_years', 'joining_date')
    list_filter = ('joining_date',)
    search_fields = ('user__first_name', 'user__last_name', 'employee_id', 'school_name')
    readonly_fields = ('user',)
