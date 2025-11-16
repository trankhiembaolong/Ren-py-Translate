# gui.py
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
import threading
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import config
import core
import utils

class RenPyBatchTranslator:
    def __init__(self, root):
        self.root = root
        self.root.title("Ren'Py Translator 0.13")
        self.root.geometry("800x750")
        
        utils.enable_high_dpi_awareness()
        
        style = ttk.Style()
        style.theme_use('default')
        style.configure("green.Horizontal.TProgressbar", background='#4CAF50')
        style.configure("red.Horizontal.TProgressbar", background='#F44336') # Màu đỏ cho nút dừng

        tk.Label(root, text="TOOL DỊCH HÀNG LOẠT", font=("Arial", 16, "bold"), fg="#009688").pack(pady=10)

        # --- BIẾN CỜ ĐIỀU KHIỂN ---
        self.is_running = False # Biến quan trọng để kiểm soát dừng

        # FILES
        frame_files = tk.Frame(root)
        frame_files.pack(pady=5, fill="x", padx=20)
        
        self.btn_select = tk.Button(frame_files, text="1. Chọn Files (Nhiều)", command=self.select_files, width=20, bg="#607D8B", fg="white")
        self.btn_select.grid(row=0, column=0, padx=5, pady=5)
        self.lbl_files = tk.Label(frame_files, text="Chưa chọn file nào", fg="gray", anchor="w")
        self.lbl_files.grid(row=0, column=1, sticky="w")

        self.btn_output = tk.Button(frame_files, text="2. Chọn Folder Lưu", command=self.select_output, width=20, bg="#FF9800", fg="white")
        self.btn_output.grid(row=1, column=0, padx=5, pady=5)
        self.lbl_out_path = tk.Label(frame_files, text="(Mặc định: tạo folder 'ket_qua')", fg="gray", anchor="w")
        self.lbl_out_path.grid(row=1, column=1, sticky="w")

        # ACTIONS
        frame_action = tk.LabelFrame(root, text="Chế độ chạy", font=("Arial", 10, "bold"), padx=10, pady=10)
        frame_action.pack(fill="x", padx=20, pady=5)
        
        self.btn_new = tk.Button(frame_action, text="A. DỊCH MỚI (Toàn bộ)", command=lambda: self.start_batch("NEW"), bg="#4CAF50", fg="white", width=20)
        self.btn_new.pack(side=tk.LEFT, padx=10)
        
        self.btn_fix = tk.Button(frame_action, text="B. SỬA LỖI (Quét thiếu)", command=lambda: self.start_batch("FIX"), bg="#E91E63", fg="white", width=20)
        self.btn_fix.pack(side=tk.LEFT, padx=10)

        # --- [STOP] NÚT NGỪNG ---
        self.btn_stop = tk.Button(frame_action, text="NGỪNG LẠI", command=self.stop_process, bg="#F44336", fg="white", width=20, state="disabled")
        self.btn_stop.pack(side=tk.RIGHT, padx=10)

        # STATUS
        self.lbl_overall = tk.Label(root, text="Trạng thái chung: Sẵn sàng", font=("Arial", 10, "bold"), fg="#333")
        self.lbl_overall.pack(anchor="w", padx=20, pady=(10, 0))
        
        self.lbl_status = tk.Label(root, text="Chi tiết file: ...", font=("Arial", 9))
        self.lbl_status.pack(anchor="w", padx=20)
        
        self.progress_bar = ttk.Progressbar(root, orient="horizontal", length=600, mode="determinate", style="green.Horizontal.TProgressbar")
        self.progress_bar.pack(pady=5, padx=20, fill="x")

        self.log_area = scrolledtext.ScrolledText(root, width=80, height=12, state='disabled', font=("Consolas", 9))
        self.log_area.pack(pady=5, padx=20, fill="both", expand=True)

        self.file_paths = [] 
        self.output_dir = None

    def log(self, msg):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, msg + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    def select_files(self):
        files = filedialog.askopenfilenames(filetypes=[("Ren'Py Script", "*.rpy")])
        if files:
            self.file_paths = files
            count = len(files)
            self.lbl_files.config(text=f"Đã chọn {count} file.", fg="black")
            self.log(f"--- Đã chọn {count} file ---")

    def select_output(self):
        path = filedialog.askdirectory()
        if path:
            self.output_dir = path
            self.lbl_out_path.config(text=path, fg="black")

    # --- [STOP] HÀM XỬ LÝ DỪNG ---
    def stop_process(self):
        if self.is_running:
            self.is_running = False # Gạt cờ xuống
            self.log("\n>>> ĐANG YÊU CẦU DỪNG... Vui lòng đợi các luồng hiện tại hoàn tất.")
            self.lbl_overall.config(text="ĐANG DỪNG...", fg="red")
            self.btn_stop.config(state="disabled", text="Đang dừng...")

    def start_batch(self, mode):
        if not self.file_paths:
            messagebox.showwarning("Lỗi", "Chưa chọn file!")
            return
        
        # Thiết lập trạng thái chạy
        self.is_running = True 
        self.btn_new.config(state="disabled")
        self.btn_fix.config(state="disabled")
        self.btn_stop.config(state="normal", text="⛔ NGỪNG LẠI") # Bật nút Stop
        
        t = threading.Thread(target=self.run_batch_process, args=(mode,))
        t.start()

    def run_batch_process(self, mode):
        save_dir = self.output_dir
        if not save_dir:
            first_file_dir = os.path.dirname(self.file_paths[0])
            save_dir = os.path.join(first_file_dir, "ket_qua_batch")
            if not os.path.exists(save_dir): os.makedirs(save_dir)

        total_files = len(self.file_paths)
        self.log(f"\n=== BẮT ĐẦU ({total_files} Files) ===")
        
        for index, file_path in enumerate(self.file_paths):
            # --- [STOP] CHECKPOINT 1: Kiểm tra trước khi bắt đầu file mới ---
            if not self.is_running:
                self.log(">>> ĐÃ NGỪNG THEO YÊU CẦU NGƯỜI DÙNG.")
                break

            filename = os.path.basename(file_path)
            current_idx = index + 1
            self.lbl_overall.config(text=f"Đang xử lý File {current_idx}/{total_files}: {filename}", fg="#333")
            self.log(f"\n>>> [File {current_idx}/{total_files}] Đang đọc: {filename}")
            
            try:
                self.process_single_file(file_path, save_dir, mode)
            except Exception as e:
                self.log(f"!!! LỖI: {e}")
            
            time.sleep(1)

        # Kết thúc (hoặc bị dừng)
        self.lbl_overall.config(text="ĐÃ DỪNG" if not self.is_running else "HOÀN TẤT TOÀN BỘ!")
        self.btn_new.config(state="normal")
        self.btn_fix.config(state="normal")
        self.btn_stop.config(state="disabled")
        self.is_running = False
        
        if self.is_running: # Chỉ hiện thông báo nếu chạy xong hết
            messagebox.showinfo("Xong", f"Đã xong! Kết quả tại: {save_dir}")

    def process_single_file(self, file_path, save_dir, mode):
        # Đọc file
        with open(file_path, 'r', encoding='utf-8') as f: lines = f.readlines()

        if mode == "NEW": texts = core.extract_all_translatable_lines(lines)
        else: texts = core.extract_missing_lines(lines)
        
        if not texts:
            self.log("   -> Không có gì để dịch. Bỏ qua.")
            return

        total_items = len(texts)
        batches = [texts[i:i + config.BATCH_SIZE] for i in range(0, total_items, config.BATCH_SIZE)]
        total_batches = len(batches)
        
        self.progress_bar["maximum"] = total_batches
        self.progress_bar["value"] = 0
        
        full_map = {}
        completed = 0
        
        # Xử lý đa luồng
        with ThreadPoolExecutor(max_workers=config.MAX_WORKERS) as executor:
            futures = {}
            for i, b in enumerate(batches):
                # --- [STOP] CHECKPOINT 2: Kiểm tra trước khi gửi Lô mới ---
                if not self.is_running:
                    self.log("   ! Đã nhận lệnh dừng. Ngưng gửi lô mới...")
                    break 
                
                time.sleep(0.2)
                api_key = config.API_KEYS[i % len(config.API_KEYS)]
                future = executor.submit(core.translate_list_batch_smart, b, api_key, i+1)
                futures[future] = i + 1
            
            # Chờ kết quả (as_completed)
            for future in as_completed(futures):
                # --- [STOP] CHECKPOINT 3: Kiểm tra khi nhận kết quả ---
                # Dù đã bấm dừng, ta vẫn phải nhận nốt các lô đang bay trên mạng về
                # nhưng sẽ không cập nhật UI nữa hoặc báo hủy.
                
                batch_id = futures[future]
                try:
                    success, res, msg = future.result()
                    completed += 1
                    self.progress_bar["value"] = completed

                    pct = int(completed/total_batches*100)
                    self.lbl_status.config(text=f"Chi tiết file: Đã dịch {completed}/{total_batches} lô ({pct}%)")
                    
                    if success:
                        full_map.update(res)
                        if "Single-Line" in str(msg): self.log(f"      ! Lô {batch_id}: Fix OK")
                    else:
                        self.log(f"      - Lô {batch_id} FAIL: {msg}")
                except Exception:
                    pass

        # Chỉ lưu file nếu có dữ liệu dịch được (dù ít hay nhiều)
        if full_map:
            self.lbl_status.config(text="Đang lưu file...")
            new_content = core.apply_translations(lines, full_map)
            base_name = os.path.basename(file_path)
            save_name = base_name.replace(".rpy", "_fixed.rpy") if mode == "FIX" else base_name
            save_path = os.path.join(save_dir, save_name)
            with open(save_path, 'w', encoding='utf-8') as f: f.write(new_content)
            self.log(f"   -> Đã lưu tạm: {save_name}")
        else:
            self.log("   -> Chưa dịch được gì, không lưu.")