# core/driver_handler.py
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time

class DriverHandler:
    _driver = None
    _initialized = False

    @classmethod
    def get_driver(cls):
        if not cls._initialized or cls._driver is None:
            print(">>> Membuat instance Chrome baru...")
            cls._driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
            cls._initialized = True
            time.sleep(1)  # kasih napas biar stabil
            return cls._driver

        # Coba tes apakah masih hidup
        try:
            _ = cls._driver.current_url  # ini bakal raise kalau session mati
            print(">>> Menggunakan webdriver yang sudah ada (session masih hidup)")
            return cls._driver
        except Exception as e:
            print(f">>> Session lama mati ({e}), buat instance baru...")
            try:
                cls._driver.quit()  # bersihin kalau masih ada zombie process
            except:
                pass
            cls._driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
            cls._initialized = True
            time.sleep(1)
            return cls._driver

    @classmethod
    def cleanup(cls):
        if cls._driver:
            try:
                cls._driver.quit()
                print(">>> Browser ditutup (cleanup)")
            except:
                pass
            cls._driver = None
            cls._initialized = False