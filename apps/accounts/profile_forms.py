from django import forms
from .models import Profile


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["full_name", "profession", "about", "photo"]
        widgets = {
            "full_name": forms.TextInput(attrs={
                "placeholder": "e.g. Gaurav Pandey",
                "class": "w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20",
            }),
            "profession": forms.TextInput(attrs={
                "placeholder": "e.g. AC Technician, Plumber, Python Tutor",
                "class": "w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20",
            }),
            "about": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Tell customers about your experience, skills, and reliability...",
                "class": "w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20",
            }),
            "photo": forms.ClearableFileInput(attrs={
                "accept": "image/*",
                "class": "w-full text-sm text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-indigo-50 file:px-3.5 file:py-2 file:text-sm file:font-semibold file:text-indigo-700 hover:file:bg-indigo-100",
            }),
        }
