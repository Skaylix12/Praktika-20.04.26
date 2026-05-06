import os
import shutil
import json
import hashlib
import zipfile
import threading
import time
from datetime import datetime

class BackupManager:
    def __init__(self, backup_dir="backups"):
        self.backup_dir = backup_dir
        self.backup_metadata_file = "backup_metadata.json"
        self.watch_threads = {}
        if not os.path.exists(backup_dir): os.makedirs(backup_dir)
        self.load_metadata()
        self.migrate_old_backups()
        self.start_watching_all()
    
    def load_metadata(self):
        if os.path.exists(self.backup_metadata_file):
            try:
                with open(self.backup_metadata_file, 'r', encoding='utf-8') as f:
                    self.metadata = json.load(f)
            except: self.metadata = []
        else: self.metadata = []
    
    def save_metadata(self):
        try:
            with open(self.backup_metadata_file, 'w', encoding='utf-8') as f:
                json.dump(self.metadata, f, ensure_ascii=False, indent=2)
        except: pass
    
    def migrate_old_backups(self):
        migrated = False
        for b in self.metadata:
            if 'backup_type' not in b: b['backup_type'] = 'file'; migrated = True
            if 'auto_update' not in b: b['auto_update'] = False; migrated = True
            if 'last_sync' not in b: b['last_sync'] = b.get('date_created', datetime.now().strftime("%Y-%m-%d %H:%M:%S")); migrated = True
        if migrated: self.save_metadata()
    
    def calculate_file_hash(self, file_path):
        sha256 = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""): sha256.update(chunk)
            return sha256.hexdigest()
        except: return None
    
    def get_folder_hash(self, folder_path):
        import hashlib
        folder_hash = hashlib.md5()
        try:
            all_files = []
            for root, _, files in os.walk(folder_path):
                for file in sorted(files):
                    rel_path = os.path.relpath(os.path.join(root, file), folder_path)
                    all_files.append(rel_path)
            for rel_path in all_files:
                folder_hash.update(rel_path.encode('utf-8'))
                try:
                    with open(os.path.join(folder_path, rel_path), 'rb') as f:
                        for chunk in iter(lambda: f.read(4096), b""): folder_hash.update(chunk)
                except: continue
        except: pass
        return folder_hash.hexdigest()
    
    def get_folder_size(self, folder_path):
        total = 0
        try:
            for dirpath, _, filenames in os.walk(folder_path):
                for f in filenames:
                    try: total += os.path.getsize(os.path.join(dirpath, f))
                    except: continue
        except: pass
        return total
    
    def count_files_in_folder(self, folder_path):
        count = 0
        try:
            for _, _, filenames in os.walk(folder_path): count += len(filenames)
        except: pass
        return count
    
    def check_for_changes(self, original_path, backup_info):
        if not os.path.exists(original_path): return False, None
        if backup_info['backup_type'] == 'file':
            curr = self.calculate_file_hash(original_path)
            return curr != backup_info.get('hash', ''), curr
        else:
            curr = self.get_folder_hash(original_path)
            return curr != backup_info.get('folder_hash', ''), curr
    
    def update_backup(self, backup_info):
        original_path = backup_info['original_path']
        if not os.path.exists(original_path): return False
        print(f"  🔄 Обновление: {backup_info['original_name']}")
        try:
            if backup_info['backup_type'] == 'file':
                shutil.copy2(original_path, backup_info['backup_path'])
                backup_info['hash'] = self.calculate_file_hash(original_path)
            else:
                if os.path.exists(backup_info['backup_path']): os.remove(backup_info['backup_path'])
                self.zip_folder(original_path, backup_info['backup_path'])
                backup_info['folder_hash'] = self.get_folder_hash(original_path)
                backup_info['size'] = self.get_folder_size(original_path)
                backup_info['file_count'] = self.count_files_in_folder(original_path)
            backup_info['last_sync'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.save_metadata()
            print(f"  ✓ Обновлено: {backup_info['original_name']}")
            return True
        except Exception as e: print(f"  ✗ Ошибка: {e}"); return False
    
    def watch_for_changes(self, backup_info, interval=30):
        while backup_info.get('auto_update', False):
            try:
                if not os.path.exists(backup_info['original_path']):
                    print(f"\n⚠ Оригинал удален: {backup_info['original_name']}")
                    break
                has_changes, _ = self.check_for_changes(backup_info['original_path'], backup_info)
                if has_changes:
                    print(f"\n📝 Изменения в: {backup_info['original_name']}")
                    self.update_backup(backup_info)
                time.sleep(interval)
            except: time.sleep(interval)
    
    def start_watching(self, backup_info):
        if backup_info['backup_name'] in self.watch_threads: return
        thread = threading.Thread(target=self.watch_for_changes, args=(backup_info,), daemon=True)
        thread.start()
        self.watch_threads[backup_info['backup_name']] = thread
        print(f"👁 Отслеживание запущено: {backup_info['original_name']}")
    
    def stop_watching(self, backup_name):
        if backup_name in self.watch_threads:
            for b in self.metadata:
                if b['backup_name'] == backup_name: b['auto_update'] = False; break
            del self.watch_threads[backup_name]
            print(f"👁 Отслеживание остановлено")
    
    def start_watching_all(self):
        for b in self.metadata:
            if b.get('auto_update', False): self.start_watching(b)
    
    def create_backup(self, source_path, is_folder=False, auto_update=False):
        try:
            if not os.path.exists(source_path): return False
            source_name = os.path.basename(source_path)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if is_folder:
                backup_name = f"{timestamp}_folder_{source_name}.zip"
                backup_path = os.path.join(self.backup_dir, backup_name)
                self.zip_folder(source_path, backup_path)
                backup_info = {
                    "backup_name": backup_name, "backup_path": backup_path,
                    "original_path": source_path, "original_name": source_name,
                    "size": self.get_folder_size(source_path), "file_count": self.count_files_in_folder(source_path),
                    "folder_hash": self.get_folder_hash(source_path), "backup_type": "folder",
                    "auto_update": auto_update, "last_sync": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "last_modified": datetime.fromtimestamp(os.path.getmtime(source_path)).strftime("%Y-%m-%d %H:%M:%S")
                }
            else:
                backup_name = f"{timestamp}_{source_name}"
                backup_path = os.path.join(self.backup_dir, backup_name)
                shutil.copy2(source_path, backup_path)
                backup_info = {
                    "backup_name": backup_name, "backup_path": backup_path,
                    "original_path": source_path, "original_name": source_name,
                    "size": os.path.getsize(source_path), "hash": self.calculate_file_hash(source_path),
                    "backup_type": "file", "auto_update": auto_update,
                    "last_sync": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "last_modified": datetime.fromtimestamp(os.path.getmtime(source_path)).strftime("%Y-%m-%d %H:%M:%S")
                }
            
            self.metadata.append(backup_info)
            self.save_metadata()
            if auto_update: self.start_watching(backup_info)
            return True
        except: return False
    
    def toggle_auto_update(self, backup_name):
        for b in self.metadata:
            if b['backup_name'] == backup_name:
                b['auto_update'] = not b.get('auto_update', False)
                self.save_metadata()
                if b['auto_update']: self.start_watching(b)
                else: self.stop_watching(backup_name)
                return True
        return False
    
    def zip_folder(self, folder_path, zip_path):
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(folder_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    zipf.write(file_path, os.path.relpath(file_path, os.path.dirname(folder_path)))
    
    def unzip_folder(self, zip_path, extract_path):
        with zipfile.ZipFile(zip_path, 'r') as zipf:
            zipf.extractall(extract_path)
    
    def list_backups(self):
        backups = []
        for b in self.metadata:
            if os.path.exists(b["backup_path"]): backups.append(b)
            else: print(f"Копия не найдена: {b['backup_path']}")
        self.metadata = [b for b in self.metadata if os.path.exists(b["backup_path"])]
        self.save_metadata()
        return backups
    
    def delete_backup(self, backup_name):
        try:
            backup_info = None
            for b in self.metadata:
                if b["backup_name"] == backup_name: backup_info = b; break
            if not backup_info: return False
            self.stop_watching(backup_name)
            if os.path.exists(backup_info["backup_path"]): os.remove(backup_info["backup_path"])
            self.metadata.remove(backup_info)
            self.save_metadata()
            return True
        except: return False