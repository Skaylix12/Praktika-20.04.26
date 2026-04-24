import os
import sys
from recovery import RecoverySystem
from backup_manager import BackupManager
from file_searcher import FileSearcher

class DataRecoveryApp:
    def __init__(self):
        self.recovery_system = RecoverySystem()
        self.backup_manager = BackupManager()
        self.file_searcher = FileSearcher()
        
    def display_menu(self):
        print("\n" + "="*60)
        print("     DataGetBack")
        print("="*60)
        print("1. Найти файл и создать резервную копию")
        print("2. Найти папку и создать резервную копию")
        print("3. Показать все резервные копии")
        print("4. Восстановить файл или папку")
        print("5. Управление автообновлением (вкл/выкл)")
        print("6. Показать историю восстановлений")
        print("7. Удалить резервную копию")
        print("0. Выход")
        print("="*60)
        
    def run(self):
        print("Добро пожаловать в систему восстановления данных!")
        while True:
            self.display_menu()
            choice = input("\nВыберите действие: ").strip()
            if choice == '1': self.find_and_backup_file()
            elif choice == '2': self.find_and_backup_folder()
            elif choice == '3': self.show_backups()
            elif choice == '4': self.recover_item()
            elif choice == '5': self.manage_auto_update()
            elif choice == '6': self.show_history()
            elif choice == '7': self.delete_backup()
            elif choice == '0': print("До свидания!"); sys.exit(0)
            else: print("Неверный выбор!")
    
    def find_and_backup_file(self):
        print("\n--- ПОИСК ФАЙЛА И СОЗДАНИЕ РЕЗЕРВНОЙ КОПИИ ---")
        filename = input("Введите имя файла для поиска: ").strip()
        if not filename: print("Имя файла не может быть пустым!"); return
        
        print(f"\nПоиск файла '{filename}' на всех дисках...")
        found_files = self.file_searcher.search_file_by_name(filename)
        if not found_files: print(f"\nФайл '{filename}' не найден."); return
        
        print(f"\nНайдено {len(found_files)} совпадений:")
        for i, file_path in enumerate(found_files, 1):
            try:
                size = os.path.getsize(file_path)
                print(f"{i}. {file_path} ({self.format_size(size)})")
            except: print(f"{i}. {file_path}")
        
        try:
            choice = int(input("\nВыберите номер: "))
            if 1 <= choice <= len(found_files):
                auto_update = input("\nВключить автообновление? (y/n): ").strip().lower() == 'y'
                if self.backup_manager.create_backup(found_files[choice-1], False, auto_update):
                    print(f"\n✓ Резервная копия создана!")
                    if auto_update: print("✓ Автообновление включено")
                else: print("\n✗ Ошибка создания копии")
            else: print("Неверный выбор!")
        except ValueError: print("Ошибка ввода!")
    
    def find_and_backup_folder(self):
        print("\n--- ПОИСК ПАПКИ И СОЗДАНИЕ РЕЗЕРВНОЙ КОПИИ ---")
        foldername = input("Введите имя папки для поиска: ").strip()
        if not foldername: print("Имя папки не может быть пустым!"); return
        
        print(f"\nПоиск папки '{foldername}' на всех дисках...")
        found_folders = self.file_searcher.search_folder_by_name(foldername)
        if not found_folders: print(f"\nПапка '{foldername}' не найдена."); return
        
        print(f"\nНайдено {len(found_folders)} совпадений:")
        for i, folder_path in enumerate(found_folders, 1):
            try:
                file_count = sum([len(files) for _, _, files in os.walk(folder_path)])
                folder_size = self.get_folder_size(folder_path)
                print(f"{i}. {folder_path}\n   Файлов: {file_count}, размер: {self.format_size(folder_size)}")
            except: print(f"{i}. {folder_path}")
        
        try:
            choice = int(input("\nВыберите номер: "))
            if 1 <= choice <= len(found_folders):
                auto_update = input("\nВключить автообновление? (y/n): ").strip().lower() == 'y'
                if self.backup_manager.create_backup(found_folders[choice-1], True, auto_update):
                    print(f"\n✓ Резервная копия создана!")
                    if auto_update: print("✓ Автообновление включено")
                else: print("\n✗ Ошибка создания копии")
            else: print("Неверный выбор!")
        except ValueError: print("Ошибка ввода!")
    
    def get_folder_size(self, folder_path):
        total = 0
        try:
            for dirpath, _, filenames in os.walk(folder_path):
                for f in filenames:
                    try: total += os.path.getsize(os.path.join(dirpath, f))
                    except: continue
        except: pass
        return total
    
    def show_backups(self):
        print("\n--- РЕЗЕРВНЫЕ КОПИИ ---")
        backups = self.backup_manager.list_backups()
        if backups:
            for i, b in enumerate(backups, 1):
                btype = b.get('backup_type', 'file')
                icon = "📄" if btype == 'file' else "📁"
                auto = "✅ ВКЛ" if b.get('auto_update', False) else "❌ ВЫКЛ"
                print(f"{i}. {icon} {b['original_name']}")
                print(f"   Тип: {'Файл' if btype == 'file' else 'Папка'}")
                print(f"   Путь: {b['original_path']}")
                print(f"   Дата: {b['date_created']}")
                print(f"   Размер: {self.format_size(b['size'])}")
                print(f"   Автообновление: {auto}\n")
        else: print("Резервные копии не найдены.")
    
    def recover_item(self):
        print("\n--- ВОССТАНОВЛЕНИЕ ---")
        backups = self.backup_manager.list_backups()
        if not backups: print("Нет резервных копий."); return
        
        print("Доступные копии:")
        for i, b in enumerate(backups, 1):
            btype = b.get('backup_type', 'file')
            icon = "📄" if btype == 'file' else "📁"
            print(f"{i}. {icon} {b['original_name']} ({'Файл' if btype == 'file' else 'Папка'})")
            print(f"   Путь: {b['original_path']}")
        
        try:
            choice = int(input("\nВыберите номер: "))
            if 1 <= choice <= len(backups):
                b = backups[choice-1]
                if input(f"\nВосстановить '{b['original_name']}'? (y/n): ").lower() == 'y':
                    if self.recovery_system.recover_item(b['backup_path'], b['original_path'], b.get('backup_type', 'file')):
                        print(f"\n✓ Восстановлено в: {b['original_path']}")
                    else: print("\n✗ Ошибка восстановления")
            else: print("Неверный выбор!")
        except: print("Ошибка ввода!")
    
    def manage_auto_update(self):
        print("\n--- УПРАВЛЕНИЕ АВТООБНОВЛЕНИЕМ ---")
        backups = self.backup_manager.list_backups()
        if not backups: print("Нет резервных копий."); return
        
        print("Выберите копию:")
        for i, b in enumerate(backups, 1):
            icon = "📄" if b.get('backup_type', 'file') == 'file' else "📁"
            status = "✅ ВКЛ" if b.get('auto_update', False) else "❌ ВЫКЛ"
            print(f"{i}. {icon} {b['original_name']} - {status}")
        
        try:
            choice = int(input("\nВыберите номер: "))
            if 1 <= choice <= len(backups):
                self.backup_manager.toggle_auto_update(backups[choice-1]['backup_name'])
            else: print("Неверный выбор!")
        except: print("Ошибка ввода!")
    
    def show_history(self):
        print("\n--- ИСТОРИЯ ВОССТАНОВЛЕНИЙ ---")
        history = self.recovery_system.get_recovery_history()
        if history:
            for i, r in enumerate(history, 1):
                icon = "📄" if r.get('item_type', 'file') == 'file' else "📁"
                print(f"{i}. {icon} {r['item_name']}")
                print(f"   Восстановлен в: {r['restored_to']}")
                print(f"   Дата: {r['timestamp']}\n")
        else: print("История пуста.")
    
    def delete_backup(self):
        print("\n--- УДАЛЕНИЕ РЕЗЕРВНОЙ КОПИИ ---")
        backups = self.backup_manager.list_backups()
        if not backups: print("Нет резервных копий."); return
        
        print("Доступные копии:")
        for i, b in enumerate(backups, 1):
            icon = "📄" if b.get('backup_type', 'file') == 'file' else "📁"
            print(f"{i}. {icon} {b['original_name']}")
            print(f"   Путь: {b['backup_path']}")
            print(f"   Дата: {b['date_created']}\n")
        
        try:
            choice = int(input("Выберите номер для удаления: "))
            if 1 <= choice <= len(backups):
                if input(f"\nУдалить '{backups[choice-1]['original_name']}'? (y/n): ").lower() == 'y':
                    if self.backup_manager.delete_backup(backups[choice-1]['backup_name']):
                        print("\n✓ Копия удалена!")
                    else: print("\n✗ Ошибка удаления")
            else: print("Неверный выбор!")
        except: print("Ошибка ввода!")
    
    def format_size(self, size):
        for unit in ['Б', 'КБ', 'МБ', 'ГБ']:
            if size < 1024.0: return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} ТБ"

if __name__ == "__main__":
    app = DataRecoveryApp()
    app.run()