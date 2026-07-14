from django.shortcuts import render, redirect
from django.http import HttpResponse
from .forms import ContactForm
from .models import Contact
from django.shortcuts import get_object_or_404
import pandas as pd
from .forms import ExcelPreviewForm
def contact_view(request):
    if request.method == 'POST':   # POST → CREATE
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()   # 🔥 DATA SAVED IN DB
            # return HttpResponse("Data saved successfully")
            return redirect('contact_list')
    else:   # GET → READ (show empty form)
        form = ContactForm()

    return render(request, 'contact.html', {'form': form})

def contact_list(request):
    contacts = Contact.objects.all()   # SELECT * FROM contact
    return render(request, 'contact_list.html', {'contacts': contacts})
def contact_detail(request , id):
    contact = get_object_or_404(Contact , id=id)
    return render(request,'contact_detail.html',{'contact': contact })

def contact_update(request , id):
    contact=get_object_or_404(Contact , id=id)
    if request.method == 'POST':   # POST → CREATE
        form = ContactForm(request.POST,instance=contact)
        if form.is_valid():
            form.save()   # 🔥 DATA SAVED IN DB
            # return HttpResponse("Data saved successfully")
            return redirect('contact_detail',id=contact.id)
    else:   # GET → READ (show empty form)
        form = ContactForm(instance=contact)

    return render(request, 'contact_update.html', {'form': form})

def contact_delete(request ,id):
    contact=get_object_or_404(Contact ,id=id)
    if request.method =='POST':
        contact.delete()
        return redirect('contact_list')
    return render(request, 'contact_confirm_delete.html', {'contact': contact})

# def excel_preview(request):
#     if request.method == 'POST':
#         form = ExcelPreviewForm(request.POST, request.FILES)

#         if form.is_valid():
#             excel_file = request.FILES['excel_file']

#             # Read excel exactly as it is
#             df = pd.read_excel(excel_file)

#             # Convert to HTML table (same rows & columns)
#             table_html = df.to_html(index=False)

#             return render(request, 'excel_preview.html', {
#                 'table': table_html
#             })

#     else:
#         form = ExcelPreviewForm()

#     return render(request, 'contact.html', {'excel_form': form})
def excel_preview(request):
    if request.method == 'POST' and request.FILES.get('excel_file'):
        uploaded_file = request.FILES['excel_file']
        file_name = uploaded_file.name.lower()

        try:
            # ✅ CSV FILE
            if file_name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)

            # ✅ EXCEL FILE
            elif file_name.endswith('.xlsx'):
                df = pd.read_excel(uploaded_file, engine='openpyxl')

            else:
                return HttpResponse("Unsupported file type", status=400)

            table = df.to_html(index=False)

            return render(request, 'excel_preview.html', {'table': table})

        except Exception as e:
            return HttpResponse(f"Error reading file: {e}", status=400)

    return HttpResponse("No file uploaded", status=400)
