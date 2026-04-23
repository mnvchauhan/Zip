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
    'merge-zip': {
        'id': 'merge-zip', 'title': 'Merge ZIP', 
        'desc': 'Merge multiple ZIP files locally.',
        'action_url': '/api/merge-zip'
    },
    'split-zip': {
        'id': 'split-zip', 'title': 'Split ZIP', 
        'desc': 'Split ZIP files into multiple parts.',
        'action_url': '/api/split-zip'
    },
    'view-zip': {
        'id': 'view-zip', 'title': 'View ZIP', 
        'desc': 'Preview ZIP contents directly.',
        'action_url': '/api/view-zip'
    },
    'zip-to-tar': {
        'id': 'zip-to-tar', 'title': 'ZIP to TAR', 
        'desc': 'Convert ZIP to TAR format.',
        'action_url': '/api/zip-to-tar'
    },
    'tar-to-zip': {
        'id': 'tar-to-zip', 'title': 'TAR to ZIP', 
        'desc': 'Convert TAR format to ZIP.',
        'action_url': '/api/tar-to-zip'
    },
    'zip-to-7z': {
        'id': 'zip-to-7z', 'title': 'ZIP to 7Z', 
        'desc': 'Convert ZIP to 7Z format.',
        'action_url': '/api/zip-to-7z'
    },
    '7z-to-zip': {
        'id': '7z-to-zip', 'title': '7Z to ZIP', 
        'desc': 'Convert 7Z format to ZIP.',
        'action_url': '/api/7z-to-zip'
    },
    'protect-zip': {
        'id': 'protect-zip', 'title': 'Protect ZIP', 
        'desc': 'Set a password for your ZIP file.',
        'action_url': '/api/protect-zip'
    },
    'unlock-zip': {
        'id': 'unlock-zip', 'title': 'Unlock ZIP', 
        'desc': 'Remove password from ZIP file.',
        'action_url': '/api/unlock-zip'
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



import tarfile

# ==========================================
# API: MERGE ZIP
# ==========================================
@csrf_exempt
def process_merge_zip(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        if not files or len(files) < 2:
            return JsonResponse({'error': 'Please upload at least 2 ZIP files to merge.'}, status=400)
            
        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        out_name = f"merged_{unique_id}.zip"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)
        
        extract_dir = os.path.join(settings.MEDIA_ROOT, f"merge_extracted_{unique_id}")
        os.makedirs(extract_dir, exist_ok=True)
        
        try:
            for file in files:
                filename = fs.save(file.name, file)
                filepath = os.path.join(settings.MEDIA_ROOT, filename)
                
                try:
                    with zipfile.ZipFile(filepath, 'r') as zip_ref:
                        zip_ref.extractall(extract_dir)
                except Exception as e:
                    pass # Ignore invalid zips or errors
                    
                os.remove(filepath)
                
            with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, _, extracted_files in os.walk(extract_dir):
                    for ext_file in extracted_files:
                        file_path = os.path.join(root, ext_file)
                        arcname = os.path.relpath(file_path, extract_dir)
                        zipf.write(file_path, arcname=arcname)
                        
            shutil.rmtree(extract_dir)
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# API: ZIP TO TAR
# ==========================================
@csrf_exempt
def process_zip_to_tar(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)
            
        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        out_name = f"converted_{unique_id}.tar"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)
        
        extract_dir = os.path.join(settings.MEDIA_ROOT, f"zip2tar_extracted_{unique_id}")
        os.makedirs(extract_dir, exist_ok=True)
        
        try:
            file = files[0]
            filename = fs.save(file.name, file)
            filepath = os.path.join(settings.MEDIA_ROOT, filename)
            
            with zipfile.ZipFile(filepath, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
                
            os.remove(filepath)
                
            with tarfile.open(out_path, 'w') as tarf:
                for root, _, extracted_files in os.walk(extract_dir):
                    for ext_file in extracted_files:
                        file_path = os.path.join(root, ext_file)
                        arcname = os.path.relpath(file_path, extract_dir)
                        tarf.add(file_path, arcname=arcname)
                        
            shutil.rmtree(extract_dir)
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# API: TAR TO ZIP
# ==========================================
@csrf_exempt
def process_tar_to_zip(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)
            
        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        out_name = f"converted_{unique_id}.zip"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)
        
        extract_dir = os.path.join(settings.MEDIA_ROOT, f"tar2zip_extracted_{unique_id}")
        os.makedirs(extract_dir, exist_ok=True)
        
        try:
            file = files[0]
            filename = fs.save(file.name, file)
            filepath = os.path.join(settings.MEDIA_ROOT, filename)
            
            with tarfile.open(filepath, 'r') as tar_ref:
                tar_ref.extractall(extract_dir)
                
            os.remove(filepath)
                
            with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, _, extracted_files in os.walk(extract_dir):
                    for ext_file in extracted_files:
                        file_path = os.path.join(root, ext_file)
                        arcname = os.path.relpath(file_path, extract_dir)
                        zipf.write(file_path, arcname=arcname)
                        
            shutil.rmtree(extract_dir)
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# API: SPLIT ZIP
# ==========================================
@csrf_exempt
def process_split_zip(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)
            
        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        
        # We will extract the zip, and re-zip files into 2 separate zips (basic split)
        # and then return a zip containing the parts.
        out_name = f"split_{unique_id}.zip"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)
        
        extract_dir = os.path.join(settings.MEDIA_ROOT, f"split_extracted_{unique_id}")
        os.makedirs(extract_dir, exist_ok=True)
        
        try:
            file = files[0]
            filename = fs.save(file.name, file)
            filepath = os.path.join(settings.MEDIA_ROOT, filename)
            
            with zipfile.ZipFile(filepath, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
                
            os.remove(filepath)
            
            # gather files
            all_files = []
            for root, _, extracted_files in os.walk(extract_dir):
                for ext_file in extracted_files:
                    file_path = os.path.join(root, ext_file)
                    arcname = os.path.relpath(file_path, extract_dir)
                    all_files.append((file_path, arcname))
                    
            part1_path = os.path.join(settings.MEDIA_ROOT, f"part1_{unique_id}.zip")
            part2_path = os.path.join(settings.MEDIA_ROOT, f"part2_{unique_id}.zip")
            
            mid = len(all_files) // 2
            
            with zipfile.ZipFile(part1_path, 'w', zipfile.ZIP_DEFLATED) as zipf1:
                for f_path, arcname in all_files[:mid]:
                    zipf1.write(f_path, arcname=arcname)
                    
            with zipfile.ZipFile(part2_path, 'w', zipfile.ZIP_DEFLATED) as zipf2:
                for f_path, arcname in all_files[mid:]:
                    zipf2.write(f_path, arcname=arcname)
                    
            with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                zipf.write(part1_path, arcname="part1.zip")
                zipf.write(part2_path, arcname="part2.zip")
                
            os.remove(part1_path)
            os.remove(part2_path)
            shutil.rmtree(extract_dir)
            
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# API: PROTECT ZIP
# ==========================================
@csrf_exempt
def process_protect_zip(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        password = request.POST.get('password')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)
        if not password:
            return JsonResponse({'error': 'Password is required to protect the ZIP.'}, status=400)
            
        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        out_name = f"protected_{unique_id}.zip"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)
        
        extract_dir = os.path.join(settings.MEDIA_ROOT, f"protect_temp_{unique_id}")
        os.makedirs(extract_dir, exist_ok=True)
        
        try:
            for file in files:
                # If they upload a single ZIP, should we password protect the ZIP itself, or extract it and zip its contents?
                # The user expects to compress files into a protected zip.
                # If they upload .pdf, .jpg, we just put them in the protected zip.
                # If they upload .zip, we just put it in a protected zip? Or should we extract it?
                # The prompt says "Set a password for your ZIP file." Maybe they upload a zip and we password protect it.
                # Wait, "protect-zip" usually means compressing selected files into a password-protected zip,
                # or taking a zip, extracting it and recompressing it with a password.
                # Let's extract if it's a zip, otherwise just save it. This is safest.
                filename = fs.save(file.name, file)
                filepath = os.path.join(settings.MEDIA_ROOT, filename)
                
                if file.name.lower().endswith('.zip'):
                    with zipfile.ZipFile(filepath, 'r') as zip_ref:
                        zip_ref.extractall(extract_dir)
                    os.remove(filepath)
                else:
                    # Move to extract dir
                    shutil.move(filepath, os.path.join(extract_dir, file.name))
                    
            # Run command line zip
            import subprocess
            try:
                subprocess.run(
                    ['zip', '-P', password, '-r', out_path, '.'],
                    cwd=extract_dir,
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            except Exception as cmd_e:
                return JsonResponse({'error': f"Command line zip failed: {str(cmd_e)}. Ensure 'zip' is installed."}, status=500)
                
            shutil.rmtree(extract_dir)
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# API: UNLOCK ZIP
# ==========================================
@csrf_exempt
def process_unlock_zip(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        password = request.POST.get('password')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)
        if not password:
            return JsonResponse({'error': 'Password is required to unlock the ZIP.'}, status=400)
            
        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        out_name = f"unlocked_{unique_id}.zip"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)
        
        extract_dir = os.path.join(settings.MEDIA_ROOT, f"unlock_temp_{unique_id}")
        os.makedirs(extract_dir, exist_ok=True)
        
        try:
            file = files[0]
            filename = fs.save(file.name, file)
            filepath = os.path.join(settings.MEDIA_ROOT, filename)
            
            try:
                with zipfile.ZipFile(filepath, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir, pwd=password.encode('utf-8'))
            except RuntimeError as e:
                if 'Bad password' in str(e):
                    return JsonResponse({'error': 'Incorrect password provided.'}, status=400)
                raise e
            except zipfile.BadZipFile:
                return JsonResponse({'error': 'The uploaded file is not a valid ZIP archive.'}, status=400)
                
            os.remove(filepath)
            
            # Re-zip it without password
            with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, _, extracted_files in os.walk(extract_dir):
                    for ext_file in extracted_files:
                        file_path = os.path.join(root, ext_file)
                        arcname = os.path.relpath(file_path, extract_dir)
                        zipf.write(file_path, arcname=arcname)
                        
            shutil.rmtree(extract_dir)
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
            
        except Exception as e:
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Invalid request method.'}, status=400)


# ==========================================
# API: DUMMY (PLACEHOLDER FOR NEW TOOLS)
# ==========================================
@csrf_exempt
def process_dummy(request):
    if request.method == 'POST':
        files = request.FILES.getlist('files')
        if not files:
            return JsonResponse({'error': 'No files uploaded.'}, status=400)
            
        fs = FileSystemStorage(location=settings.MEDIA_ROOT)
        unique_id = uuid.uuid4().hex[:8]
        out_name = f"processed_{unique_id}.zip"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)
        
        # Create a dummy zip file to return as success
        try:
            with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file in files:
                    filename = fs.save(file.name, file)
                    filepath = os.path.join(settings.MEDIA_ROOT, filename)
                    zipf.write(filepath, arcname=file.name)
                    os.remove(filepath)
            return JsonResponse({'status': 'success', 'download_url': f"/download/{out_name}"})
        except Exception as e:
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