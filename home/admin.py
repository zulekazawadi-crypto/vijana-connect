from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from .models import (Opportunity, Training, Application, Enrollment,
                     Profile, ContactMessage, Payment)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'phone', 'education')
    search_fields = ('full_name', 'user__username')


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    # Tick "is active" in the list to approve an opportunity posted on the website
    list_display = ('title', 'company', 'category', 'posted_by', 'deadline', 'is_active', 'applicants')
    list_editable = ('is_active',)
    list_filter = ('is_active', 'category')

    def applicants(self, obj):
        return obj.applications.count()


@admin.register(Training)
class TrainingAdmin(admin.ModelAdmin):
    list_display = ('title', 'duration', 'price', 'requires_documents', 'enrolled')

    def enrolled(self, obj):
        return obj.enrollments.count()


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'opportunity', 'email', 'phone', 'education', 'status', 'applied_at')
    list_editable = ('status',)
    list_filter = ('status', 'opportunity', 'education')
    search_fields = ('full_name', 'email')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'training', 'email', 'phone', 'education', 'status', 'paid', 'docs', 'enrolled_at')
    list_editable = ('status',)
    list_filter = ('status', 'training', 'education')
    search_fields = ('full_name', 'email')

    # The files are private, so the admin shows protected links instead of the raw file fields
    exclude = ('birth_certificate', 'kcse_certificate', 'national_id')
    readonly_fields = ('document_links',)

    def paid(self, obj):
        return obj.is_paid
    paid.boolean = True

    def docs(self, obj):
        return obj.has_documents
    docs.boolean = True
    docs.short_description = 'Documents'

    def document_links(self, obj):
        if not obj.pk:
            return '-'
        files = [
            ('Birth certificate', 'birth-certificate', obj.birth_certificate),
            ('KCSE certificate', 'kcse-certificate', obj.kcse_certificate),
            ('National ID', 'national-id', obj.national_id),
        ]
        links = [
            (format_html('<a href="{}" target="_blank">{}</a>',
                         reverse('enrollment_document', args=[obj.pk, kind]), label),)
            for label, kind, field in files if field
        ]
        if not links:
            return 'No documents uploaded'
        return format_html_join(' | ', '{}', links)
    document_links.short_description = 'Documents'


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'enrollment', 'amount', 'phone', 'status', 'mpesa_receipt', 'created_at')
    list_filter = ('status',)
    search_fields = ('user__username', 'phone', 'mpesa_receipt')
    readonly_fields = ('merchant_request_id', 'checkout_request_id', 'mpesa_receipt',
                       'result_desc', 'created_at', 'updated_at')


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'created_at')
    search_fields = ('name', 'email', 'message')