# core/automation.py
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from time import sleep
import os
import glob
import pandas as pd


def login_if_needed(driver, username, password, target_url):
    # Cek dulu URL saat ini
    driver.get(target_url)
    current_url = driver.current_url.lower()
    
    # Kalau sudah di halaman ticket (create atau list), atau bukan halaman login → skip seluruh proses login
    if 'ticket/index' in current_url or 'ticket_list_snt' in current_url or 'login_user/f_login' not in current_url:
        print(f"[{current_url}] → Halaman login tidak terdeteksi, skip login")
        return  # langsung keluar fungsi, ga buang waktu
    
    username_xpath = '//*[@id="p_username"]'
    try:
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, username_xpath))
        )
        driver.find_element(By.XPATH, username_xpath).send_keys(username)
        driver.find_element(By.XPATH, '//*[@id="p_password"]').send_keys(password)
        driver.find_element(By.XPATH, '//*[@id="login-box"]/div/div/form/fieldset/button').click()
        sleep(1.5)

        # Cek OTP kalau muncul
        try:
            WebDriverWait(driver, 8).until(EC.presence_of_element_located((By.XPATH, '//*[@id="p_otp"]')))
            from tkinter import messagebox
            messagebox.showinfo(
                title="Permintaan OTP Terdeteksi",
                message="Silahkan isi OTP di browser lalu tekan Submit.\n\n"
                        "Setelah halaman kembali ke home CBOSS atau dashboard,\n"
                        "tekan tombol OK di sini untuk melanjutkan."
            )
            sleep(2.5)
        except:
            pass

    except:
        pass  # sudah login atau halaman lain

    # Pastikan balik ke halaman ticket/index
    if target_url not in driver.current_url:
        driver.get(target_url)
        sleep(1)


def fill_create_form(driver, row, folder_path, skip_confirm_callback=None):
    """Isi form create ticket setelah 'dipilih' diklik atau langsung ke form"""
    site_id = str(row['site_id'])
    indication = str(row.get('indication', ''))
    trouble = row.get('trouble')
    remark = str(row.get('remark', ''))
    action = str(row.get('action', ''))
    problem_map = str(row.get('problem_map', "LINK TIDAK TERDETEKSI / OFFLINE"))
    trouble_category = row.get('trouble_category')

    # Trouble category pertama
    try:
        tc_el = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="p_ticket_category"]'))
        )
        select = Select(tc_el)
        if pd.isna(trouble) or not trouble:
            select.select_by_index(0)
        else:
            select.select_by_visible_text(str(trouble))
    except:
        print(f"[{site_id}] p_ticket_category tidak ditemukan di create, skip")

    # Action, Indication, Remark (xpath create)
    driver.find_element(By.XPATH, '//*[@id="form_ticket"]/div[1]/div/div/div/div[2]/div/div[3]/div[1]/div/div[3]/textarea').send_keys(action)
    driver.find_element(By.XPATH, '//*[@id="p_indication"]').send_keys(indication)
    driver.find_element(By.XPATH, '//*[@id="form_ticket"]/div[1]/div/div/div/div[2]/div/div[3]/div[1]/div/div[5]/textarea').send_keys(remark)

    sleep(.5)

    # Problem map chosen
    try:
        driver.execute_script(
            "arguments[0].className = 'chosen-container chosen-container-single chosen-container-active chosen-with-drop';",
            driver.find_element(By.XPATH, '//*[@id="p_problem_map_chosen"]')
        )
        pm_input = WebDriverWait(driver, 8).until(
            EC.visibility_of_element_located((By.XPATH, '//*[@id="p_problem_map_chosen"]/div/div/input'))
        )
        pm_input.send_keys(problem_map)
        pm_input.send_keys(Keys.ENTER)
    except:
        print(f"[{site_id}] Problem map chosen gagal di create")
        
    sleep(1)

    # Trouble category kedua
    try:
        tc2_el = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="form_ticket"]/div[1]/div/div/div/div[2]/div/div[3]/div[1]/div/div[10]/select'))
        )
        select = Select(tc2_el)
        if pd.isna(trouble_category) or not trouble_category:
            select.select_by_index(0)
        else:
            select.select_by_visible_text(str(trouble_category))
    except:
        print(f"[{site_id}] Trouble category kedua tidak ditemukan di create")

    # Upload file
    files = sorted(glob.glob(os.path.join(folder_path, f"*{site_id}*")), key=os.path.getmtime, reverse=True)
    if not files:
        from tkinter import messagebox
        messagebox.showerror(
            title="Automation Abort",
            message=f"ERROR: Tidak ada file untuk site_id {site_id}, Mohon cek folder file dan mulai ulang"
        )
        raise FileNotFoundError(f"Tidak ada file untuk site_id {site_id}")

    driver.find_element(By.XPATH, '//*[@id="p_file_1"]').send_keys(files[0])
    if len(files) > 1:
        driver.find_element(By.XPATH, '//*[@id="p_file_2"]').send_keys(files[1])

    # Tampilkan dialog konfirmasi menggunakan messagebox
    from tkinter import messagebox
    messagebox.showinfo("Automation Successful", "Automation selesai, Mohon klik OK untuk Submit New Ticket")

    # === SUBMIT LOGIC BARU (dengan skip confirm) ===
    from tkinter import messagebox
    is_skip = skip_confirm_callback() if skip_confirm_callback else False
    sleep(0.5)  # delay 0.5 detik sebelum submit otomatis
    print(f"[{site_id}] Skip confirm? {is_skip}")

    submit_ticket_xpath = '//*[@id="form_ticket"]/div[2]/div/div/div/input[2]'
    submit_button = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, submit_ticket_xpath))
    )

    if is_skip:
        # sleep(0.5)  # delay 0.5 detik sebelum submit otomatis
        submit_button.click()
        print(f"[{site_id}] Auto Submit (Skip Confirmation) - Create")
    else:
        messagebox.showinfo("Automation Successful", "Automation selesai, Mohon klik OK untuk Submit New Ticket")
        sleep(0.2)
        submit_button.click()
        print(f"[{site_id}] Manual Submit - Create")

    sleep(1)
    # driver.get(url)  # uncomment kalau mau refresh setelah submit

    return "CREATE"


def fill_update_form(driver, row, folder_path, skip_confirm_callback=None):
    site_id = str(row['site_id'])
    trouble = row.get('trouble')
    remark = str(row.get('remark', ''))
    action = str(row.get('action', ''))
    problem_map = str(row.get('problem_map', "LINK TIDAK TERDETEKSI / OFFLINE"))
    trouble_category = row.get('trouble_category')
    nmt_tt = row.get('nmt_tt', '-')  # ambil dari kolom nmt_tt, default "-"

    url_list = "https://cboss.mahaga-pratama.co.id/BB_TICKETING/ticket_list_snt/index"
    driver.get(url_list)
    sleep(1.5)
    
    # Pilih search by SUBSCRIBER_NUMBER
    select = Select(driver.find_element(By.XPATH, '//*[@id="form_inquery_ticket_all"]/div[1]/div[2]/select'))
    select.select_by_value("vSUBSCRIBER_NUMBER")

    # Isi & search
    q_input = driver.find_element(By.XPATH, '//*[@id="p_qvalue1"]')
    q_input.clear()
    q_input.send_keys(site_id)
    driver.find_element(By.XPATH, '//*[@id="form_inquery_ticket_all"]/div[1]/div[5]/input').click()
    sleep(2.0)

    # Cek apakah site_id ada di hasil
    try:
        td_text = driver.find_element(By.XPATH, '//*[@id="table_ticket_all"]/tbody/tr[1]/td[6]').text
        if site_id not in td_text:
            raise ValueError("Site ID tidak ditemukan di hasil pencarian")
    except:
        return f"Ticket untuk {site_id} tidak ditemukan di list"
    
    # Klik link edit/detail (asumsi a[2] adalah edit)
    try:
        edit_link = WebDriverWait(driver, 6).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="table_ticket_all"]/tbody/tr[1]/td[2]/a[2]'))
        )
        edit_link.click()
        sleep(1.8)
    except:
        return "Gagal masuk ke halaman update ticket"

    # ────────────────────────────────────────────────
    # LOGIC BARU: CEK STATUS EKSTERNAL / INTERNAL
    # ────────────────────────────────────────────────
    is_eksternal = False
    try:
        external_el = driver.find_element(By.XPATH, '//*[@id="form_update_ticket"]/div[1]/div/div/div/div[2]/div/div[3]/div[1]/div/div[1]/span/b')
        if "Eksternal" in external_el.text:
            is_eksternal = True
    except:
        pass  # elemen ga ada → berarti masih internal

    skip_category = is_eksternal  # kalau sudah Eksternal → skip category & nmt_tt

    # Trouble category pertama (hanya kalau bukan Eksternal)
    if not skip_category:
        try:
            tc_el = WebDriverWait(driver, 8).until(
                EC.presence_of_element_located((By.XPATH, '//*[@id="p_ticket_category"]'))
            )
            select = Select(tc_el)
            if pd.isna(trouble) or not trouble:
                select.select_by_index(0)
            else:
                select.select_by_visible_text(str(trouble))
        except:
            print(f"[{site_id}] Skip atau gagal isi p_ticket_category di update")

        # Kalau trouble di Excel == "Eksternal" → isi field p_trouble_eks
        if str(trouble).strip() == "Eksternal":
            try:
                trouble_eks_input = WebDriverWait(driver, 6).until(
                    EC.presence_of_element_located((By.XPATH, '//*[@id="p_trouble_eks"]/input'))
                )
                trouble_eks_input.clear()
                trouble_eks_input.send_keys(str(nmt_tt))
                print(f"[{site_id}] Mengisi p_trouble_eks dengan: {nmt_tt}")
            except:
                print(f"[{site_id}] Field p_trouble_eks tidak ditemukan atau gagal diisi")

    # Action & Remark (xpath update) - Indication skip
    driver.find_element(By.XPATH, '//*[@id="form_update_ticket"]/div[1]/div/div/div/div[2]/div/div[3]/div[1]/div/div[4]/textarea').send_keys(action)
    driver.find_element(By.XPATH, '//*[@id="form_update_ticket"]/div[1]/div/div/div/div[2]/div/div[3]/div[1]/div/div[5]/textarea').send_keys(remark)

    sleep(.5)
    
    # Problem map chosen (sama)
    try:
        driver.execute_script(
            "arguments[0].className = 'chosen-container chosen-container-single chosen-container-active chosen-with-drop';",
            driver.find_element(By.XPATH, '//*[@id="p_problem_map_chosen"]')
        )
        pm_input = WebDriverWait(driver, 8).until(
            EC.visibility_of_element_located((By.XPATH, '//*[@id="p_problem_map_chosen"]/div/div/input'))
        )
        pm_input.send_keys(problem_map)
        pm_input.send_keys(Keys.ENTER)
    except:
        print(f"[{site_id}] Problem map gagal di update")
        
    sleep(.5)

    # Trouble category kedua (sama)
    try:
        tc2_el = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="form_update_ticket"]/div[1]/div/div/div/div[2]/div/div[3]/div[1]/div/div[10]/select'))
        )
        select = Select(tc2_el)
        if pd.isna(trouble_category) or not trouble_category:
            select.select_by_index(0)
        else:
            select.select_by_visible_text(str(trouble_category))
    except:
        print(f"[{site_id}] Trouble category kedua gagal di update")

    # Upload file (sama)
    files = sorted(glob.glob(os.path.join(folder_path, f"*{site_id}*")), key=os.path.getmtime, reverse=True)
    if not files:
        from tkinter import messagebox
        messagebox.showerror(
            title="Automation Abort",
            message=f"ERROR: Tidak ada file untuk site_id {site_id}, Mohon cek folder file dan mulai ulang"
        )
        raise FileNotFoundError(f"Tidak ada file untuk site_id {site_id}")

    driver.find_element(By.XPATH, '//*[@id="p_file_1"]').send_keys(files[0])
    if len(files) > 1:
        driver.find_element(By.XPATH, '//*[@id="p_file_2"]').send_keys(files[1])

    # === SUBMIT LOGIC BARU (dengan skip confirm) ===
    from tkinter import messagebox
    is_skip = skip_confirm_callback() if skip_confirm_callback else False
    sleep(0.5)  # delay 0.5 detik sebelum submit otomatis
    print(f"[{site_id}] Skip confirm? {is_skip}")

    submit_ticket_xpath = '//*[@id="form_update_ticket"]/div[2]/div/div/div/input[2]'
    submit_button = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, submit_ticket_xpath))
    )

    if is_skip:
        submit_button.click()
        print(f"[{site_id}] Auto Submit (Skip Confirmation) - Update")
    else:
        messagebox.showinfo("Automation Successful", "Automation selesai, Mohon klik OK untuk Submit Update")
        sleep(0.2)
        submit_button.click()
        print(f"[{site_id}] Manual Submit - Update")

    sleep(1)
    # driver.get(url)

    return "UPDATE"

def fill_and_submit_ticket(driver, row, folder_path, username, password, update_log_callback=None, skip_confirm_callback=None):
    site_id = str(row['site_id'])
    url = "https://cboss.mahaga-pratama.co.id/BB_TICKETING/ticket/index"
    url_update = "https://cboss.mahaga-pratama.co.id/BB_TICKETING/ticket_list_snt/index"

    # Pastikan di halaman yang benar + login kalau perlu
    is_skip = skip_confirm_callback() if skip_confirm_callback else False
    print(f"[{site_id}] Skip confirm? {is_skip}")
    
    login_if_needed(driver, username, password, url)

    # Pilih CUSTOMER
    select = Select(WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, '//*[@id="p_ticket_type"]'))
    ))
    select.select_by_visible_text("CUSTOMER")

    # Klik create
    driver.find_element(By.XPATH, '//*[@id="create"]').click()

    # Pilih search by SUBSCRIBER NUMBER
    select = Select(WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, '//*[@id="form_inquery"]/div[1]/div[2]/select'))
    ))
    select.select_by_value("vsubscriber_number")

    # Isi site_id & ENTER
    input_el = driver.find_element(By.XPATH, '//*[@id="p_qvalue1"]')
    input_el.clear()
    input_el.send_keys(site_id)
    input_el.send_keys(Keys.ENTER)

    has_existing = False
    try:
        status_text = WebDriverWait(driver, 3).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="list_cust_table"]/tbody/tr/td[6]/font'))
        ).text.lower()
        if "pending ticket available" in status_text or "available" in status_text:
            has_existing = True
    except:
        pass

    if has_existing:
        if update_log_callback:
            update_log_callback(f"[{site_id}] → Mode UPDATE (Pending Ticket Available)")
        # Langsung ke halaman list & update
        result = fill_update_form(driver, row, folder_path, skip_confirm_callback)
    else:
        if update_log_callback:
            update_log_callback(f"[{site_id}] → Mode CREATE")
        
        # Cek tombol "dipilih" kalau ada → klik
        try:
            dipilih = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.XPATH, '//*[@id="dipilih"]'))
            )
            dipilih.click()
            sleep(0.5)
        except:
            pass  # kalau ga ada tombolnya, mungkin langsung ke form

        # Lanjut isi form create
        result = fill_create_form(driver, row, folder_path, skip_confirm_callback)

    # Kembali ke halaman awal (opsional, biar siap proses berikutnya)
    driver.get(url)
    sleep(0.5)

    return True, result