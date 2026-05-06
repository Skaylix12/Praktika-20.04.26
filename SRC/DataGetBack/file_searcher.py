import os
import string

class FileSearcher:
    def __init__(self): pass
    
    def get_available_disks(self):
        drives = []
        if os.name == 'nt':
            for letter in string.ascii_uppercase:
                drive = f"{letter}:\\"
                if os.path.exists(drive): drives.append(drive)
        else: drives.append('/')
        return drives
    
    def search_file_by_name(self, filename, max_depth=5):
        found = []
        disks = self.get_available_disks()
        print(f"Поиск файла '{filename}'...")
        for disk in disks:
            print(f"Сканирование {disk}...")
            try:
                for root, dirs, files in os.walk(disk):
                    depth = root.count(os.sep) - disk.count(os.sep)
                    if depth > max_depth: dirs.clear(); continue
                    for file in files:
                        if file.lower() == filename.lower():
                            file_path = os.path.join(root, file)
                            try:
                                if os.path.isfile(file_path) and os.access(file_path, os.R_OK):
                                    found.append(file_path)
                                    print(f"  Найден: {file_path}")
                            except: continue
            except: continue
        return found
    
    def search_folder_by_name(self, folder_name, max_depth=4):
        found = []
        disks = self.get_available_disks()
        print(f"Поиск папки '{folder_name}'...")
        for disk in disks:
            print(f"Сканирование {disk}...")
            try:
                for root, dirs, files in os.walk(disk):
                    depth = root.count(os.sep) - disk.count(os.sep)
                    if depth > max_depth: dirs.clear(); continue
                    for dir_name in dirs:
                        if dir_name.lower() == folder_name.lower():
                            folder_path = os.path.join(root, dir_name)
                            try:
                                if os.path.isdir(folder_path) and os.access(folder_path, os.R_OK):
                                    found.append(folder_path)
                                    print(f"  Найдена: {folder_path}")
                            except: continue
            except: continue
        return found