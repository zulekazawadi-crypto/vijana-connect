import os
import uuid

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.core.validators import FileExtensionValidator
from django.db import models

# Education levels shown in the dropdowns
EDUCATION_CHOICES = [
    ('KCSE', 'KCSE'),
    ('Certificate', 'Certificate'),
    ('Diploma', 'Diploma'),
    ('Degree', 'Degree'),
    ('Other', 'Other'),
]

# Used to compare levels. "Other" ranks lowest, so it never meets a minimum.
EDUCATION_RANK = {'Other': 0, 'KCSE': 1, 'Certificate': 2, 'Diploma': 3, 'Degree': 4}


# ---------- Private storage for uploaded documents ----------
def private_storage():
    """Documents go in a private folder that is NOT served publicly."""
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def document_upload_path(instance, filename):
    """Save under a random name so nobody can guess a file's address."""
    extension = os.path.splitext(filename)[1].lower()
    return f"enrollment_documents/{uuid.uuid4().hex}{extension}"


def validate_file_size(file):
    if file.size > 5 * 1024 * 1024:
        raise ValidationError('This file is too large. The maximum size is 5 MB.')


DOCUMENT_VALIDATORS = [
    FileExtensionValidator(['pdf', 'jpg', 'jpeg', 'png']),
    validate_file_size,
]


class Profile(models.Model):
    """Details a user fills in once, then reuses on every form."""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    education = models.CharField(max_length=50, choices=EDUCATION_CHOICES,
                                 verbose_name="Highest education level")

    def __str__(self):
        return f"Profile of {self.user.username}"


class Opportunity(models.Model):
    """A job, vacancy or attachment. Posted on the website or in the admin."""
    CATEGORY_CHOICES = [
        ('job', 'Job'),
        ('vacancy', 'Vacancy'),
        ('attachment', 'Attachment'),
    ]
    title = models.CharField(max_length=150)
    company = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    location = models.CharField(max_length=100)
    job_type = models.CharField(max_length=50, help_text="For example: Full-time, Contract, 3 Months")
    description = models.TextField()
    deadline = models.DateField()

    # Only active opportunities are shown on the site. Posts from the website start inactive
    # and the admin ticks this box to approve them.
    is_active = models.BooleanField(default=True)

    # NEW: who posted it on the website (empty for ones the admin typed in)
    posted_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name='postings')

    # Requirements shown on the card and checked when someone applies
    min_education = models.CharField(
        max_length=50, choices=EDUCATION_CHOICES, blank=True,
        help_text="Leave empty if there is no minimum education."
    )
    requirements = models.TextField(
        blank=True,
        help_text="Other requirements, for example: 2 years experience, driving licence."
    )

    def is_met_by(self, education):
        """True if the given education level meets this opportunity's minimum."""
        if not self.min_education:
            return True
        return EDUCATION_RANK.get(education, 0) >= EDUCATION_RANK[self.min_education]

    def __str__(self):
        return f"{self.title} - {self.company}"


class Training(models.Model):
    """A training course people can enroll in."""
    title = models.CharField(max_length=150)
    description = models.TextField()
    duration = models.CharField(max_length=50)
    price = models.PositiveIntegerField(
        default=0,
        help_text="Course fee in KES. Use 0 for a free course."
    )

    # NEW: learners must upload their documents when enrolling in this course
    requires_documents = models.BooleanField(
        default=True,
        help_text="Learners must upload a birth certificate, KCSE certificate and national ID."
    )

    def __str__(self):
        return self.title


class Application(models.Model):
    """One person applying for one opportunity."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('selected', 'Selected'),
        ('not_selected', 'Not Selected'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE,
                                    related_name='applications')
    full_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    education = models.CharField(max_length=50, choices=EDUCATION_CHOICES,
                                 verbose_name="Highest education level")
    message = models.TextField(blank=True, verbose_name="Why are you a good fit? (optional)")
    applied_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    instructions = models.TextField(
        blank=True,
        help_text="Shown to the applicant when the status is Selected."
    )

    class Meta:
        unique_together = ('user', 'opportunity')
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.full_name} applied for {self.opportunity.title}"


class Enrollment(models.Model):
    """One person enrolling in one training course."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Not Accepted'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    training = models.ForeignKey(Training, on_delete=models.CASCADE,
                                 related_name='enrollments')
    full_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    education = models.CharField(max_length=50, choices=EDUCATION_CHOICES,
                                 verbose_name="Highest education level")
    enrolled_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    instructions = models.TextField(
        blank=True,
        help_text="Shown to the learner when the status is Approved."
    )

    # NEW: scanned documents, stored privately
    birth_certificate = models.FileField(storage=private_storage, upload_to=document_upload_path,
                                         blank=True, validators=DOCUMENT_VALIDATORS)
    kcse_certificate = models.FileField(storage=private_storage, upload_to=document_upload_path,
                                        blank=True, validators=DOCUMENT_VALIDATORS)
    national_id = models.FileField(storage=private_storage, upload_to=document_upload_path,
                                   blank=True, validators=DOCUMENT_VALIDATORS)

    class Meta:
        unique_together = ('user', 'training')
        ordering = ['-enrolled_at']

    @property
    def is_paid(self):
        """True if this enrollment has at least one successful payment."""
        return self.payments.filter(status='success').exists()

    @property
    def has_documents(self):
        """True if all three documents were uploaded."""
        return bool(self.birth_certificate and self.kcse_certificate and self.national_id)

    def __str__(self):
        return f"{self.full_name} enrolled in {self.training.title}"


class Payment(models.Model):
    """One M-Pesa payment attempt for one enrollment. Filled in by the M-Pesa callback."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Paid'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE,
                                   related_name='payments')
    phone = models.CharField(max_length=15)
    amount = models.PositiveIntegerField()

    merchant_request_id = models.CharField(max_length=100, blank=True)
    checkout_request_id = models.CharField(max_length=100, blank=True, db_index=True)

    mpesa_receipt = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    result_desc = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - KES {self.amount} - {self.get_status_display()}"


class ContactMessage(models.Model):
    """A message sent from the Contact page. Not linked to other tables."""
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.email}"