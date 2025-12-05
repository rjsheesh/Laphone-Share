import customtkinter as ctk
import http.server
import socketserver
import socket
import threading
import qrcode
import os
from PIL import Image

# বেসিক কনফিগারেশন
PORT = 8000
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class FileShareApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Wi-Fi File Share & QR Code")
        self.geometry("400x550")
        self.resizable(False, False)

        # সার্ভার স্ট্যাটাস ভেরিয়েবল
        self.server_thread = None
        self.httpd = None
        self.is_running = False

        # --- UI Elements ---
        
        # টাইটেল
        self.label_title = ctk.CTkLabel(self, text="Wi-Fi File Share", font=("Roboto", 24, "bold"))
        self.label_title.pack(pady=20)

        # QR কোড দেখানোর জায়গা
        self.qr_label = ctk.CTkLabel(self, text="")
        self.qr_label.pack(pady=10)

        # লিংক দেখানোর টেক্সট
        self.link_label = ctk.CTkLabel(self, text="Status: Stopped", font=("Consolas", 14), text_color="orange")
        self.link_label.pack(pady=10)

        # ফোল্ডার ইনফো
        self.dir_label = ctk.CTkLabel(self, text=f"Sharing: {os.getcwd()}", font=("Arial", 10), text_color="gray")
        self.dir_label.pack(pady=5)

        # বাটন
        self.btn_start = ctk.CTkButton(self, text="Start Server", command=self.start_server, fg_color="green", hover_color="darkgreen")
        self.btn_start.pack(pady=10)

        self.btn_stop = ctk.CTkButton(self, text="Stop Server", command=self.stop_server, fg_color="red", hover_color="darkred", state="disabled")
        self.btn_stop.pack(pady=10)

        # অ্যাপ বন্ধ করার সময়
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def get_ip_address(self):
        """লোকাল আইপি বের করার ফাংশন"""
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
        """QR কোড জেনারেট করে UI তে দেখাবে"""
        qr = qrcode.QRCode(box_size=10, border=2)
        qr.add_data(url)
        qr.make(fit=True)
        
        # --- FIX IS HERE ---
        # .convert("RGB") দিয়ে আমরা এটাকে পিওর PIL Image বানিয়ে নিচ্ছি
        img = qr.make_image(fill="black", back_color="white").convert("RGB")

        # Pillow ইমেজকে CTkImage এ কনভার্ট করা
        img_ctk = ctk.CTkImage(light_image=img, dark_image=img, size=(200, 200))
        self.qr_label.configure(image=img_ctk)
        self.qr_label.image = img_ctk 

    def run_server(self):
        """ব্যাকগ্রাউন্ডে সার্ভার চালাবে"""
        handler = http.server.SimpleHTTPRequestHandler
        try:
            # allow_reuse_address ট্রাই করা হচ্ছে যাতে পোর্ট বিজি এরর কম দেয়
            socketserver.TCPServer.allow_reuse_address = True
            with socketserver.TCPServer(("", PORT), handler) as httpd:
                self.httpd = httpd
                self.is_running = True
                print(f"Serving at port {PORT}")
                httpd.serve_forever()
        except OSError as e:
            print(f"Error: {e}")
            self.stop_server_ui_only() # সার্ভার ক্রাশ করলে UI রিসেট

    def start_server(self):
        if not self.is_running:
            ip = self.get_ip_address()
            url = f"http://{ip}:{PORT}"
            
            # QR কোড এবং টেক্সট আপডেট
            self.generate_qr(url)
            self.link_label.configure(text=url, text_color="#4CC9F0")
            
            # বাটন স্ট্যাটাস চেঞ্জ
            self.btn_start.configure(state="disabled", fg_color="gray")
            self.btn_stop.configure(state="normal", fg_color="red")

            # আলাদা থ্রেডে সার্ভার স্টার্ট
            self.server_thread = threading.Thread(target=self.run_server, daemon=True)
            self.server_thread.start()

    def stop_server(self):
        if self.is_running and self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.is_running = False
            self.stop_server_ui_only()
            print("Server Stopped")

    def stop_server_ui_only(self):
        """শুধুমাত্র UI বাটন রিসেট করার জন্য"""
        self.link_label.configure(text="Status: Stopped", text_color="orange")
        self.qr_label.configure(image=None)
        self.qr_label.image = None
        
        self.btn_start.configure(state="normal", fg_color="green")
        self.btn_stop.configure(state="disabled", fg_color="gray")

    def on_close(self):
        if self.is_running:
            # অ্যাপ বন্ধ করার আগে সার্ভার বন্ধ করার চেষ্টা
            threading.Thread(target=self.httpd.shutdown).start()
        self.destroy()

if __name__ == "__main__":
    app = FileShareApp()
    app.mainloop()