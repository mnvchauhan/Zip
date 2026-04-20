import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'makemyzip.settings')
django.setup()

from django.test import Client
from django.core.files.uploadedfile import SimpleUploadedFile

c = Client()
file1 = SimpleUploadedFile("file1.txt", b"file1 content")
response = c.post('/api/create-zip', {'files': [file1]})
print(response.status_code)
print(response.content)
