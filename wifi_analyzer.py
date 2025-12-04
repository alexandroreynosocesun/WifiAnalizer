import os
import re
import smtplib
import tkinter as tk
from tkinter import scrolledtext, messagebox
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime


class WiFiAnalyzer:
    def __init__(self):
        self.profiles = {}
        self.results = []
        
    def get_wifi_profiles(self):
        """
        Obtiene la lista de perfiles Wi-Fi guardados en el sistema.
        Ejecuta: netsh wlan show profiles
        """
        try:
            print("Obteniendo perfiles Wi-Fi...")
            result = os.popen('netsh wlan show profiles').read()
            
            # Buscar nombres de perfiles con regex
            # Patrones para inglés y español:
            # Inglés: "All User Profile     : NOMBRE_PERFIL"
            # Español: "Perfil de todos los usuarios     : NOMBRE_PERFIL"
            pattern_english = r'All User Profile\s+:\s+(.+)'
            pattern_spanish = r'Perfil de todos los usuarios\s+:\s+(.+)'
            
            matches_english = re.findall(pattern_english, result)
            matches_spanish = re.findall(pattern_spanish, result)
            
            # Combinar ambos resultados
            all_matches = matches_english + matches_spanish
            profiles = [match.strip() for match in all_matches]
            
            print(f"Perfiles encontrados: {len(profiles)}")
            return profiles
            
        except Exception as e:
            print(f"Error al obtener perfiles: {e}")
            return []
    
    def get_wifi_password(self, profile_name):
        """
        Extrae la contraseña de un perfil Wi-Fi específico.
        Ejecuta: netsh wlan show profile "NOMBRE_PERFIL" key=clear
        """
        try:
            command = f'netsh wlan show profile "{profile_name}" key=clear'
            result = os.popen(command).read()
            
            # Buscar contraseña con regex (inglés y español)
            # Inglés: "Key Content     : PASSWORD"
            # Español: "Contenido de la clave  : PASSWORD"
            pattern_english = r'Key Content\s+:\s+(.+)'
            pattern_spanish = r'Contenido de la clave\s+:\s+(.+)'
            
            match_english = re.search(pattern_english, result)
            match_spanish = re.search(pattern_spanish, result)
            
            if match_english:
                password = match_english.group(1).strip()
                return password
            elif match_spanish:
                password = match_spanish.group(1).strip()
                return password
            else:
                return "No encontrada"
                
        except Exception as e:
            print(f"Error al obtener contraseña para {profile_name}: {e}")
            return "Error"
    
    def extract_all_passwords(self):
        """
        Recorre todos los perfiles y extrae sus contraseñas.
        """
        profiles = self.get_wifi_profiles()
        self.profiles = {}
        self.results = []
        
        for profile in profiles:
            print(f"Extrayendo contraseña de: {profile}")
            password = self.get_wifi_password(profile)
            self.profiles[profile] = password
            self.results.append(f"Perfil: {profile} - Contraseña: {password}")
        
        return self.profiles
    
    def get_additional_info(self):
        """
        Obtiene información adicional del sistema (comandos opcionales).
        """
        info = {}
        
        try:
            # Interfaces Wi-Fi
            print("Obteniendo interfaces Wi-Fi...")
            result = os.popen('netsh wlan show interfaces').read()
            info['interfaces'] = result
        except Exception as e:
            info['interfaces'] = f"Error: {e}"
        
        try:
            # Información de drivers
            print("Obteniendo información de drivers...")
            result = os.popen('netsh wlan show drivers').read()
            info['drivers'] = result
        except Exception as e:
            info['drivers'] = f"Error: {e}"
        
        try:
            # Configuración IP completa
            print("Obteniendo configuración IP...")
            result = os.popen('ipconfig /all').read()
            info['ipconfig'] = result
        except Exception as e:
            info['ipconfig'] = f"Error: {e}"
        
        try:
            # Direcciones MAC
            print("Obteniendo direcciones MAC...")
            result = os.popen('getmac').read()
            info['mac'] = result
        except Exception as e:
            info['mac'] = f"Error: {e}"
        
        return info
    
    def detect_smtp_server(self, email):
        """
        Detecta automáticamente el servidor SMTP basado en el dominio del correo.
        """
        email_lower = email.lower()
        
        if '@gmail.com' in email_lower:
            return ('smtp.gmail.com', 587)
        elif '@outlook.com' in email_lower or '@hotmail.com' in email_lower or '@live.com' in email_lower:
            return ('smtp-mail.outlook.com', 587)
        elif '@yahoo.com' in email_lower or '@yahoo.es' in email_lower:
            return ('smtp.mail.yahoo.com', 587)
        else:
            # Servidor genérico (puede requerir configuración manual)
            return ('smtp.gmail.com', 587)
    
    def send_email(self, sender_email, sender_password, recipient_email, smtp_server=None, smtp_port=None):
        """
        Envía un correo electrónico con las credenciales Wi-Fi encontradas.
        
        Args:
            sender_email: Correo del remitente
            sender_password: Contraseña del remitente (o App Password para Gmail)
            recipient_email: Correo del destinatario
            smtp_server: Servidor SMTP (se detecta automáticamente si es None)
            smtp_port: Puerto SMTP (se detecta automáticamente si es None)
        """
        try:
            # Detectar servidor SMTP si no se especifica
            if smtp_server is None or smtp_port is None:
                smtp_server, smtp_port = self.detect_smtp_server(sender_email)
            
            # Crear mensaje
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = recipient_email
            msg['Subject'] = f"Análisis Wi-Fi - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            
            # Crear cuerpo del mensaje
            body = "=== ANÁLISIS DE PERFILES WI-FI ===\n\n"
            body += f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            body += "PERFILES Y CONTRASEÑAS:\n"
            body += "-" * 50 + "\n"
            
            if self.results:
                for result in self.results:
                    body += result + "\n"
            else:
                body += "No se encontraron perfiles.\n"
            
            body += "\n" + "-" * 50 + "\n"
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Conectar y enviar
            print(f"Conectando a {smtp_server}:{smtp_port}...")
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            
            print(f"Autenticando como {sender_email}...")
            server.login(sender_email, sender_password)
            
            print(f"Enviando correo a {recipient_email}...")
            text = msg.as_string()
            server.sendmail(sender_email, recipient_email, text)
            server.quit()
            
            print(f"✓ Correo enviado exitosamente a {recipient_email}")
            return True, "Correo enviado exitosamente"
            
        except smtplib.SMTPAuthenticationError as e:
            error_msg = f"Error de autenticación: Verifique su correo y contraseña.\nDetalle: {str(e)}"
            print(f"✗ {error_msg}")
            return False, error_msg
        except smtplib.SMTPConnectError as e:
            error_msg = f"Error de conexión al servidor SMTP: {smtp_server}:{smtp_port}\nDetalle: {str(e)}"
            print(f"✗ {error_msg}")
            return False, error_msg
        except smtplib.SMTPException as e:
            error_msg = f"Error SMTP: {str(e)}"
            print(f"✗ {error_msg}")
            return False, error_msg
        except Exception as e:
            error_msg = f"Error inesperado: {str(e)}"
            print(f"✗ {error_msg}")
            return False, error_msg


class WiFiAnalyzerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Wi-Fi Profile Analyzer")
        self.root.geometry("700x600")
        self.root.resizable(True, True)
        
        self.analyzer = WiFiAnalyzer()
        
        # Frame principal
        main_frame = tk.Frame(root, padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        title_label = tk.Label(main_frame, text="Wi-Fi Profile Analyzer", 
                              font=("Arial", 16, "bold"))
        title_label.pack(pady=10)
        
        # Botón para analizar
        analyze_btn = tk.Button(main_frame, text="Analizar Perfiles Wi-Fi", 
                               command=self.analyze_profiles,
                               bg="#4CAF50", fg="white", font=("Arial", 12),
                               padx=20, pady=10)
        analyze_btn.pack(pady=10)
        
        # Área de texto para resultados
        results_label = tk.Label(main_frame, text="Resultados:", font=("Arial", 10, "bold"))
        results_label.pack(anchor=tk.W, pady=(10, 5))
        
        self.results_text = scrolledtext.ScrolledText(main_frame, height=15, width=80)
        self.results_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Frame para configuración de correo
        email_frame = tk.LabelFrame(main_frame, text="Configuración de Correo", padx=10, pady=10)
        email_frame.pack(fill=tk.X, pady=10)
        
        # Campos de correo
        tk.Label(email_frame, text="Correo remitente:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.sender_entry = tk.Entry(email_frame, width=40)
        self.sender_entry.grid(row=0, column=1, pady=2, padx=5)
        
        tk.Label(email_frame, text="Contraseña:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.password_entry = tk.Entry(email_frame, width=40, show="*")
        self.password_entry.grid(row=1, column=1, pady=2, padx=5)
        tk.Label(email_frame, text="(Para Gmail: usar App Password)", 
                font=("Arial", 8), fg="gray").grid(row=1, column=2, sticky=tk.W, padx=5)
        
        tk.Label(email_frame, text="Correo destinatario:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.recipient_entry = tk.Entry(email_frame, width=40)
        self.recipient_entry.grid(row=2, column=1, pady=2, padx=5)
        
        # Información de servidor detectado
        self.server_label = tk.Label(email_frame, text="", font=("Arial", 8), fg="blue")
        self.server_label.grid(row=3, column=0, columnspan=2, pady=2)
        
        # Botón para enviar correo
        send_email_btn = tk.Button(email_frame, text="Enviar por Correo", 
                                   command=self.send_email,
                                   bg="#2196F3", fg="white", font=("Arial", 10),
                                   padx=15, pady=5)
        send_email_btn.grid(row=4, column=0, columnspan=2, pady=10)
        
        # Actualizar label del servidor cuando cambie el correo
        self.sender_entry.bind('<KeyRelease>', self.update_smtp_info)
        
        # Botón para información adicional
        additional_btn = tk.Button(main_frame, text="Obtener Información Adicional", 
                                  command=self.get_additional_info,
                                  bg="#FF9800", fg="white", font=("Arial", 10),
                                  padx=15, pady=5)
        additional_btn.pack(pady=5)
    
    def update_smtp_info(self, event=None):
        """Actualiza la información del servidor SMTP detectado."""
        sender = self.sender_entry.get().strip()
        if sender:
            smtp_server, smtp_port = self.analyzer.detect_smtp_server(sender)
            self.server_label.config(text=f"Servidor SMTP: {smtp_server}:{smtp_port}")
        else:
            self.server_label.config(text="")
    
    def analyze_profiles(self):
        """Ejecuta el análisis de perfiles Wi-Fi."""
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, "Analizando perfiles Wi-Fi...\n\n")
        self.root.update()
        
        try:
            profiles = self.analyzer.extract_all_passwords()
            
            self.results_text.delete(1.0, tk.END)
            self.results_text.insert(tk.END, "=== RESULTADOS DEL ANÁLISIS ===\n\n")
            self.results_text.insert(tk.END, f"Total de perfiles encontrados: {len(profiles)}\n\n")
            self.results_text.insert(tk.END, "PERFILES Y CONTRASEÑAS:\n")
            self.results_text.insert(tk.END, "-" * 50 + "\n")
            
            if profiles:
                for profile, password in profiles.items():
                    self.results_text.insert(tk.END, f"Perfil: {profile}\n")
                    self.results_text.insert(tk.END, f"Contraseña: {password}\n")
                    self.results_text.insert(tk.END, "-" * 50 + "\n")
            else:
                self.results_text.insert(tk.END, "No se encontraron perfiles Wi-Fi.\n")
            
            messagebox.showinfo("Análisis Completado", 
                              f"Se encontraron {len(profiles)} perfiles Wi-Fi.")
            
        except Exception as e:
            self.results_text.insert(tk.END, f"\nError: {e}")
            messagebox.showerror("Error", f"Error al analizar perfiles: {e}")
    
    def send_email(self):
        """Envía los resultados por correo."""
        sender = self.sender_entry.get().strip()
        password = self.password_entry.get().strip()
        recipient = self.recipient_entry.get().strip()
        
        if not sender or not password or not recipient:
            messagebox.showerror("Error", "Por favor, complete todos los campos de correo.")
            return
        
        try:
            self.results_text.insert(tk.END, "\n\n" + "="*60 + "\n")
            self.results_text.insert(tk.END, "ENVIANDO CORREO...\n")
            self.results_text.insert(tk.END, "="*60 + "\n")
            
            # Detectar servidor SMTP
            smtp_server, smtp_port = self.analyzer.detect_smtp_server(sender)
            self.results_text.insert(tk.END, f"Servidor SMTP detectado: {smtp_server}:{smtp_port}\n")
            self.results_text.insert(tk.END, f"De: {sender}\n")
            self.results_text.insert(tk.END, f"Para: {recipient}\n")
            self.root.update()
            
            success, message = self.analyzer.send_email(sender, password, recipient, smtp_server, smtp_port)
            
            self.results_text.insert(tk.END, f"\n{message}\n")
            self.results_text.see(tk.END)
            self.root.update()
            
            if success:
                messagebox.showinfo("Éxito", f"Correo enviado exitosamente a:\n{recipient}")
            else:
                messagebox.showerror("Error", f"Error al enviar el correo:\n\n{message}")
                
        except Exception as e:
            error_msg = f"Error inesperado: {str(e)}"
            messagebox.showerror("Error", error_msg)
            self.results_text.insert(tk.END, f"\n✗ {error_msg}\n")
            self.results_text.see(tk.END)
    
    def get_additional_info(self):
        """Obtiene información adicional del sistema."""
        try:
            self.results_text.insert(tk.END, "\n\nObteniendo información adicional...\n")
            self.root.update()
            
            info = self.analyzer.get_additional_info()
            
            self.results_text.insert(tk.END, "\n=== INFORMACIÓN ADICIONAL ===\n\n")
            
            if 'interfaces' in info:
                self.results_text.insert(tk.END, "--- Interfaces Wi-Fi ---\n")
                self.results_text.insert(tk.END, info['interfaces'][:500] + "...\n\n")
            
            if 'mac' in info:
                self.results_text.insert(tk.END, "--- Direcciones MAC ---\n")
                self.results_text.insert(tk.END, info['mac'] + "\n\n")
            
            messagebox.showinfo("Información", "Información adicional obtenida.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al obtener información: {e}")


def main():
    """Función principal que inicia la aplicación."""
    root = tk.Tk()
    app = WiFiAnalyzerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

