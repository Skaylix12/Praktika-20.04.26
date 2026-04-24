import os
import shutil
import json
import zipfile
from datetime import datetime

class RecoverySystem:
    def __init__(self):
        self.recovery_history_file = "recovery_history.json"
        self.load_history()
    
    def load_history(self):
        if os.path.exists(self.recovery_history_file):
            try:
                with open(self.recovery_history_file, 'r', encoding='utf-8') as f:
                    self.recovery_history = json.load(f)
            except: self.recovery_history = []
        else: self.recovery_history = []
    
    def save_history(self):
        try:
            with open(self.recovery_history_file, 'w', encoding='utf-8') as f:
                json.dump(self.recovery_history, f, ensure_ascii=False, indent=2)
        except: pass
    
    def recover_item(self, backup_path, original_path, item_type):
        try:
            if not os.path.exists(backup_path): return False
            target_dir = os.path.dirname(original_path)
            if target_dir and not os.path.exists(target_dir): os.makedirs(target_dir, exist_ok=True)
            
            if os.path.exists(original_path):
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                if item_type == 'folder':
                    self.zip_folder(original_path, f"{original_path}.backup_{timestamp}.zip")
                else:
                    shutil.copy2(original_path, f"{original_path}.backup_{timestamp}")
            
            if item_type == 'folder':
                if os.path.exists(original_path): shutil.rmtree(original_path)
                self.unzip_folder(backup_path, os.path.dirname(original_path))
            else:
                shutil.copy2(backup_path, original_path)
            
            self.recovery_history.append({
                "item_name": os.path.basename(original_path), "item_type": item_type,
                "backup_source": backup_path, "restored_to": original_path,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "status": "success"
            })
            self.save_history()
            return True
        except: return False
    
    def zip_folder(self, folder_path, zip_path):
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(folder_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    zipf.write(file_path, os.path.relpath(file_path, os.path.dirname(folder_path)))
    
    def unzip_folder(self, zip_path, extract_path):
        with zipfile.ZipFile(zip_path, 'r') as zipf:
            zipf.extractall(extract_path)
    
    def get_recovery_history(self):
        return self.recovery_history