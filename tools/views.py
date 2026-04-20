import os
import uuid
import json
import zipfile
import subprocess
import shutil

from django.shortcuts import render, redirect
from django.http import JsonResponse, FileResponse, Http404
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages

try:
    import rarfile
except ImportError:
    rarfile = None

# ==========================================
# TOOLS DATA CONFIGURATION
# ==========================================
TOOLS_DATA = {
    'create-zip': {
        'id': 'create-zip', 'title': 'Create Zip', 
        'desc': 'Compress multiple files into a single Zip archive easily.',
        'action_url': '/api/create-zip'
    },
    'unzip': {
        'id': 'unzip', 'title': 'Unzip Files', 
        'desc': 'Extract contents from a Zip file instantly.',
        'action_url': '/api/unzip'
    },
    'rar-to-zip': {
        'id': 'rar-to-zip', 'title': 'RAR to Zip', 
        'desc': 'Convert RAR archives to universally compatible Zip format.',
        'action_url': '/api/rar-to-zip'
    },
    'zip-to-rar': {
        'id': 'zip-to-rar', 'title': 'Zip to RAR', 
        'desc': 'Convert Zip archives to compressed RAR format.',
        'action_url': '/api/zip-to-rar'
    },
}

# ==========================================
# PAGE VIEWS
# ==========================================
def home(request):
    return render(request, 'index.html', {'tools': TOOLS_DATA})

def show_tool(request, tool_id):
    if tool_id in TOOLS_DATA:
        return render(request, f'{tool_id}.html', {'tool': TOOLS_DATA[tool_id]})
    raise Http404("Tool not found")


# ==========================================
# MASTER DOWNLOAD FUNCTION
# ==========================================
def download_file(request, filename):
    file_path = os.path.join(settings.MEDIA_ROOT, filename)
    if os.path.exists(file_path):
        response = FileResponse(open(file_path, 'rb'), as_attachment=True, filename=filename)
        return response
    raise Http404("File not found!")


# ==========================================
# API: CREATE ZIP
# ==========================================
@csrf_exempt
def process_create_zip(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)

        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        out_name = f"archive_{unique_id}.zip"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)

        try:
            with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file in files:
                    filename = fs.save(file.name, file)
                    filepath = os.path.join(settings.MEDIA_ROOT, filename)
                    zipf.write(filepath, arcname=file.name)
                    os.remove(filepath)

            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
            print(f"CREATE ZIP CRASH: {e}")
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# API: UNZIP
# ==========================================
@csrf_exempt
def process_unzip(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)

        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        
        file = files[0]
        filename = fs.save(file.name, file)
        filepath = os.path.join(settings.MEDIA_ROOT, filename)
        
        extract_dir = os.path.join(settings.MEDIA_ROOT, f"unzipped_{unique_id}")
        os.makedirs(extract_dir, exist_ok=True)
        
        out_name = f"extracted_{unique_id}.zip"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)

        try:
            with zipfile.ZipFile(filepath, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)

            with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_STORED) as zipf:
                for root, _, extracted_files in os.walk(extract_dir):
                    for ext_file in extracted_files:
                        file_path = os.path.join(root, ext_file)
                        arcname = os.path.relpath(file_path, extract_dir)
                        zipf.write(file_path, arcname=arcname)
            
            shutil.rmtree(extract_dir)
            os.remove(filepath)
            
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
            print(f"UNZIP CRASH: {e}")
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# API: RAR TO ZIP
# ==========================================
@csrf_exempt
def process_rar_to_zip(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)

        if rarfile is None:
            return JsonResponse({'error': 'rarfile library is not installed.'}, status=500)

        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        
        file = files[0]
        filename = fs.save(file.name, file)
        filepath = os.path.join(settings.MEDIA_ROOT, filename)
        
        extract_dir = os.path.join(settings.MEDIA_ROOT, f"rar_extracted_{unique_id}")
        os.makedirs(extract_dir, exist_ok=True)
        
        out_name = f"converted_{unique_id}.zip"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)

        try:
            with rarfile.RarFile(filepath, 'r') as rar_ref:
                rar_ref.extractall(extract_dir)

            with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, _, extracted_files in os.walk(extract_dir):
                    for ext_file in extracted_files:
                        file_path = os.path.join(root, ext_file)
                        arcname = os.path.relpath(file_path, extract_dir)
                        zipf.write(file_path, arcname=arcname)
            
            shutil.rmtree(extract_dir)
            os.remove(filepath)
            
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
            print(f"RAR TO ZIP CRASH: {e}")
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# API: ZIP TO RAR
# ==========================================
@csrf_exempt
def process_zip_to_rar(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)

        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        
        file = files[0]
        filename = fs.save(file.name, file)
        filepath = os.path.join(settings.MEDIA_ROOT, filename)
        
        extract_dir = os.path.join(settings.MEDIA_ROOT, f"zip_extracted_{unique_id}")
        os.makedirs(extract_dir, exist_ok=True)
        
        out_name = f"converted_{unique_id}.rar"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)

        try:
            with zipfile.ZipFile(filepath, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)

            # Requires 'rar' executable on the system
            # Command: rar a -ep1 -r out_path extract_dir/*
            try:
                # We need to change directory to extract_dir to avoid full paths inside the rar
                subprocess.run(['rar', 'a', '-ep1', '-r', out_path, '*'], cwd=extract_dir, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except FileNotFoundError:
                return JsonResponse({'error': "The 'rar' command line utility is not installed on the server. Please install it to support RAR creation."}, status=500)

            shutil.rmtree(extract_dir)
            os.remove(filepath)
            
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
            print(f"ZIP TO RAR CRASH: {e}")
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# AUTH & DASHBOARD VIEWS
# ==========================================
def signup_page(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login') 
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})

def login_page(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        
        if user is not None:
            login(request, user)
            return redirect('/')  
        else:
            messages.error(request, 'Invalid Username or Password!')
            
    return render(request, 'login.html')

def logout_user(request):
    logout(request)
    return redirect('login')

def dashboard_view(request):
    return render(request, 'dashboard.html')