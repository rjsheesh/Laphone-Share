import customtkinter as ctk
import socket
import threading
import qrcode
import os
from PIL import Image
from flask import Flask, render_template_string, request, send_from_directory, redirect, url_for

# --- কনফিগারেশন ---
PORT = 8000
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# Flask অ্যাপ সেটআপ
app = Flask(__name__)
# আপলোড করা ফাইলের সাইজ লিমিট (এখন 4GB দেওয়া আছে)
app.config['MAX_CONTENT_LENGTH'] = 4 * 1024 * 1024 * 1024 

# মোবাইল ব্রাউজারে যেই HTML পেজ দেখাবে
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>WiFi File Share</title>
    <style>
        body { font-family: sans-serif; background-color: #1a1a1a; color: #fff; text-align: center; padding: 20px; }
        h1 { color: #4CC9F0; }
        .container { max-width: 600px; margin: auto; }
        .upload-box { background: #2b2b2b; padding: 20px; border-radius: 10px; margin-bottom: 20px; border: 2px dashed #444; }
        input[type="file"] { margin-bottom: 10px; }
        .btn { background: #4CC9F0; color: #000; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold; border: none; cursor: pointer; }
        .file-list { list-style: none; padding: 0; text-align: left; }
        .file-list li { background: #333; margin: 5px 0; padding: 10px; border-radius: 5px; display: flex; justify-content: space-between; align-items: center; }
        .file-list a { color: #fff; text-decoration: none; word-break: break-all; }
        .download-btn { background: #00ca4e; color: #fff; padding: 5px 10px; font-size: 12px; border-radius: 3px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📂 WiFi File Share</h1>
        
        <div class="upload-box">
            <h3>Upload to Laptop</h3>
            <form action="/" method="post" enctype="multipart/form-data">
                <input type="file" name="file" required>
                <button type="submit" class="btn">Upload ⬆️</button>
            </form>
        </div>

        <h3>Files on Laptop</h3>
        <ul class="file-list">
            {% for file in files %}
            <li>
                <span>📄 {{ file }}</span>
                <a href="/download/{{ file }}" class="btn download-btn">Download ⬇️</a>
            </li>
            {% endfor %}
        </ul>
    </div>
</body>
</html>
"""

# যেখানে স্ক্রিপ্ট রান হবে সেই ফোল্ডার
SHARE_DIR = os.getcwd()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # ফাইল আপলোড হ্যান্ডেল করা
        if 'file' not in request.files:
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            return redirect(request.url)
        if file:
            file.save(os.path.join(SHARE_DIR, file.filename))
            return redirect(request.url)

    # ফোল্ডারের ফাইল লিস্ট দেখানো
    files = [f for f in os.listdir(SHARE_DIR) if os.path.isfile(os.path.join(SHARE_DIR, f))]
    return render_template_string(HTML_TEMPLATE, files=files)

@app.route('/download/<path:filename>')
def download_file(filename):
    return send_from_directory(SHARE_DIR, filename, as_attachment=True)


# --- GUI ক্লাস ---
class FileShareApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Super WiFi Share (Up/Down)")
        self.geometry("400x600")
        self.resizable(False, False)

        self.server_thread = None
        self.is_running = False

        # --- UI Elements ---
        self.label_title = ctk.CTkLabel(self, text="WiFi File Manager", font=("Roboto", 24, "bold"))
        self.label_title.pack(pady=20)

        self.qr_label = ctk.CTkLabel(self, text="")
        self.qr_label.pack(pady=10)

        self.link_label = ctk.CTkLabel(self, text="Status: Stopped", font=("Consolas", 14), text_color="orange")
        self.link_label.pack(pady=10)

        self.dir_label = ctk.CTkLabel(self, text=f"Folder: {os.getcwd()}", font=("Arial", 10), text_color="gray")
        self.dir_label.pack(pady=5)

        self.btn_start = ctk.CTkButton(self, text="Start Server", command=self.start_server, fg_color="green", hover_color="darkgreen")
        self.btn_start.pack(pady=10)
        
        self.info_label = ctk.CTkLabel(self, text="Note: To stop fully, close the app.", text_color="gray", font=("Arial", 10))
        self.info_label.pack(pady=20)

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def get_ip_address(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        except Exception:
            ip = "127.0.0.1"
        finally:
            s.close()
        return ip

    def generate_qr(self, url):
        qr = qrcode.QRCode(box_size=10, border=2)
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill="black", back_color="white").convert("RGB") # ফিক্সড
        img_ctk = ctk.CTkImage(light_image=img, dark_image=img, size=(200, 200))
        self.qr_label.configure(image=img_ctk)
        self.qr_label.image = img_ctk 

    def run_flask(self):
        # Flask সার্ভার রান করা
        # debug=False এবং use_reloader=False দেওয়া জরুরি থ্রেডিং এর জন্য
        app.run(host='0.0.0.0', port=PORT, debug=False, use_reloader=False)

    def start_server(self):
        if not self.is_running:
            ip = self.get_ip_address()
            url = f"http://{ip}:{PORT}"
            
            self.generate_qr(url)
            self.link_label.configure(text=url, text_color="#4CC9F0")
            
            self.btn_start.configure(state="disabled", fg_color="gray", text="Server Running...")
            self.is_running = True

            # Flask কে আলাদা থ্রেডে রান করা
            self.server_thread = threading.Thread(target=self.run_flask, daemon=True)
            self.server_thread.start()

    def on_close(self):
        self.destroy()
        os._exit(0) # অ্যাপ পুরোপুরি বন্ধ করার জন্য ফোর্স এক্সিট

if __name__ == "__main__":
    app_gui = FileShareApp()
    app_gui.mainloop()