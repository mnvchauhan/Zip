import py7zr, os
os.makedirs('test_dir/sub', exist_ok=True)
open('test_dir/a.txt','w').write('hi')
open('test_dir/sub/b.txt','w').write('hello')
with py7zr.SevenZipFile('test.7z', 'w') as z:
    z.writeall('test_dir', arcname='')
