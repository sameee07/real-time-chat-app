from django import forms
from .models import Contact

class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = '__all__'

class ExcelPreviewForm(forms.Form):
    excel_file = forms.FileField(label="Select Excel File")