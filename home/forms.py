from datetime import date

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Profile, Application, Enrollment, Opportunity

DOC_ACCEPT = '.pdf,.jpg,.jpeg,.png,image/*'   # on a phone this offers the camera as well
DOC_FIELDS = ['birth_certificate', 'kcse_certificate', 'national_id']


class RegisterForm(UserCreationForm):
    """Sign-up form: username, email and password."""
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')


class ProfileForm(forms.ModelForm):
    """The profile a user completes once after registering."""
    class Meta:
        model = Profile
        fields = ['full_name', 'phone', 'education']


class ApplicationForm(forms.ModelForm):
    """Details a person fills in to apply for an opportunity."""
    class Meta:
        model = Application
        fields = ['full_name', 'email', 'phone', 'education', 'message']
        widgets = {'message': forms.Textarea(attrs={'rows': 4})}


class OpportunityForm(forms.ModelForm):
    """Lets anyone who is logged in post a job, vacancy or attachment on the website."""
    class Meta:
        model = Opportunity
        fields = ['title', 'company', 'category', 'location', 'job_type',
                  'description', 'min_education', 'requirements', 'deadline']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'requirements': forms.Textarea(attrs={'rows': 3}),
            'deadline': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean_deadline(self):
        deadline = self.cleaned_data['deadline']
        if deadline < date.today():
            raise forms.ValidationError('The deadline cannot be in the past.')
        return deadline


class EnrollmentForm(forms.ModelForm):
    """Details (and, for some courses, documents) a person gives to enroll in a training."""
    consent = forms.BooleanField(
        required=True,
        label='I agree that Vijana Connect may store these documents to process my enrollment.',
    )

    class Meta:
        model = Enrollment
        fields = ['full_name', 'email', 'phone', 'education'] + DOC_FIELDS
        labels = {
            'birth_certificate': 'Birth certificate',
            'kcse_certificate': 'KCSE certificate',
            'national_id': 'National ID (front and back in one file)',
        }
        widgets = {name: forms.FileInput(attrs={'accept': DOC_ACCEPT}) for name in DOC_FIELDS}

    def __init__(self, *args, require_docs=True, **kwargs):
        super().__init__(*args, **kwargs)
        if require_docs:
            for name in DOC_FIELDS:
                self.fields[name].required = True
                self.fields[name].help_text = 'PDF, JPG or PNG, up to 5 MB.'
        else:
            # Course without documents: remove the upload fields and the consent box
            for name in DOC_FIELDS + ['consent']:
                del self.fields[name]