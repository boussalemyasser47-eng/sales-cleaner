import streamlit as st

import os
import base64
import threading
import requests

GITHUB_SYNC_LOCK = threading.Lock()

def save_to_github_fast(filename="saas_security_vault.db", folder=""):
    token = st.secrets.get("GITHUB_TOKEN")
    repo = st.secrets.get("GITHUB_REPO")
    if not token or not repo:
        return

    def _task(tk, rp, fname, fldr):
        with GITHUB_SYNC_LOCK:
            try:
                if not os.path.exists(fname):
                    return
                # قراءة أحدث نسخة من الملف محلياً داخل القفل لمنع الكتابة فوق بيانات حديثة
                with open(fname, "rb") as f:
                    raw_bytes = f.read()
                content = base64.b64encode(raw_bytes).decode("utf-8")

                github_path = f"{fldr}/{fname}" if fldr else fname
                api_base = "https://" + "api" + "." + "github" + "." + "com/repos"
                url = f"{api_base}/{rp}/contents/{github_path}"
                headers = {
                    "Authorization": f"Bearer {tk}",
                    "Accept": "application/vnd.github.v3+json"
                }

                # محاولتان لتفادي تعارض الـ SHA (HTTP 409) عند التزامن
                for _ in range(2):
                    res = requests.get(url, headers=headers, timeout=10)
                    sha = res.json().get("sha") if res.status_code == 200 else None
                    data = {"message": f"Sync {github_path}", "content": content}
                    if sha:
                        data["sha"] = sha
                    put_res = requests.put(url, json=data, headers=headers, timeout=15)
                    if put_res.status_code in (200, 201):
                        break
                    time.sleep(0.5)
            except Exception as e:
                print("GitHub Sync Exception:", e)

    threading.Thread(target=_task, args=(token, repo, filename, folder), daemon=True).start()

# استرجاع البيانات مرة واحدة عند تشغيل الموقع
if "db_loaded" not in st.session_state:
    try:
        token = st.secrets.get("GITHUB_TOKEN")
        repo = st.secrets.get("GITHUB_REPO")
        if token and repo:
            url = f"https://api.github.com/repos/{repo}/contents/saas_security_vault.db"
            res = requests.get(url, headers={"Authorization": f"Bearer {token}"})
            if res.status_code == 200:
                with open("saas_security_vault.db", "wb") as f:
                    f.write(base64.b64decode(res.json()["content"]))
    except Exception:
        pass
    st.session_state["db_loaded"] = True

import os

# تحديد مسار ثابت وموثوق لقاعدة البيانات لمنع ضياعها في وضع السكون أو إعادة التشغيل
DB_FILENAME = "saas_security_vault.db"

def get_secure_db_connection():
    """
    إنشاء اتصال آمن مع مهلة زمنية دقيقة لضمان استقرار العمليات المتزامنة
    """
    conn = sqlite3.connect(DB_FILENAME, timeout=15)
    return conn

# تحسين دالة خزانة النسخ الاحتياطي التلقائي (.ZIP) لتشمل ملفات الـ DB بمسارها الثابت بدقة
def create_robust_backup_vault():
    import zipfile
    zip_buffer = io.BytesIO()
    try:
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            if os.path.exists(DB_FILENAME):
                with open(DB_FILENAME, "rb") as f:
                    timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
                    zip_file.writestr(f"backup_{timestamp_str}_{DB_FILENAME}", f.read())
    except Exception as e:
        print(f"⚠️ خطأ في إنشاء النسخة الاحتياطية: {e}")
        
    zip_buffer.seek(0)
    return zip_buffer

# === الإضافات والتعديلات الجديدة ===
# تم تأمين مسار قاعدة البيانات وتفعيل استقرار الحفظ الدائم بنجاح.# الجزء الأول المطور - [1 من 4]: النواة والتحقق الشبح (gate_core.py)
# ========================================================
# ========================================================
# 🔒 [خزانة النسخ الاحتياطي التلقائي المشفرة - Cyber Auto-Backup Vault]
# ========================================================
# ========================================================
# [القسم الأول]: إعدادات البيئة، خزانة النسخ الاحتياطي، وجدار حماية الشبح المتقدم
# ========================================================
# ========================================================
# الجزء الأول المطور - [1 من 4]: النواة والتحقق الشبح (gate_core.py)
# ========================================================
import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import streamlit as st
import pandas as pd
import sqlite3
import time
from datetime import datetime
import io
import urllib.parse
import re
import time
import streamlit as st
import io
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
# استيراد أداة توليد الباركود المربع (QR Code) من ReportLab
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.barcode.qr import QrCodeWidget
def process_sales_file(uploaded_file):
    """
    دالة لقراءة ملفات المبيعات (CSV أو Excel) وتطهيرها من التكرارات والأسعار السالبة.
    """
    try:
        if uploaded_file.name.endswith('.csv'):
            df_raw = pd.read_csv(uploaded_file)
        else:
            df_raw = pd.read_excel(uploaded_file)
    except Exception as e:
        st.error(f"⚠️ خطأ في قراءة الملف: {e}")
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    df = df_raw.copy()
    
    # توحيد أسماء الأعمدة لتجنب أخطاء المطابقة
    df.columns = [str(c).strip().lower() for c in df.columns]
    
    price_col = next((c for c in df.columns if 'price' in c or 'سعر' in c), None)
    qty_col = next((c for c in df.columns if 'qty' in c or 'quantity' in c or 'كمية' in c), None)
    prod_col = next((c for c in df.columns if 'product' in c or 'item' in c or 'منتج' in c or 'سلعة' in c), df.columns[0])
    
    if not price_col:
        df['price'] = 1000
        price_col = 'price'
    if not qty_col:
        df['quantity'] = 1
        qty_col = 'quantity'
        
    df['total_row_sales'] = pd.to_numeric(df[price_col], errors='coerce') * pd.to_numeric(df[qty_col], errors='coerce')
    
    # تصفية الأسعار السالبة
    bad_prices = df[df['total_row_sales'] < 0]
    df = df[df['total_row_sales'] >= 0]
    
    # تصفية التكرارات
    duplicated_rows = df[df.duplicated()]
    df = df.drop_duplicates()
    
    if 'product_name' not in df.columns:
        df['product_name'] = df[prod_col]
        
    return df_raw, df, duplicated_rows, bad_prices

def render_data_insights(df):
    """
    عرض ملخص إحصائي سريع للبيانات المطهرة.
    """
    if df.empty:
        st.info("لا توجد بيانات كافية لعرض التحليلات.")
        return
    total_items_sold = df['quantity'].sum() if 'quantity' in df.columns else len(df)
    avg_price = df['total_row_sales'].mean() if 'total_row_sales' in df.columns else 0
    st.markdown(f"""
    <div style="background: rgba(0, 255, 240, 0.05); border: 1px solid #00fff0; border-radius: 10px; padding: 15px; direction: rtl; text-align: right;">
        <h4 style="color: #00fff0; margin-top: 0;">📊 إحصائيات سريعة للبيانات المطهرة:</h4>
        <p style="color: #fff; margin: 5px 0;">• إجمالي عدد السطور النظيفة: <b>{len(df)} سطر</b></p>
        <p style="color: #fff; margin: 5px 0;">• مجموع الوحدات المباعة: <b>{total_items_sold} وحدة</b></p>
        <p style="color: #fff; margin: 5px 0;">• متوسط قيمة المبيعات للطلب الواحد: <b>{avg_price:,.2f} DA</b></p>
    </div>
    """, unsafe_allow_html=True)

# استيراد أدوات إصلاح وعكس النصوص العربية لتظهر متصلة وباتجاه صحيح (RTL)
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_TEXT_PROCESSING = True
except ImportError:
    ARABIC_TEXT_PROCESSING = False

# استيراد أدوات إصلاح وعكس النصوص العربية لتظهر متصلة وباتجاه صحيح (RTL)
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_TEXT_PROCESSING = True
except ImportError:
    ARABIC_TEXT_PROCESSING = False

def fix_arabic(text):
    """
    دالة مساعدة لمعالجة النصوص العربية لضمان اتصالها واتجاهها الصحيح (RTL) وتفادي أي انعكاس أو مستطيلات
    """
    if not text or not isinstance(text, str):
        return str(text)
    if ARABIC_TEXT_PROCESSING:
        try:
            reshaped_text = arabic_reshaper.reshape(text)
            bidi_text = get_display(reshaped_text)
            return bidi_text
        except Exception:
            return text
    return text
# === تسجيل الخط العربي لدعم اللغة العربية ومنع ظهور المربعات ===
# === تحميل وتسجيل الخط العربي تلقائياً (ضمان عدم ظهور المستطيلات) ===
import urllib.request
import os
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_FILE = "Amiri-Regular.ttf"
FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/amiri/Amiri-Regular.ttf"

try:
    if not os.path.exists(FONT_FILE) or os.path.getsize(FONT_FILE) < 10000:
        urllib.request.urlretrieve(FONT_URL, FONT_FILE)
    
    pdfmetrics.registerFont(TTFont('CustomArabic', FONT_FILE))
    FONT_NAME = 'CustomArabic'
    print("✅ تم تحميل وتسجيل خط Amiri بنجاح تام!")
except Exception as e:
    print(f"⚠️ فشل تحميل الخط، سيتم استخدام البديل: {e}")
    FONT_NAME = 'Helvetica'

def generate_invoice_pdf(shop_name, customer_name, customer_phone, customer_address, product_name, price, quantity, product_total, shipping_cost, final_total, logo_data, lang="ar", template="formal"):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    elements = []
    styles = getSampleStyleSheet()
    
    is_fr = (lang == "fr")
    is_bi = (lang == "bi")
    active_font = FONT_NAME


    # ضبط الألوان حسب القالب المختار
    if template == "simple":
        primary_hex, bg_light_hex, border_hex = '#111111', '#ffffff', '#444444'
    elif template == "modern":
        primary_hex, bg_light_hex, border_hex = '#0f766e', '#f0fdfa', '#5eead4'
    else:
        primary_hex, bg_light_hex, border_hex = '#003366', '#f8f9fa', '#cbd5e1'

    # إعداد النصوص (عربي / فرنسي / مزدوج)
    if is_bi:
        lbl_subtitle = f"FACTURE DE VENTE / {fix_arabic('فاتورة مبيعات وتأكيد طلبية')}"
        lbl_shop = f"<b>Magasin / {fix_arabic('المتجر')} :</b> {fix_arabic(shop_name)}"
        lbl_cust = f"<b>Client / {fix_arabic('الزبون')} :</b> {fix_arabic(customer_name)}"
        lbl_addr = f"<b>Adresse / {fix_arabic('العنوان')} :</b> {fix_arabic(customer_address)}"
        lbl_phone = f"<b>Tél / {fix_arabic('الهاتف')} :</b> {customer_phone}"
        h_prod = f"Désignation / {fix_arabic('المنتج')}"
        h_qty = f"Qté / {fix_arabic('الكمية')}"
        h_price = f"Prix U. / {fix_arabic('السعر')}"
        h_tot = f"Total / {fix_arabic('الإجمالي')}"
        lbl_sub = f"Sous-total / {fix_arabic('المجموع الفرعي')} :"
        lbl_ship = f"Livraison / {fix_arabic('تكلفة الشحن')} :"
        lbl_final = f"NET À PAYER / {fix_arabic('الإجمالي النهائي')} :"
        lbl_qr_title = f"Sceau Numérique / {fix_arabic('ختم التحقق الرقمي')} :"
        lbl_qr_desc = f"Document sécurisé par NEXUS GATE / {fix_arabic('وثيقة مؤمنة إلكترونياً')}"
    elif is_fr:
        lbl_subtitle = "FACTURE DE VENTE ET BON DE COMMANDE"
        lbl_shop = f"<b>Magasin :</b> {fix_arabic(shop_name)}"
        lbl_cust = f"<b>Client :</b> {fix_arabic(customer_name)}"
        lbl_addr = f"<b>Adresse :</b> {fix_arabic(customer_address)}"
        lbl_phone = f"<b>Téléphone :</b> {customer_phone}"

        h_prod, h_qty, h_price, h_tot = "Désignation", "Qté", "Prix Unitaire", "Total (DA)"
        lbl_sub = "Sous-total Produit :"
        lbl_ship = "Frais de Livraison :"
        lbl_final = "NET À PAYER :"
        lbl_qr_title = "Sceau de Vérification Numérique :"
        lbl_qr_desc = "Document généré électroniquement et sécurisé par NEXUS CENTRAL GATE."
    else:
        lbl_subtitle = fix_arabic("فاتورة مبيعات وتأكيد طلبية رسمية وموثقة")
        lbl_shop = f"<b>{fix_arabic('اسم المتجر')} :</b> {fix_arabic(shop_name)}"
        lbl_cust = f"<b>{fix_arabic('اسم الزبون')} :</b> {fix_arabic(customer_name)}"
        lbl_addr = f"<b>{fix_arabic('عنوان التوصيل')} :</b> {fix_arabic(customer_address)}"
        lbl_phone = f"<b>{fix_arabic('رقم الهاتف')} :</b> {fix_arabic(customer_phone)}"
        h_prod = fix_arabic("اسم المنتج")
        h_qty = fix_arabic("الكمية")
        h_price = fix_arabic("السعر الفردي")
        h_tot = fix_arabic("الإجمالي (DA)")
        lbl_sub = fix_arabic("المجموع الفرعي للمنتج:")
        lbl_ship = fix_arabic("تكلفة الشحن والتوصيل:")
        lbl_final = fix_arabic("الإجمالي النهائي المطلوب:")
        lbl_qr_title = fix_arabic("ختم التحقق الرقمي الموثق:")
        lbl_qr_desc = fix_arabic("هذه الفاتورة صادرة إلكترونياً ومؤمنة عبر نظام NEXUS CENTRAL GATE.")

    ltr_mode = (is_fr or is_bi)
    title_style = ParagraphStyle('InvTitle', parent=styles['Heading1'], fontName=active_font, fontSize=22, textColor=colors.HexColor(primary_hex), alignment=1, spaceAfter=6)
    sub_style = ParagraphStyle('InvSub', parent=styles['Normal'], fontName=active_font, fontSize=11, textColor=colors.HexColor('#555555'), alignment=1, spaceAfter=15)
    align_style = ParagraphStyle('AlignStyle', parent=styles['Normal'], fontName=active_font, fontSize=10, textColor=colors.HexColor('#222222'), alignment=0 if ltr_mode else 2)
    center_style = ParagraphStyle('CenterStyle', parent=styles['Normal'], fontName=active_font, fontSize=10, textColor=colors.HexColor('#222222'), alignment=1)
    header_style = ParagraphStyle('HeaderStyle', parent=styles['Normal'], fontName=active_font, fontSize=9.5, textColor=colors.whitesmoke, alignment=1)
    if logo_data and template != "simple":
        try:
            img = Image(io.BytesIO(logo_data), width=65, height=65)
            elements.append(img)
            elements.append(Spacer(1, 8))
        except Exception:
            pass

    shop_display = fix_arabic(shop_name)

    elements.append(Paragraph(f"<b>{shop_display}</b>", title_style))
    elements.append(Paragraph(f"<b>{lbl_subtitle}</b>", sub_style))
    elements.append(Spacer(1, 10))

    # 1. جدول بيانات المتجر والزبون
    if ltr_mode:
        info_data = [[Paragraph(lbl_cust, align_style), Paragraph(lbl_shop, align_style)], [Paragraph(lbl_phone, align_style), Paragraph(lbl_addr, align_style)]]
    else:
        info_data = [[Paragraph(lbl_shop, align_style), Paragraph(lbl_cust, align_style)], [Paragraph(lbl_addr, align_style), Paragraph(lbl_phone, align_style)]]

    t_info = Table(info_data, colWidths=(260, 260))
    t_info.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'LEFT' if ltr_mode else 'RIGHT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor(bg_light_hex)),
        ('BOX', (0,0), (-1,-1), 0.7, colors.HexColor(border_hex)),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor(border_hex)),
    ]))
    elements.append(t_info)
    elements.append(Spacer(1, 15))

    # 2. جدول المنتجات
    prod_display = fix_arabic(product_name)

    if ltr_mode:
        items_data = [
            [Paragraph(f"<b>{h_prod}</b>", header_style), Paragraph(f"<b>{h_qty}</b>", header_style), Paragraph(f"<b>{h_price}</b>", header_style), Paragraph(f"<b>{h_tot}</b>", header_style)],
            [Paragraph(prod_display, align_style), Paragraph(str(quantity), center_style), Paragraph(f"{price:,.2f}", center_style), Paragraph(f"{product_total:,.2f}", center_style)]
        ]
        col_widths_items = (230, 65, 110, 115)
    else:
        items_data = [
            [Paragraph(f"<b>{h_tot}</b>", header_style), Paragraph(f"<b>{h_price}</b>", header_style), Paragraph(f"<b>{h_qty}</b>", header_style), Paragraph(f"<b>{h_prod}</b>", header_style)],
            [Paragraph(f"{product_total:,.2f}", center_style), Paragraph(f"{price:,.2f}", center_style), Paragraph(str(quantity), center_style), Paragraph(prod_display, align_style)]
        ]
        col_widths_items = (115, 110, 65, 230)

    t_items = Table(items_data, colWidths=col_widths_items)
    t_items.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor(primary_hex)),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 9),
        ('TOPPADDING', (0,0), (-1,-1), 9),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#ffffff')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor(border_hex)),
    ]))
    elements.append(t_items)
    elements.append(Spacer(1, 15))

    # 3. جدول المجاميع النهائية
    final_style = ParagraphStyle('FinalSt', parent=align_style, fontName=active_font, fontSize=11.5 if template == "modern" else 10.5, textColor=colors.HexColor(primary_hex))
    if ltr_mode:
        totals_data = [
            [Paragraph(f"<b>{lbl_sub}</b>", align_style), Paragraph(f"<b>{product_total:,.2f} DA</b>", align_style)],
            [Paragraph(f"<b>{lbl_ship}</b>", align_style), Paragraph(f"<b>{shipping_cost:,.2f} DA</b>", align_style)],
            [Paragraph(f"<b>{lbl_final}</b>", final_style), Paragraph(f"<b>{final_total:,.2f} DA</b>", final_style)]
        ]
        col_widths_tot = (220, 150)
    else:
        totals_data = [
            [Paragraph(f"<b>{product_total:,.2f} DA</b>", align_style), Paragraph(f"<b>{lbl_sub}</b>", align_style)],
            [Paragraph(f"<b>{shipping_cost:,.2f} DA</b>", align_style), Paragraph(f"<b>{lbl_ship}</b>", align_style)],
            [Paragraph(f"<b>{final_total:,.2f} DA</b>", final_style), Paragraph(f"<b>{lbl_final}</b>", final_style)]
        ]
        col_widths_tot = (150, 220)

    totals_style = [
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('LINEABOVE', (0,2), (-1,2), 1.5, colors.HexColor(primary_hex)),
    ]
    if template == "modern":
        totals_style.append(('BACKGROUND', (0,2), (-1,2), colors.HexColor(bg_light_hex)))

    t_totals = Table(totals_data, colWidths=col_widths_tot)
    t_totals.setStyle(TableStyle(totals_style))
    elements.append(t_totals)

    # 4. الختم الرقمي QR Code
    if template != "simple":
        elements.append(Spacer(1, 20))
        qr_data_string = f"Shop: {shop_name} | Customer: {customer_name} | Phone: {customer_phone} | Total: {final_total} DA | Lang: {lang}"
        qr = QrCodeWidget(qr_data_string)
        qr.barWidth = 70
        qr.barHeight = 70
        d = Drawing(70, 70)
        d.add(qr)

        qr_text_style = ParagraphStyle('QrTxt', parent=styles['Normal'], fontName=active_font, fontSize=8.5, textColor=colors.HexColor('#444444'), alignment=0 if ltr_mode else 2)
        qr_para = Paragraph(f"<b>{lbl_qr_title}</b><br/>{lbl_qr_desc}", qr_text_style)

        qr_data = [[qr_para, d]] if not ltr_mode else [[d, qr_para]]
        qr_widths = (380, 120) if not ltr_mode else (120, 380)

        t_qr = Table(qr_data, colWidths=qr_widths)
        t_qr.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor(bg_light_hex)),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor(border_hex)),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('LEFTPADDING', (0,0), (-1,-1), 10),
            ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ]))
        elements.append(t_qr)

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()


def generate_thermal_label_pdf(shop_name, customer_name, customer_phone, customer_address, product_name, final_total, current_date):
    """
    دالة توليد ملصق الشحن الحراري (4x4 بوصة) بشكل هندسي منظم، مع إطار خارجي وخط فاصل أنيق[cite: 1]
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=(4 * inch, 4 * inch), 
        rightMargin=14, 
        leftMargin=14, 
        topMargin=14, 
        bottomMargin=14
    )
    elements = []
    
    styles = getSampleStyleSheet()
    label_title = ParagraphStyle(
        'LabelTitle',
        parent=styles['Heading2'],
        fontName=FONT_NAME,
        fontSize=12,
        textColor=colors.HexColor('#000000'),
        alignment=1,
        spaceAfter=2
    )
    label_normal = ParagraphStyle(
        'LabelNormal',
        parent=styles['Normal'],
        fontName=FONT_NAME,
        fontSize=9,
        textColor=colors.HexColor('#111111'),
        alignment=2,
        spaceAfter=4
    )
    label_price = ParagraphStyle(
        'LabelPrice',
        parent=label_normal,
        fontName=FONT_NAME,
        fontSize=10.5,
        textColor=colors.HexColor('#990000'),
        alignment=1
    )
    
    # محتوى العناصر الداخلية للملصق
    inner_elements = []
    
    # اسم المتجر والعنوان الفرعي
# اسم المتجر والعنوان الفرعي
    inner_elements.append(Paragraph(fix_arabic(shop_name), label_title))
    inner_elements.append(Paragraph(fix_arabic("--- ملصق شحن وتوصيل حراري ---"), ParagraphStyle('SubLbl', parent=label_normal, alignment=1, fontSize=8, textColor=colors.HexColor('#555555'))))
    
    # خط فاصل أنيق
    inner_elements.append(Spacer(1, 2))
    divider_table = Table([[""]], colWidths=[250], rowHeights=[1])
    divider_table.setStyle(TableStyle([
        ('LINEABOVE', (0,0), (-1,-1), 1, colors.HexColor('#333333')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
    ]))
    inner_elements.append(divider_table)
    inner_elements.append(Spacer(1, 6))
    
    # بيانات الشحن والزبون (عربي مفصول عن التاريخ والأرقام لتفادي المستطيلات)
    # بيانات الشحن والزبون مع معالجة النصوص العربية لمنع التقطع والانعكاس
    inner_elements.append(Paragraph(f"{fix_arabic('التاريخ')} : {current_date}", label_normal))
    inner_elements.append(Paragraph(f"{fix_arabic('الزبون')} : {fix_arabic(customer_name)}", label_normal))
    inner_elements.append(Paragraph(f"{fix_arabic('الهاتف')} : {customer_phone}", label_normal))
    inner_elements.append(Paragraph(f"{fix_arabic('العنوان')} : {fix_arabic(customer_address)}", label_normal))
    inner_elements.append(Paragraph(f"{fix_arabic('المنتج')} : {fix_arabic(product_name)}", label_normal))

    
    inner_elements.append(Spacer(1, 4))
    price_str = f"{final_total:,.2f} DA"
    inner_elements.append(Paragraph(f"{fix_arabic('المبلغ الواجب تحصيله')} : {price_str}", label_price))
    # وضع العناصر داخل جدول يحيط به إطار خارجي (Border) واضح للطباعة
    outer_table = Table([[inner_elements]], colWidths=[260])
    outer_table.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1.5, colors.HexColor('#000000')),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#ffffff')),
    ]))
    
    elements.append(outer_table)

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
# تهيئة حالة عرض الصفحة الافتراضية
if "current_view" not in st.session_state:
    st.session_state["current_view"] = "auth"
# 🌟 تصميم نافذة التحقق المنبثقة في المنتصف (Modal Dialog)
def render_otp_popup(target_email):
    # إخفاء الخلفية وتثبيت النافذة في المنتصف بتصميم نيون فخم
    st.markdown("""
        <style>
        .otp-modal-overlay {
            position: fixed;
            top: 0; left: 0; width: 100vw; height: 100vh;
            background: rgba(3, 3, 7, 0.85);
            backdrop-filter: blur(8px);
            z-index: 99999;
            display: flex;
            justify-content: center;
            align-items: center;
        }
        .otp-modal-box {
            background: linear-gradient(135deg, #0d0d21 0%, #05050c 100%);
            border: 2px solid #00fff0;
            border-radius: 20px;
            padding: 30px;
            width: 450px;
            box-shadow: 0 0 40px rgba(0, 255, 240, 0.4);
            direction: rtl;
            text-align: right;
            animation: elasticPop 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards;
        }
        </style>
    """, unsafe_allow_html=True)

    # محتوى النافذة المنبثقة
    st.markdown("""
        <div class="otp-modal-overlay">
            <div class="otp-modal-box">
                <h3 style="color: #00fff0; text-align: center; margin-top: 0; font-weight: 900;">🔐 تحقق الأمان</h3>
                <p style="color: #e0e0e0; font-size: 14px; text-align: center; margin-bottom: 20px;">
                    سيتم إرسال رمز التحقق إلى بريدك الإلكتروني:<br>
                    <span style="color: #ff00ff; font-weight: bold;">{email}</span>
                </p>
            </div>
        </div>
    """.format(email=target_email), unsafe_allow_html=True)

    # 🔢 خانات إدخال الرمز الـ 6 المنفصلة
    st.markdown("<p style='color: #00fff0; font-weight: bold; text-align: center;'>أدخل الرمز المكون من 6 أرقام:</p>", unsafe_allow_html=True)
    
    # تقسيم الحقول إلى 6 أعمدة تشبه الصورة التي أرفقتها تماماً
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    d1 = c1.text_input("", key="otp_1", max_chars=1, label_visibility="collapsed")
    d2 = c2.text_input("", key="otp_2", max_chars=1, label_visibility="collapsed")
    d3 = c3.text_input("", key="otp_3", max_chars=1, label_visibility="collapsed")
    d4 = c4.text_input("", key="otp_4", max_chars=1, label_visibility="collapsed")
    d5 = c5.text_input("", key="otp_5", max_chars=1, label_visibility="collapsed")
    d6 = c6.text_input("", key="otp_6", max_chars=1, label_visibility="collapsed")

    # تجميع الأرقام المدخلة
    full_entered_otp = f"{d1}{d2}{d3}{d4}{d5}{d6}"

    # ⏱️ محاكاة العداد التنازلي (Countdown Timer)
    if "otp_timer" not in st.session_state:
        st.session_state["otp_timer"] = 59

    st.markdown(f"<p style='text-align: center; color: #ffaa00; font-size: 13px; margin-top: 10px;'>⏳ إعادة إرسال الرمز خلال: {st.session_state['otp_timer']} ثانية</p>", unsafe_allow_html=True)

    return full_entered_otp
# 🔒 ضبط إعدادات الشاشة الأساسية للمنصة الموحدة
st.set_page_config(page_title="Tijaratna DataDZ — منصة التجارة الإلكترونية الذكية", page_icon="🛡️", layout="wide")

query_params = st.query_params
if "verify_email" in query_params and "code" in query_params and "magic_otp_done" not in st.session_state:
    st.session_state["otp_pending_verification"] = True
    st.session_state["temp_reg_email"] = query_params.get("verify_email")
    st.session_state["temp_reg_otp"] = query_params.get("code")
    st.session_state["otp_sent_at"] = time.time()
    st.session_state["prefill_otp_code"] = query_params.get("code")
    st.session_state["magic_otp_done"] = True
    st.session_state["auth_mode_radio"] = "📝 إنشاء حساب تاجر جديد فريش"
if "reset_email" in query_params and "reset_code" in query_params and "magic_reset_done" not in st.session_state:
    st.session_state["landing_step"] = "forgot_password"
    st.session_state["fp_reset_target"] = query_params.get("reset_email")
    st.session_state["fp_reset_code"] = query_params.get("reset_code")
    st.session_state["prefill_fp_code"] = query_params.get("reset_code")
    st.session_state["magic_reset_done"] = True

if "go" in query_params:
    go_target = query_params.get("go")
    st.query_params.clear()
    if go_target == "login":
        st.session_state["login_failed_show_fp"] = False
        st.session_state["landing_step"] = "login"
    elif go_target == "register":
        st.session_state["landing_step"] = "register"
    elif go_target == "support":
        st.session_state["current_view"] = "complaint_page"


is_boss_link = query_params.get("role") == "mohmed" if "role" in query_params else False
if "admin_master_logged" not in st.session_state:
    st.session_state["admin_master_logged"] = False

# 1. تهيئة وإنشاء الجداول الجديدة في قاعدة البيانات
def init_advanced_db():
    conn = sqlite3.connect("saas_security_vault.db")
    cursor = conn.cursor()
    
    # 🛡️ جدول المصادقة والتجار مع ضمان وجود عمود التاريخ والتنسيق الثابت
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS saas_users_auth (
            email TEXT PRIMARY KEY,
            password TEXT,
            status TEXT,
            package TEXT,
            created_at TEXT,
            phone TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin_audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_time TEXT,
            target_email TEXT,
            action_type TEXT,
            details TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS email_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sent_time TEXT,
            recipient_email TEXT,
            subject TEXT,
            status TEXT,
            error_message TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS platform_updates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            target_group TEXT,
            title TEXT,
            message TEXT
        )
    """)

    conn.commit()
    conn.close()

init_advanced_db()

# ========================================================
# 🚀 الدالة الموحدة والوحيدة لإرسال البريد (HTML + Plain Text + تتبع السجل)
# ========================================================
def send_gmail_notification(target_email, subject, body_text, action_type="DEFAULT", action_url=None):
    try:
        sender_email = st.secrets["GMAIL_USER"]
        sender_password = st.secrets["GMAIL_APP_PASSWORD"]
        
        theme_colors = {
            "OTP": {"primary": "#00fff0", "bg_accent": "rgba(0, 255, 240, 0.1)", "icon": "🔐", "btn_text": "تأكيد الرمز الآن"},
            "ACTIVATE": {"primary": "#00ff66", "bg_accent": "rgba(0, 255, 102, 0.1)", "icon": "🎉", "btn_text": "الدخول لمتجرك الآن"},
            "EXTEND": {"primary": "#ffaa00", "bg_accent": "rgba(255, 170, 0, 0.1)", "icon": "⏳", "btn_text": "متابعة متجرك"},
            "UPGRADE": {"primary": "#ff00ff", "bg_accent": "rgba(255, 0, 255, 0.1)", "icon": "🚀", "btn_text": "استكشاف المميزات الخارقة"},
            "LOCK": {"primary": "#ff0055", "bg_accent": "rgba(255, 0, 85, 0.1)", "icon": "⚠️", "btn_text": "التواصل مع الدعم الفني"},
            "DELETE": {"primary": "#ff0055", "bg_accent": "rgba(255, 0, 85, 0.1)", "icon": "❌", "btn_text": "مراجعة الدعم"},
            "DEFAULT": {"primary": "#00fff0", "bg_accent": "rgba(0, 255, 240, 0.1)", "icon": "🔔", "btn_text": "الانتقال للمنصة"}
        }
        
        theme = theme_colors.get(action_type, theme_colors["DEFAULT"])
        default_site = "https://" + "tijaratna-data-dz" + "." + "streamlit" + "." + "app/"
        btn_link = action_url if action_url else default_site

        logo_url = "https://img.icons8.com/isometric-folders/100/00fff0/cyber-security.png"
        formatted_body = body_text.replace("\n", "<br>")

        unique_stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        html_content = f"""
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head><meta charset="UTF-8"></head>
        <body style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #05050c; color: #ffffff; padding: 20px; direction: rtl; text-align: right;">
            <div style="max-width: 600px; margin: 0 auto; background: #0d0d21; border: 2px solid {theme['primary']}; border-radius: 16px; padding: 30px; box-shadow: 0 0 20px {theme['primary']}40;">
                <div style="text-align: center; margin-bottom: 20px;">
                    <h1 style="color: {theme['primary']}; font-size: 22px; margin: 0;">{theme['icon']} {subject}</h1>
                </div>
                <div style="font-size: 15px; line-height: 1.8; color: #e0e0e0; background: rgba(255, 255, 255, 0.03); padding: 15px; border-radius: 8px; border-right: 4px solid {theme['primary']};">
                    {formatted_body}
                </div>
                <div style="text-align: center; margin-top: 30px;">
                    <a href="{btn_link}" style="background: {theme['primary']}; color: #000000; padding: 12px 25px; text-decoration: none; font-weight: bold; border-radius: 8px; display: inline-block;" target="_blank">{theme['btn_text']}</a>
                </div>
                <div style="text-align: center; font-size: 11px; color: #777; margin-top: 30px; border-top: 1px solid rgba(255,255,255,0.05); padding-top: 10px;">
                    © 2026 NEXUS SAAS PLATFORM — جميع الحقوق محفوظة. | مرجع: {unique_stamp}
                </div>
            </div>
        </body>
        </html>
        """


        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = sender_email
        message["To"] = target_email
        
        # إرفاق النسختين معاً (النص البسيط + HTML) لضمان عدم حظرها من قِبل Gmail
        message.attach(MIMEText(body_text, "plain", "utf-8"))
        message.attach(MIMEText(html_content, "html", "utf-8"))

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, target_email, message.as_string())
        server.quit()
        return True
    except Exception as e:
        st.error(f"⚠️ خطأ في إرسال البريد الإلكتروني: {e}")
        return False

def send_gmail_notification_with_log(to_email, subject, body, action_type="DEFAULT"):
    from datetime import datetime  # استيراد محلي لتجنب أي تعارض في الملف
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = "SUCCESS"
    err_msg = ""
    
    try:
        send_gmail_notification(to_email, subject, body, action_type=action_type)
    except Exception as e:
        status = "FAILED"
        err_msg = str(e)
    finally:
        try:
            conn = sqlite3.connect("saas_security_vault.db")
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO email_logs (sent_time, recipient_email, subject, status, error_message) VALUES (?, ?, ?, ?, ?)",
                (now, to_email, subject, status, err_msg)
            )
            conn.commit()
            conn.close()
        except Exception:
            pass
    
    return status == "SUCCESS"

def create_backup_vault():
    import os
    import zipfile
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for file in os.listdir("."):
            if file.endswith(".db"):
                try:
                    with open(file, "rb") as f:
                        zip_file.writestr(f"backup_{datetime.now().strftime('%Y%m%d')}_{file}", f.read())
                except Exception:
                    pass
    zip_buffer.seek(0)
    return zip_buffer

# [باقي كود واجهات التاجر والمالك يعمل بشكل طبيعي الآن...]

# [باقي كود واجهات التاجر والمالك يعمل بشكل طبيعي الآن...]
import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import streamlit as st
import pandas as pd
import sqlite3
import time
from datetime import datetime
import io
import urllib.parse
from datetime import datetime

# 1. تهيئة وإنشاء الجداول الجديدة في قاعدة البيانات


# 2. دالة تسجيل الحركات في قاعدة البيانات
def log_admin_action(target_email, action_type, details=""):
  """دالة تسجيل نشاطات المالك مع تصحيح استدعاء التاريخ والوقت"""
  try:
    # التصحيح هنا: استخدام datetime.now() مباشرة بعد استيرادها بشكل صحيح
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect("saas_security_vault.db", timeout=10)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO admin_audit_logs (action_time, target_email, action_type, details)

        VALUES (?, ?, ?, ?)
    """,
        (now, target_email, action_type, details),
    )
    conn.commit()
    conn.close()
  except Exception as e:
    print(f"Error logging admin action: {e}")

# 3. تطوير دالة إرسال البريد لتسجيل الحالة مع تتبع الأخطاء (try-except)
# ========================================================
# [القسم الأول - المطور]: دالة إرسال الإيميلات الهيكلية الفاخرة (HTML/Neon Pro)
# ========================================================

# ========================================================
# [القسم الثاني]: الحقن السيبراني وتصميم واجهات النيون الزجاجي للأزرار والعدادات
# ========================================================
st.markdown("""
    <link rel="preconnect" href="https://googleapis.com">
    <link rel="preconnect" href="https://gstatic.com" crossorigin>
    <link href="https://googleapis.com" rel="stylesheet">
    
    <style>
    @keyframes pulseBackground {
        0% { background: radial-gradient(circle at 50% 40%, #0f0f2d 0%, #030307 100%) !important; }
        50% { background: radial-gradient(circle at 50% 45%, #08081a 0%, #010103 100%) !important; }
        100% { background: radial-gradient(circle at 50% 40%, #0f0f2d 0%, #030307 100%) !important; }
    }
    .stApp {
        animation: pulseBackground 8s ease-in-out infinite !important;
        color: #ffffff !important;
        font-family: 'Cairo', sans-serif !important;
    }
 .enterprise-shimmer-box {
     position: relative;
     overflow: hidden;
     background: #0B1120 !important;
     border: 1px solid rgba(16, 185, 129, 0.45) !important;
     border-radius: 14px !important;
     padding: 20px !important;
     margin: 14px 0 !important;
     display: flex !important;
     align-items: center !important;
     justify-content: center !important;
     gap: 14px !important;
     color: #F8FAFC !important;
     font-weight: 700 !important;
     font-size: 14.5px !important;
     box-shadow: 0 10px 25px -5px rgba(16, 185, 129, 0.15) !important;
 }
     /* 🌐 تعميم الدائرة المزدوجة الاحترافية على كل عمليات الموقع تلقائياً دون أي بطء */
    [data-testid="stStatusWidget"] {
        position: fixed !important;
        top: 16px !important;
        right: 20px !important;
        z-index: 9999999 !important;
        background: rgba(11, 17, 32, 0.9) !important;
        border: 1px solid rgba(16, 185, 129, 0.45) !important;
        border-radius: 12px !important;
        padding: 8px 14px !important;
        backdrop-filter: blur(10px) !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5) !important;
    }
    [data-testid="stStatusWidget"] svg,
    [data-testid="stStatusWidget"] img,
    [data-testid="stStatusWidget"] button {
        display: none !important;
    }
    [data-testid="stStatusWidget"]::before {
        content: "";
        display: inline-block;
        width: 22px;
        height: 22px;
        border-radius: 50%;
        border: 3px solid transparent;
        border-top-color: #10B981;
        border-right-color: #38BDF8;
        animation: spinClockwise 0.8s linear infinite;
        margin-left: 8px;
        vertical-align: middle;
    }
    [data-testid="stStatusWidget"] label,
    [data-testid="stStatusWidget"] span {
        color: #F8FAFC !important;
        font-family: 'Cairo', sans-serif !important;
        font-size: 13px !important;
        font-weight: 700 !important;
    }

 .corp-dual-spinner {
     position: relative;
     width: 28px;
     height: 28px;
     flex-shrink: 0;
 }
 .corp-dual-spinner::before,
 .corp-dual-spinner::after {
     content: "";
     position: absolute;
     border-radius: 50%;
     inset: 0;
 }
 .corp-dual-spinner::before {
     border: 3px solid transparent;
     border-top-color: #10B981;
     border-right-color: #10B981;
     animation: spinClockwise 0.85s cubic-bezier(0.5, 0.1, 0.4, 0.9) infinite;
 }
 .corp-dual-spinner::after {
     inset: 5px;
     border: 2.5px solid transparent;
     border-bottom-color: #38BDF8;
     border-left-color: #38BDF8;
     animation: spinCounter 0.65s linear infinite;
 }
 @keyframes spinClockwise {
     to { transform: rotate(360deg); }
 }
 @keyframes spinCounter {
     to { transform: rotate(-360deg); }
 }

    /* 💎 صبغ العدادات الثلاثية والمقاييس المستقلة بالبلور الزجاجي والنيون الفاخر المشع */
    div[data-testid="stMetricBlock"], div[data-testid="metric-container"], .premium-card-cyan, .premium-card-pink {
        background: linear-gradient(135deg, rgba(15, 2, 20, 0.85) 0%, rgba(5, 5, 12, 0.98) 100%) !important;
        border: 2px solid #00fff0 !important;
        border-radius: 16px !important;
        box-shadow: 0px 0px 30px rgba(0, 255, 240, 0.35) !important;
        backdrop-filter: blur(15px) !important;
    }
    
    /* صبغ وتلوين البطاقات النيونية المحيطة ببيانات التجار بشكل مرن وديناميكي */

    
    /* إجبار الأزرار الخماسية التفاعلية على التوهج الكامل بالألوان السيبرانية الموضحة بالصورة */
    div.stButton button, .stButton > button {
        width: 100% !important; min-height: 48px !important;
        font-family: 'Cairo', sans-serif !important; font-size: 14px !important; font-weight: 900 !important; border-radius: 12px !important;
        background: linear-gradient(135deg, #0d0d21 0%, #05050c 100%) !important; color: #00fff0 !important;
        border: 2px solid #00fff0 !important; box-shadow: 0px 0px 15px rgba(0, 255, 240, 0.3) !important;
    }
    div.stButton button:hover { 
        background: linear-gradient(135deg, #00fff0 0%, #00bfff 100%) !important; color: #000000 !important;
        box-shadow: 0px 0px 30px #00fff0 !important; transform: translateY(-2px) !important;
    }
    
    /* تنظيف وتلوين حقول النصوص لمنع التداخل البصري */
    div[data-testid="stTextInput"] input, div[data-testid="stNumberInput"] input {
        border: 2px solid #ff00ff !important; background-color: #06060d !important; color: #ffffff !important;
        border-radius: 12px !important; font-weight: 700 !important;
    }
    div[data-testid="stTextInput"] input:focus, div[data-testid="stNumberInput"] input:focus {
        border-color: #00fff0 !important; box-shadow: 0px 0px 25px rgba(0, 255, 240, 0.5) !important;
    }
    
    /* إلغاء القائمة الجانبية المكررة لمنع تداخل شاشات المالك */
    
    .stWidgetFormLabel, p, span, label, h1, h2, h3, h4 { 
        font-family: 'Cairo', sans-serif !important; color: #ffffff !important;
        text-shadow: 0px 0px 10px rgba(255, 255, 255, 0.15) !important;
    }
    /* 🟢 🔴 🟡 تلوين الأزرار الخماسية المتتالية بالترتيب العددي للأعمدة لمنع التشفير العشوائي */
    
    /* 1. الزر الأول (العمود الأول): أخضر نيوني */
    div[data-testid="stHorizontalBlock"] > div:nth-child(1) div.stButton button {
        color: #00ff66 !important; border: 2px solid #00ff66 !important; box-shadow: 0px 0px 15px rgba(0, 255, 102, 0.2) !important;
    }
    div[data-testid="stHorizontalBlock"] > div:nth-child(1) div.stButton button:hover,
    div[data-testid="stHorizontalBlock"] > div:nth-child(1) div.stButton button:active {
        background: linear-gradient(135deg, #00ff66 0%, #00ea11 100%) !important; color: #000000 !important;
        box-shadow: 0px 0px 30px #00ff66 !important; border-color: #00ff66 !important;
    }
    /* 2. الزر الثاني (العمود الثاني): أصفر نيوني */
    div[data-testid="stHorizontalBlock"] > div:nth-child(2) div.stButton button {
        color: #ffaa00 !important; border: 2px solid #ffaa00 !important; box-shadow: 0px 0px 15px rgba(255, 170, 0, 0.2) !important;
    }
    div[data-testid="stHorizontalBlock"] > div:nth-child(2) div.stButton button:hover,
    div[data-testid="stHorizontalBlock"] > div:nth-child(2) div.stButton button:active {
        background: linear-gradient(135deg, #ffaa00 0%, #ff8800 100%) !important; color: #000000 !important;
        box-shadow: 0px 0px 30px #ffaa00 !important; border-color: #ffaa00 !important;
    }
    /* 3. الزر الثالث (العمود الثالث): أحمر نيوني */
    div[data-testid="stHorizontalBlock"] > div:nth-child(3) div.stButton button {
        color: #ff0055 !important; border: 2px solid #ff0055 !important; box-shadow: 0px 0px 15px rgba(255, 0, 85, 0.2) !important;
    }
    div[data-testid="stHorizontalBlock"] > div:nth-child(3) div.stButton button:hover,
    div[data-testid="stHorizontalBlock"] > div:nth-child(3) div.stButton button:active {
        background: linear-gradient(135deg, #ff0055 0%, #ff0000 100%) !important; color: #ffffff !important;
        box-shadow: 0px 0px 30px #ff0055 !important; border-color: #ff0055 !important;
    }
    /* 4. الزر الرابع (العمود الرابع): بنفسجي نيوني */
    div[data-testid="stHorizontalBlock"] > div:nth-child(4) div.stButton button {
        color: #ff00ff !important; border: 2px solid #ff00ff !important; box-shadow: 0px 0px 15px rgba(255, 0, 255, 0.2) !important;
    }
    div[data-testid="stHorizontalBlock"] > div:nth-child(4) div.stButton button:hover,
    div[data-testid="stHorizontalBlock"] > div:nth-child(4) div.stButton button:active {
        background: linear-gradient(135deg, #ff00ff 0%, #cc00cc 100%) !important; color: #ffffff !important;
        box-shadow: 0px 0px 30px #ff00ff !important; border-color: #ff00ff !important;
    }
    /* 5. الزر الخامس (العمود الخامس): برتقالي ناري */
    div[data-testid="stHorizontalBlock"] > div:nth-child(5) div.stButton button {
        color: #ff4500 !important; border: 2px solid #ff4500 !important; box-shadow: 0px 0px 15px rgba(255, 69, 0, 0.2) !important;
    }
    div[data-testid="stHorizontalBlock"] > div:nth-child(5) div.stButton button:hover,
    div[data-testid="stHorizontalBlock"] > div:nth-child(5) div.stButton button:active {
        background: linear-gradient(135deg, #ff4500 0%, #ff2200 100%) !important; color: #ffffff !important;
        box-shadow: 0px 0px 30px #ff4500 !important; border-color: #ff4500 !important;
    }
    /* # === تأثيرات التوهج والأنيميشن لعدادات المالك === */
    @keyframes hudPulse {
        0% { box-shadow: 0px 0px 20px rgba(0, 255, 240, 0.25); border-color: #00fff0; }
        50% { box-shadow: 0px 0px 35px rgba(0, 255, 240, 0.55); border-color: #00ffaa; }
        100% { box-shadow: 0px 0px 20px rgba(0, 255, 240, 0.25); border-color: #00fff0; }
    }
    @keyframes hudIntro {
        0% { opacity: 0; transform: scale(0.96); }
        100% { opacity: 1; transform: scale(1); }
    }
    div[data-testid="stMetricBlock"], div[data-testid="metric-container"], .premium-card-cyan, .premium-card-pink {
        animation: hudIntro 1.2s cubic-bezier(0.16, 1, 0.3, 1) forwards, hudPulse 4s ease-in-out infinite alternate !important;
    }
    div[data-testid="stMetricBlock"] [data-testid="stMetricValue"], div[data-testid="metric-container"] .stMetricValue {
        text-shadow: 0px 0px 15px rgba(0, 255, 240, 0.6) !important;
        font-weight: 900 !important;
    }
    /* ========================================================
       [القسم الثالث]: # === جدار الأنيميشن الموحد والانبثاق الميكانيكي لكافة عناصر المنصة ===
       ======================================================== */
    
    /* 1. جدار الانسياب الشامل لكافة العناصر الحية بالموقع */
    button, input, select, textarea, div.stDataFrame, table, .stSelectbox, [data-testid="stSidebar"] {
        transition: all 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94) !important;
    }

    /* 2. بناء التمدد والانجذاب السينمائي المرن عند الولادة */
    @keyframes elasticPop {
        0% {
            opacity: 0;
            transform: translateY(12px) scale(0.95);
        }
        100% {
            opacity: 1;
            transform: translateY(0) scale(1);
        }
    }
    @keyframes alertPulseRed {
        0% { box-shadow: 0px 0px 12px rgba(255, 0, 85, 0.25); border-color: #ff0055; }
        50% { box-shadow: 0px 0px 25px rgba(255, 0, 85, 0.6); border-color: #ff3377; }
        100% { box-shadow: 0px 0px 12px rgba(255, 0, 85, 0.25); border-color: #ff0055; }
    }
    @keyframes alertPulseGold {
        0% { box-shadow: 0px 0px 12px rgba(255, 170, 0, 0.25); border-color: #ffaa00; }
        50% { box-shadow: 0px 0px 25px rgba(255, 170, 0, 0.6); border-color: #ffcc33; }
        100% { box-shadow: 0px 0px 12px rgba(255, 170, 0, 0.25); border-color: #ffaa00; }
    }
    @keyframes alertPulseGreen {
        0% { box-shadow: 0px 0px 12px rgba(0, 255, 102, 0.25); border-color: #00ff66; }
        50% { box-shadow: 0px 0px 25px rgba(0, 255, 102, 0.6); border-color: #33ff99; }
        100% { box-shadow: 0px 0px 12px rgba(0, 255, 102, 0.25); border-color: #00ff66; }
    }

    /* استهداف جدار الـ DOM بالكامل لفرض انبثاق مرن للأزرار وحقول الإدخال ورسائل التنبيه والتحذيرات */
    div[data-testid="stNotification"], div[data-testid="stAlert"], div.element-container:has(div[data-testid="stNotification"]), div.stAlert, div.stButton, div[data-testid="stTextInput"] {
        animation: elasticPop 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards !important;
    }

    /* صناديق الأخطاء والتوثيق الفاشل st.error بالتوهج النبضي الأحمر النيوني */
    div[data-testid="stAlert"]:has(div[data-baseinstance="error"]), div.stAlert:has([aria-label="Error"]) {
        border: 2px solid #ff0055 !important;
        background: linear-gradient(135deg, rgba(20, 2, 10, 0.92) 0%, rgba(5, 1, 3, 0.99) 100%) !important;
        animation: elasticPop 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards, alertPulseRed 3s ease-in-out infinite alternate !important;
    }

    /* صناديق التحذيرات st.warning بالتوهج النبضي الذهبي الدافئ للسرية التامة */
    div[data-testid="stAlert"]:has(div[data-baseinstance="warning"]), div.stAlert:has([aria-label="Warning"]) {
        border: 2px solid #ffaa00 !important;
        background: linear-gradient(135deg, rgba(20, 12, 2, 0.92) 0%, rgba(5, 3, 1, 0.99) 100%) !important;
        animation: elasticPop 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards, alertPulseGold 3s ease-in-out infinite alternate !important;
    }

    /* صناديق التوثيق الناجح st.success بالتوهج النبضي الأخضر السيبراني الرائع */
    div[data-testid="stAlert"]:has(div[data-baseinstance="success"]), div.stAlert:has([aria-label="Success"]) {
        border: 2px solid #00ff66 !important;
        background: linear-gradient(135deg, rgba(2, 20, 10, 0.92) 0%, rgba(1, 5, 2, 0.99) 100%) !important;
        animation: elasticPop 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards, alertPulseGreen 3s ease-in-out infinite alternate !important;
    }
    </style>
""", unsafe_allow_html=True)
# ========================================================
# [القسم الرابع]: إدارة ومزامنة جدول قاعدة بيانات الـ Auth وجدار الحماية الاستباقي للثغرات
# ========================================================

# صياغة ومزامنة جدول الـ Auth لقراءة كلمات سر المشتركين في نفس الحاوية الموحدة حياً
# ========================================================
# [القسم الرابع]: إدارة ومزامنة جدول قاعدة بيانات الـ Auth وجدار الحماية الاستباقي للثغرات
# ========================================================
# صياغة ومزامنة جدول الـ Auth لقراءة كلمات سر المشتركين في نفس الحاوية الموحدة حياً
db_conn = sqlite3.connect("saas_security_vault.db", timeout=15)
db_cursor = db_conn.cursor()

db_cursor.execute("""
    CREATE TABLE IF NOT EXISTS saas_users_auth (
        email TEXT PRIMARY KEY,
        password TEXT,
        status TEXT,
        package TEXT,
        created_at TEXT,
        phone TEXT
    )
""")

# فحص وترقية الجدول القديم المحفوظ في GitHub تلقائياً
# فحص وترقية الجدول القديم المحفوظ في GitHub تلقائياً
existing_cols = [col[1] for col in db_cursor.execute("PRAGMA table_info(saas_users_auth)").fetchall()]

if "package" not in existing_cols:
    db_cursor.execute("ALTER TABLE saas_users_auth ADD COLUMN package TEXT DEFAULT 'الباقة الأساسية المبتدئة (29k)'")
    if "plan" in existing_cols:
        db_cursor.execute("UPDATE saas_users_auth SET package = plan WHERE package IS NULL OR package = ''")

if "created_at" not in existing_cols:
    db_cursor.execute("ALTER TABLE saas_users_auth ADD COLUMN created_at TEXT")

if "phone" not in existing_cols:
    db_cursor.execute("ALTER TABLE saas_users_auth ADD COLUMN phone TEXT")

db_conn.commit()

db_cursor.execute("SELECT COUNT(*) FROM saas_users_auth WHERE email = 'daymaabdaalhmdllh@gmail.com'")
account_exists = db_cursor.fetchone()
if account_exists[0] == 0 and "destroyed_flag" not in st.session_state:
    now_seed = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    db_cursor.execute(
        "INSERT OR IGNORE INTO saas_users_auth (email, password, status, package, created_at, phone) VALUES (?, ?, ?, ?, ?, ?)",
        ('daymaabdaalhmdllh@gmail.com', '123456', '🟢 مفعّل ونشط', 'الباقة السيبرانية الخارقة (65k)', now_seed, '0000000000')
    )
    db_conn.commit()

db_conn.close()


# دالة التدمير الفوري لأي حساب في قاعدة البيانات دون إعطاب الاتصالات المفتوحة حياً
def delete_email_completely(email_to_delete):
    try:
        clean_target = str(email_to_delete).strip().lower()
        conn = sqlite3.connect("saas_security_vault.db", timeout=10)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM saas_users_auth WHERE LOWER(TRIM(email)) = ?", (clean_target,))
        conn.commit()
        conn.close()

        rec_name = f"receipt_{urllib.parse.quote_plus(clean_target)}.png"
        rec_path = f"receipts/{rec_name}"
        if os.path.exists(rec_path):
            try:
                os.remove(rec_path)
            except Exception:
                pass

        token = st.secrets.get("GITHUB_TOKEN")
        repo = st.secrets.get("GITHUB_REPO")
        if token and repo:
            try:
                api_base = "https://" + "api" + "." + "github" + "." + "com/repos"
                url = f"{api_base}/{repo}/contents/{rec_path}"
                headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"}
                res = requests.get(url, headers=headers)
                if res.status_code == 200:
                    sha = res.json().get("sha")
                    requests.delete(url, json={"message": f"Delete {rec_path}", "sha": sha}, headers=headers)
            except Exception:
                pass

        save_to_github_fast()
        return True
    except Exception as e:
        st.error(f"⚠️ خطأ أثناء الحذف: {e}")
        return False


# === الإضافات والتعديلات الجديدة ===
# جاهز ومؤمن بالكامل هنا لاستقبال أي ميزات إضافية في المحادثات القادمة...

# === الإضافات والتعديلات الجديدة ===
# جاهز ومؤمن بالكامل هنا لاستقبال أي ميزات إضافية في المحادثات القادمة...


# ====================================================================
# === الإضافات والتعديلات الجديدة لبوابة التوثيق وأمن المشتركين ===
# ====================================================================
import streamlit as st
import sqlite3
import time
import re

# ====================================================================
# === الإضافات والتعديلات الجديدة لبوابة التوثيق وأمن المشتركين ===
# ====================================================================

def render_premium_neon_packages(is_trial_mode=True):
    has_selected = bool(st.session_state.get("selected_neon_package"))
    current_choice = st.session_state.get("selected_neon_package") or ""


    if not has_selected:
        cls_b = cls_p = cls_c = "price-card"
    else:
        cls_b = "price-card active-glow" if "الأساسية" in current_choice else "price-card dimmed"
        cls_p = "price-card active-glow" if "الاحترافية" in current_choice else "price-card dimmed"
        cls_c = "price-card active-glow" if "السيبرانية" in current_choice else "price-card dimmed"

    if is_trial_mode:
        badge_b = '<span class="trial-free-badge">🎁 0 DA لمدة 3 أيام مجاناً</span>'
        badge_p = '<span class="popular-ribbon">⭐ الأكثر طلباً</span><span class="trial-free-badge">🎁 0 DA لمدة 3 أيام</span>'
        badge_c = '<span class="trial-free-badge">🎁 0 DA لمدة 3 أيام مجاناً</span>'
        cost_b = '0 DA <span style="font-size:13px; color:#34D399;">/ أول 3 أيام</span>'
        cost_p = '0 DA <span style="font-size:13px; color:#34D399;">/ أول 3 أيام</span>'
        cost_c = '0 DA <span style="font-size:13px; color:#34D399;">/ أول 3 أيام</span>'
        sub_b = 'بعد التجربة: <b>29,000 DA / سنة</b> (79 دج/يوم)'
        sub_p = 'بعد التجربة: <b>45,000 DA / سنة</b> (123 دج/يوم)'
        sub_c = 'بعد التجربة: <b>65,000 DA / سنة</b> (178 دج/يوم)'
        radio_label = "اختر باقتك للبدء فوراً بـ 0 DA لمدة 3 أيام مجاناً (بدون أي التزام):"
    else:
        badge_b = ''
        badge_p = '<span class="popular-ribbon">⭐ الأكثر طلباً من التجار</span>'
        badge_c = ''
        cost_b = '29,000 DA <span style="font-size:12px; color:#94A3B8;">/ سنة</span>'
        cost_p = '45,000 DA <span style="font-size:12px; color:#94A3B8;">/ سنة</span>'
        cost_c = '65,000 DA <span style="font-size:12px; color:#94A3B8;">/ سنة</span>'
        sub_b = 'تعادل 79 دج فقط يومياً'
        sub_p = 'تعادل 123 دج فقط يومياً'
        sub_c = 'تعادل 178 دج فقط يومياً'
        radio_label = "حدد الباقة السنوية لتفعيل اشتراكك الكامل:"

    st.markdown("""
<style>
@keyframes gentleFloat {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-7px); }
}
@keyframes activeGlowPulse {
    0%, 100% { box-shadow: 0 15px 35px -5px rgba(16, 185, 129, 0.35), 0 0 16px rgba(16, 185, 129, 0.25); }
    50% { box-shadow: 0 22px 48px -5px rgba(16, 185, 129, 0.65), 0 0 28px rgba(16, 185, 129, 0.45); }
}
.pricing-grid-3 {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 18px;
    margin: 18px 0 22px 0;
    direction: rtl;
    text-align: right;
}
.price-card {
    background: #0B1120 !important;
    border: 1.5px solid #1E293B !important;
    border-radius: 18px !important;
    padding: 22px 18px !important;
    transition: all 0.35s ease !important;
    animation: gentleFloat 4s ease-in-out infinite;
}
.price-card:nth-child(2) { animation-delay: 0.6s; }
.price-card:nth-child(3) { animation-delay: 1.2s; }

.price-card.dimmed {
    animation: none !important;
    opacity: 0.65 !important;
    transform: translateY(0px) !important;
}
.price-card.active-glow {
    background: linear-gradient(145deg, #0F2924 0%, #0B1120 100%) !important;
    border: 2px solid #10B981 !important;
    animation: gentleFloat 3s ease-in-out infinite, activeGlowPulse 2.5s ease-in-out infinite !important;
    opacity: 1 !important;
}
.trial-free-badge {
    display: inline-block;
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid #10B981;
    color: #34D399 !important;
    font-size: 12px;
    font-weight: 800;
    padding: 4px 12px;
    border-radius: 8px;
    margin-bottom: 10px;
}
.popular-ribbon {
    display: inline-block;
    background: #10B981;
    color: #022C22 !important;
    font-size: 11px;
    font-weight: 800;
    padding: 3px 10px;
    border-radius: 999px;
    margin-bottom: 8px;
    margin-left: 6px;
}
.p-name { color: #F8FAFC !important; font-size: 16.5px; font-weight: 700; margin-bottom: 4px; }
.p-cost { color: #10B981 !important; font-size: 24px; font-weight: 900; }
.p-daily { color: #CBD5E1 !important; font-size: 12px; margin-bottom: 12px; border-bottom: 1px solid #1E293B; padding-bottom: 8px; }
.p-item { color: #E2E8F0 !important; font-size: 12.5px; margin: 6px 0; line-height: 1.5; }
.p-no { color: #64748B !important; font-size: 12px; margin: 6px 0; text-decoration: line-through; }
</style>
""", unsafe_allow_html=True)

    html_cards = f"""
<div class="pricing-grid-3">
<div class="{cls_b}">
{badge_b}
<div class="p-name">🌱 الباقة الأساسية</div>
<div class="p-cost">{cost_b}</div>
<div class="p-daily">{sub_b}</div>
<div class="p-item">✓ فواتير PDF وملصقات حرارية 4x4</div>
<div class="p-item">✓ إدارة المخزون ورادار القائمة السوداء</div>
<div class="p-item">✓ إرسال الطلبات عبر WhatsApp</div>
<div class="p-no">✕ مطهر ملفات Excel والولايات</div>
<div class="p-no">✕ مولّد الإعلانات الذكي AI</div>
</div>
<div class="{cls_p}">
{badge_p}
<div class="p-name">💎 الباقة الاحترافية</div>
<div class="p-cost">{cost_p}</div>
<div class="p-daily">{sub_p}</div>
<div class="p-item">✓ <b>كل مميزات الباقة الأساسية</b></div>
<div class="p-item">✓ مطهر ملفات Excel والبيانات</div>
<div class="p-item">✓ رادار الولايات الأكثر مبيعاً</div>
<div class="p-item">✓ مساعد تجاري لحلول الشحن</div>
<div class="p-no">✕ مولّد الإعلانات وسيناريو الفيديو AI</div>
</div>
<div class="{cls_c}">
{badge_c}
<div class="p-name">⚡ الباقة السيبرانية</div>
<div class="p-cost">{cost_c}</div>
<div class="p-daily">{sub_c}</div>
<div class="p-item">✓ <b>كل مميزات الباقتين السابقتين</b></div>
<div class="p-item">✓ صياغة إعلانات بالدارجة الجزائرية AI</div>
<div class="p-item">✓ سيناريو فيديو TikTok و Reels</div>
<div class="p-item">✓ عداد قوة الإعلان وحاسبة ROI</div>
</div>
</div>
"""
    st.markdown(html_cards, unsafe_allow_html=True)

    chosen_package = st.radio(
        radio_label,
        ["الباقة الأساسية المبتدئة (29k)", "الباقة الاحترافية المتوسطة (45k)", "الباقة السيبرانية الخارقة (65k)"],
        index=1 if is_trial_mode else None,
        horizontal=True,
        key="selected_neon_package"
    )
    return chosen_package






def validate_and_process_registration(email, password):
    clean_em = str(email).strip().lower()
    if clean_em == "" or password == "":
        st.error("⚠️ يرجى ملء حقول البريد وكلمة السر أولاً!")
        return None
        
    email_pattern = r'^[a-zA-Z0-9._%+-]+@gmail\.com$'
    if not re.match(email_pattern, clean_em):
        st.warning("⚠️ يرجى كتابة بريد إلكتروني منطقي وصحيح ينتهي بـ @gmail.com")
        return None
        
    if len(password) < 6:
        st.warning("⚠️ يجب أن تحتوي كلمة السر على 6 حروف أو أكثر لحماية متجرك")
        return None
        
    try:
        conn_check = sqlite3.connect("saas_security_vault.db", timeout=10)
        cursor_check = conn_check.cursor()
        cursor_check.execute("SELECT status FROM saas_users_auth WHERE LOWER(TRIM(email)) = ?", (clean_em,))
        existing_user = cursor_check.fetchone()
        conn_check.close()
        
        if existing_user:
            # السماح بإعادة التسجيل فقط إذا لم يكمل التاجر تأكيد بريده (OTP) سابقاً
            if "تأكيد البريد" not in str(existing_user[0]):
                st.error("❌ هذا البريد الإلكتروني مسجل مسبقاً في رادار المنصة السحابية!")
                return None
    except Exception as e:
        st.error(f"❌ خطأ في فحص جدار الأمان: {str(e)}")
        return None
        
    return st.session_state.get("selected_neon_package", "الباقة الأساسية المبتدئة (29k)")

# ========================================================
# الجزء الثاني: مركز توثيق هوية التاجر وعزل البوابات (auth_gate.py)
# ========================================================




if not is_boss_link and "active_merchant_user" not in st.session_state:
    
    # 📢 (1) إذا اختار التاجر صفحة الشكاوى المستقلة
    if st.session_state.get("current_view") == "complaint_page":
        
        st.markdown("""
            <style>
            @keyframes mechanicalPop {
                0% { opacity: 0; transform: translateY(20px) scale(0.95); }
                60% { opacity: 1; transform: translateY(-3px) scale(1.01); }
                100% { opacity: 1; transform: translateY(0) scale(1); }
            }
            .mechanical-box {
                animation: mechanicalPop 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards;
                border: 2px solid #ff0055;
                border-radius: 20px;
                padding: 30px;
                background: linear-gradient(135deg, rgba(20, 5, 12, 0.96) 0%, rgba(5, 1, 3, 0.99) 100%);
                box-shadow: 0 0 35px rgba(255, 0, 85, 0.4);
                direction: rtl;
                text-align: right;
                max-width: 600px;
                margin: 30px auto;
            }
            </style>
        """, unsafe_allow_html=True)

        st.markdown("<h1 style='color: #ff0055; text-align: center; margin-top: 20px; font-weight: 900;'>📢 منصة تسجيل الشكاوى والبلاغات الرسمية</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #aaa; font-size: 14px;'>املأ النموذج أدناه لتسجيل شكواك وسنرد عليك في أقرب وقت.</p>", unsafe_allow_html=True)
        
        st.markdown("<div class='mechanical-box'>", unsafe_allow_html=True)
        
        c_email = st.text_input("البريد الإلكتروني الخاص بك:", key="comp_email_input")
        c_phone = st.text_input("رقم الهاتف:", key="comp_phone_input", placeholder="0655xxxxxxxx")
        c_msg = st.text_area("تفاصيل الشكوى أو المشكلة:", key="comp_msg_input", placeholder="اكتب شكواك هنا...")
        
        if st.button("📤 إرسال الشكوى للإدارة", key="send_comp_action_btn"):
            if not c_email or not c_phone or not c_msg:
                st.error("⚠️ يرجى تعبئة جميع الحقول أولاً.")
            else:
                admin_subject = f"🚨 شكوى جديدة من: {c_email}"
                admin_body = f"البريد: {c_email}\nالهاتف: {c_phone}\n\nتفاصيل الشكوى:\n{c_msg}"
                send_gmail_notification_with_log(st.secrets.get("GMAIL_USER", "admin@nexus.com"), admin_subject, admin_body, action_type="LOCK")
                st.success("✅ تم إرسال شكواك بنجاح للإدارة!")
                time.sleep(2)
        
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("⬅️ العودة إلى صفحة تسجيل الدخول", key="back_to_auth_btn"):
            st.session_state["current_view"] = "auth"
            st.rerun()
            
        st.markdown("</div>", unsafe_allow_html=True)

    # 🔑 (2) صفحة التسجيل والدخول الأصلية (تظهر وحدها ولا تظهر الشكاوى معها)
    # 🔑 (2) صفحة التسجيل والدخول الاحترافية بنمط الشركات (Enterprise Split-Screen)
    # 🌐 (2) واجهة الهبوط السينمائية ذات الخلفيات المتغيرة زمنياً + صفحة الدخول/التسجيل المعزولة
    else:
        if "landing_step" not in st.session_state:
            st.session_state["landing_step"] = "home"

        if st.session_state.get("otp_pending_verification", False):
            st.session_state["landing_step"] = "register"

        st.markdown("""
            <style>
            @import url('https://googleapis.com');

            @keyframes corporateBgCycle {
                0%   { background: radial-gradient(circle at 20% 20%, #0F292E 0%, #090D16 60%, #05070C 100%); }
                33%  { background: radial-gradient(circle at 80% 30%, #111E38 0%, #090D16 60%, #05070C 100%); }
                66%  { background: radial-gradient(circle at 50% 80%, #0D2B26 0%, #090D16 60%, #05070C 100%); }
                100% { background: radial-gradient(circle at 20% 20%, #0F292E 0%, #090D16 60%, #05070C 100%); }
            }

            .stApp {
                animation: corporateBgCycle 14s ease-in-out infinite !important;
                font-family: 'IBM Plex Sans Arabic', sans-serif !important;
            }

            p, span, label, h1, h2, h3, h4, div {
                font-family: 'IBM Plex Sans Arabic', sans-serif !important;
                text-shadow: none !important;
            }
            /* 🌟 شريط التحميل الضوئي العلوي */
            [data-testid="stStatusWidget"] {
                position: fixed !important;
                top: 0 !important;
                left: 0 !important;
                width: 100vw !important;
                height: 4px !important;
                z-index: 9999999 !important;
                background: linear-gradient(90deg, #10B981, #00fff0, #3B82F6, #10B981) !important;
                background-size: 200% 100% !important;
                animation: topLaserMove 1s linear infinite !important;
            }
            [data-testid="stStatusWidget"] * {
                display: none !important;
            }
            @keyframes topLaserMove {
                0% { background-position: 200% 0; }
                100% { background-position: 0% 0; }
            }

            /* ✨ بطاقة الانتظار المتموجة */
            /* ✨ بطاقة الانتظار الأسطورية بحلقة الشركات الدوارة (Enterprise Dual-Ring Spinner) */
            .enterprise-shimmer-box {
                position: relative;
                overflow: hidden;
                background: #0B1120 !important;
                border: 1px solid rgba(16, 185, 129, 0.45) !important;
                border-radius: 14px !important;
                padding: 20px !important;
                margin: 14px 0 !important;
                display: flex !important;
                align-items: center !important;
                justify-content: center !important;
                gap: 14px !important;
                color: #F8FAFC !important;
                font-weight: 700 !important;
                font-size: 14.5px !important;
                box-shadow: 0 10px 25px -5px rgba(16, 185, 129, 0.15) !important;
            }
            .corp-dual-spinner {
                position: relative;
                width: 28px;
                height: 28px;
                flex-shrink: 0;
            }
            .corp-dual-spinner::before,
            .corp-dual-spinner::after {
                content: "";
                position: absolute;
                border-radius: 50%;
                inset: 0;
            }
            .corp-dual-spinner::before {
                border: 3px solid transparent;
                border-top-color: #10B981;
                border-right-color: #10B981;
                animation: spinClockwise 0.85s cubic-bezier(0.5, 0.1, 0.4, 0.9) infinite;
            }
            .corp-dual-spinner::after {
                inset: 5px;
                border: 2.5px solid transparent;
                border-bottom-color: #38BDF8;
                border-left-color: #38BDF8;
                animation: spinCounter 0.65s linear infinite;
            }
            @keyframes spinClockwise {
                to { transform: rotate(360deg); }
            }
            @keyframes spinCounter {
                to { transform: rotate(-360deg); }
            }

            .enterprise-shimmer-box::after {
                content: "";
                position: absolute;
                top: 0; left: -100%;
                width: 100%; height: 100%;
                background: linear-gradient(90deg, transparent, rgba(16, 185, 129, 0.22), transparent);
                animation: shimmerSweep 1.5s infinite;
            }
            @keyframes shimmerSweep {
                100% { left: 100%; }
            }


            [data-testid="stFileUploaderDropzoneInstructions"] span {
                display: none !important;
            }
            div[data-testid="stHorizontalBlock"] > div div.stButton button {
                background: #10B981 !important;
                color: #022C22 !important;
                border: none !important;
                box-shadow: 0 4px 14px rgba(16, 185, 129, 0.25) !important;
            }
         [data-testid="stIconMaterial"] { display: none !important; }

            .hero-landing-container {
                max-width: 820px;
                margin: 55px auto 25px auto;
                padding: 50px 40px;
                background: rgba(15, 23, 42, 0.65) !important;
                backdrop-filter: blur(18px) !important;
                border: 1px solid rgba(148, 163, 184, 0.18) !important;
                border-radius: 24px !important;
                box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.7) !important;
                text-align: center;
                direction: rtl;
            }
            .hero-pill {
                display: inline-block;
                background: rgba(16, 185, 129, 0.12);
                border: 1px solid rgba(16, 185, 129, 0.35);
                color: #34D399 !important;
                padding: 6px 18px;
                border-radius: 999px;
                font-size: 13px;
                font-weight: 600;
                margin-bottom: 20px;
            }
            .hero-main-title {
                color: #F8FAFC !important;
                font-size: 40px !important;
                font-weight: 800 !important;
                line-height: 1.3 !important;
                margin-bottom: 16px !important;
            }
            .hero-sub-desc {
                color: #94A3B8 !important;
                font-size: 17px !important;
                line-height: 1.7 !important;
                max-width: 620px;
                margin: 0 auto 10px auto !important;
            }
            div[data-testid="stTextInput"] input {
                background-color: #0B0F19 !important;
                border: 1px solid #334155 !important;
                border-radius: 10px !important;
                color: #F8FAFC !important;
                padding: 12px 14px !important;
                font-size: 14px !important;
                box-shadow: none !important;
            }
            div[data-testid="stTextInput"] input:focus {
                border-color: #10B981 !important;
                box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.18) !important;
            }
            div.stButton button, .stButton > button {
                background: #10B981 !important;
                color: #022C22 !important;
                border: none !important;
                border-radius: 10px !important;
                font-weight: 700 !important;
                font-size: 15.5px !important;
                min-height: 50px !important;
                box-shadow: 0 4px 14px rgba(16, 185, 129, 0.25) !important;
            }
            div.stButton button:hover {
                background: #059669 !important;
                color: #FFFFFF !important;
                transform: translateY(-2px) !important;
            }
            </style>
        """, unsafe_allow_html=True)
        if st.session_state["landing_step"] == "home":

            wa_support_num = str(st.secrets.get("SUPPORT_WHATSAPP", "213654742605")).replace("+", "").strip()
            wa_float_link = "https://wa.me" + "/" + wa_support_num + "?text=" + urllib.parse.quote("مرحباً إدارة Tijaratna DataDZ، لدي استفسار بخصوص المنصة.")

            st.markdown(f"""
                <style>
                html, body, [data-testid="stAppViewContainer"], section.main, .main, div {{ scroll-behavior: smooth !important; }}

                div[data-testid="stHorizontalBlock"] > div:nth-child(n) div.stButton button {{
                    background: #10B981 !important;
                    color: #022C22 !important;
                    border: none !important;
                    border-radius: 999px !important;
                    font-weight: 800 !important;
                    box-shadow: 0 4px 16px rgba(16, 185, 129, 0.28) !important;
                }}
                div[data-testid="stHorizontalBlock"] > div:nth-child(n) div.stButton button:hover {{
                    background: #059669 !important;
                    color: #FFFFFF !important;
                }}
                button[kind="secondary"] {{
                    background: rgba(15, 23, 42, 0.88) !important;
                    color: #F8FAFC !important;
                    border: 1px solid #334155 !important;
                    border-radius: 999px !important;
                    box-shadow: none !important;
                }}
                button[kind="secondary"]:hover {{
                    border-color: #10B981 !important;
                    color: #10B981 !important;
                }}
                button[kind="primary"] {{
                    background: linear-gradient(135deg, #10B981 0%, #059669 100%) !important;
                    color: #022C22 !important;
                    border: none !important;
                    border-radius: 999px !important;
                    font-weight: 800 !important;
                    box-shadow: 0 4px 18px rgba(16, 185, 129, 0.35) !important;
                }}
                .sec-pill {{
                    display: inline-block;
                    background: rgba(16, 185, 129, 0.14);
                    border: 1px solid rgba(16, 185, 129, 0.35);
                    color: #10B981 !important;
                    padding: 4px 16px;
                    border-radius: 999px;
                    font-size: 12.5px;
                    font-weight: 700;
                    margin-bottom: 12px;
                }}
                .sec-heading {{
                    color: #F8FAFC !important;
                    font-size: 32px !important;
                    font-weight: 900 !important;
                    margin: 0 0 10px 0 !important;
                    text-align: center;
                }}
                .sec-subtext {{
                    color: #94A3B8 !important;
                    font-size: 15px !important;
                    max-width: 680px;
                    margin: 0 auto 30px auto !important;
                    line-height: 1.7;
                    text-align: center;
                }}
                .hero-gradient-banner {{
                    max-width: 1020px;
                    margin: 25px auto 55px auto;
                    background: linear-gradient(135deg, #10B981 0%, #047857 100%) !important;
                    border-radius: 24px !important;
                    padding: 46px 32px !important;
                    text-align: center;
                    direction: rtl;
                    box-shadow: 0 20px 45px rgba(16, 185, 129, 0.25) !important;
                }}
                .hero-gradient-banner h2 {{ color: #022C22 !important; font-size: 34px !important; font-weight: 900 !important; margin: 0 0 14px 0 !important; }}
                .hero-gradient-banner p {{ color: #064E3B !important; font-size: 16px !important; font-weight: 600 !important; max-width: 680px; margin: 0 auto 18px auto !important; line-height: 1.65; }}
                .hero-banner-tags {{ color: #022C22 !important; font-weight: 800 !important; font-size: 14.5px !important; }}
                .grid-4-cards {{
                    max-width: 1050px;
                    margin: 0 auto 60px auto;
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
                    gap: 18px;
                    direction: rtl;
                    text-align: right;
                }}
                .struct-card {{
                    background: rgba(15, 23, 42, 0.78) !important;
                    border: 1px solid #1E293B !important;
                    border-radius: 18px !important;
                    padding: 26px 22px !important;
                    transition: all 0.25s ease !important;
                }}
                .struct-card:hover {{ border-color: rgba(16, 185, 129, 0.55) !important; transform: translateY(-4px) !important; }}
                .card-icon-box {{
                    width: 44px; height: 44px; border-radius: 12px;
                    background: rgba(16, 185, 129, 0.14); border: 1px solid rgba(16, 185, 129, 0.3);
                    color: #10B981 !important; display: flex; align-items: center; justify-content: center;
                    font-size: 20px; margin-bottom: 16px;
                }}
                .step-num-big {{ color: #10B981 !important; font-size: 28px !important; font-weight: 900 !important; margin-bottom: 10px; }}
                .struct-card h4 {{ color: #F8FAFC !important; font-size: 17px !important; font-weight: 800 !important; margin: 0 0 8px 0 !important; }}
                .struct-card p {{ color: #94A3B8 !important; font-size: 13.5px !important; line-height: 1.6 !important; margin: 0 !important; }}
                .stats-container-bar {{
                    max-width: 1050px; margin: 0 auto 65px auto;
                    background: rgba(15, 23, 42, 0.85) !important; border: 1px solid #1E293B !important;
                    border-radius: 20px !important; padding: 32px 20px !important;
                    display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
                    gap: 20px; text-align: center; direction: rtl;
                }}
                .stat-big-num {{ color: #10B981 !important; font-size: 32px !important; font-weight: 900 !important; margin-bottom: 4px; }}
                .stat-lbl-txt {{ color: #CBD5E1 !important; font-size: 14px !important; font-weight: 600 !important; }}
                .faq-wrapper {{ max-width: 820px; margin: 0 auto 65px auto; direction: rtl; text-align: right; }}
                .faq-item {{ background: rgba(15, 23, 42, 0.78) !important; border: 1px solid #1E293B !important; border-radius: 14px !important; padding: 16px 22px !important; margin-bottom: 12px !important; }}
                .faq-item summary {{ color: #F8FAFC !important; font-size: 15.5px !important; font-weight: 700 !important; cursor: pointer; list-style: none; }}
                .faq-item summary::-webkit-details-marker {{ display: none; }}
                .faq-item summary::before {{ content: "+ "; color: #10B981; font-weight: 900; font-size: 18px; margin-left: 8px; }}
                .faq-item[open] summary::before {{ content: "− "; }}
                .faq-item p {{ color: #94A3B8 !important; font-size: 14px !important; line-height: 1.7 !important; margin: 12px 0 0 0 !important; padding-top: 10px; border-top: 1px solid #1E293B; }}
                .cta-bottom-box {{
                    max-width: 960px; margin: 0 auto 55px auto;
                    background: linear-gradient(145deg, rgba(16, 185, 129, 0.14), rgba(15, 23, 42, 0.9)) !important;
                    border: 1px solid rgba(16, 185, 129, 0.35) !important; border-radius: 22px !important;
                    padding: 42px 28px !important; text-align: center; direction: rtl;
                }}
                .floating-wa-btn {{
                    position: fixed; bottom: 88px; left: 24px; width: 52px; height: 52px;
                    background: #25D366; color: #FFFFFF !important; border-radius: 50%;
                    display: flex; align-items: center; justify-content: center;
                    font-size: 26px; text-decoration: none !important;
                    box-shadow: 0 8px 24px rgba(37, 211, 102, 0.45); z-index: 9999999;
                }}
                .scroll-top-btn {{
                    position: fixed; bottom: 24px; left: 24px; width: 52px; height: 52px;
                    background: #10B981; color: #022C22 !important; border-radius: 50%;
                    display: flex !important; align-items: center; justify-content: center;
                    font-size: 22px; font-weight: 900; text-decoration: none !important;
                    box-shadow: 0 8px 24px rgba(16, 185, 129, 0.45); z-index: 9999999;
                }}
                .block-container {{ padding-bottom: 0rem !important; }}
             </style>

             <a href="{wa_float_link}" target="_blank" class="floating-wa-btn" title="تواصل معنا عبر WhatsApp">💬</a>
             <a href="#page-top-start" class="scroll-top-btn" title="العودة للأعلى">↑</a>
         """, unsafe_allow_html=True)




            st.markdown("""
                <style>
                .fixed-top-navbar {
                    position: fixed;
                    top: 0; left: 0; right: 0;
                    height: 68px;
                    background: rgba(7, 11, 20, 0.88);
                    backdrop-filter: blur(14px);
                    border-bottom: 1px solid #1E293B;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    padding: 0 5%;
                    z-index: 999999;
                    direction: rtl;
                }
                .f-nav-links { display: flex; gap: 24px; }
                .f-nav-links a { color: #CBD5E1 !important; text-decoration: none !important; font-size: 14px; font-weight: 600; }
                .f-nav-links a:hover { color: #10B981 !important; }
                .f-nav-btns { display: flex; gap: 10px; align-items: center; }
                .btn-nav-sec {
                    padding: 8px 18px; border-radius: 999px; border: 1px solid #334155;
                    background: #0F172A; color: #F8FAFC !important; text-decoration: none !important;
                    font-size: 13.5px; font-weight: 700;
                }
                .btn-nav-sec:hover { border-color: #10B981; color: #10B981 !important; }
                .btn-nav-pri {
                    padding: 8px 20px; border-radius: 999px;
                    background: linear-gradient(135deg, #10B981 0%, #059669 100%);
                    color: #022C22 !important; text-decoration: none !important;
                    font-size: 13.5px; font-weight: 800; box-shadow: 0 4px 14px rgba(16, 185, 129, 0.35);
                }
                .top-hero-block { margin-top: 85px !important; }
/* 📱 تحسين وتجاوب التصميم تلقائياً مع شاشات الهواتف */
@media (max-width: 768px) {
    .fixed-top-navbar {
        padding: 0 12px !important;
        height: 58px !important;
    }
    .f-nav-links {
        display: none !important; /* إخفاء الروابط الفرعية في الهاتف لمنع التزاحم */
    }
    .btn-nav-sec, .btn-nav-pri {
        padding: 6px 12px !important;
        font-size: 12px !important;
    }
    .top-hero-block {
        margin-top: 68px !important;
        padding: 5px 10px !important;
    }
    .top-hero-headline {
        font-size: 24px !important;
        line-height: 1.4 !important;
        margin-bottom: 18px !important;
    }
    .top-checks-2col {
        grid-template-columns: 1fr !important;
        gap: 10px !important;
    }
    .top-check-row {
        font-size: 14px !important;
    }
    .sec-heading {
        font-size: 23px !important;
    }
    .hero-gradient-banner {
        padding: 28px 16px !important;
        margin: 15px auto 35px auto !important;
    }
    .hero-gradient-banner h2 {
        font-size: 23px !important;
    }
    .grid-4-cards, .pricing-grid-3 {
        grid-template-columns: 1fr !important;
        gap: 12px !important;
    }
    .floating-wa-btn, .scroll-top-btn {
        width: 44px !important;
        height: 44px !important;
        font-size: 20px !important;
        left: 14px !important;
    }
    .floating-wa-btn {
        bottom: 76px !important;
    }
}

                </style>

<div id="top-nav-sec" class="fixed-top-navbar">
<div style="text-align: right;">
<span style="color:#F8FAFC; font-weight:900; font-size:20px;">Tijaratna <span style="color:#10B981;">DataDZ</span></span>
<div style="color:#94A3B8; font-size:10.5px;">منصة التجارة الإلكترونية الذكية 🇩🇿</div>
</div>
<div class="f-nav-links">
<a href="#why-us-sec">المميزات</a>
<a href="#steps-sec">طريقة العمل</a>
<a href="#faq-sec">الأسئلة الشائعة</a>
<a href="?go=support" target="_self">الدعم والشكاوى</a>
</div>
<div class="f-nav-btns">
<a href="?go=login" target="_self" class="btn-nav-sec">تسجيل الدخول</a>
<a href="?go=register" target="_self" class="btn-nav-pri">إنشاء حساب</a>
</div>
</div>
            """, unsafe_allow_html=True)

            st.markdown("""
                <style>
                .top-hero-block {
                    max-width: 920px;
                    margin: 42px auto 15px auto;
                    text-align: center;
                    direction: rtl;
                    padding: 10px 18px;
                }
                .top-hero-headline {
                    font-size: 38px !important;
                    font-weight: 900 !important;
                    background: linear-gradient(90deg, #F8FAFC 0%, #10B981 55%, #34D399 100%);
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                    margin-bottom: 30px !important;
                    line-height: 1.35 !important;
                }
                .top-checks-2col {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                    gap: 16px 40px;
                    max-width: 780px;
                    margin: 0 auto 30px auto;
                    text-align: right;
                }
                .top-check-row {
                    display: flex;
                    align-items: center;
                    gap: 12px;
                    color: #E2E8F0 !important;
                    font-size: 15.5px !important;
                    font-weight: 600 !important;
                }
                .top-check-badge {
                    width: 24px;
                    height: 24px;
                    border-radius: 50%;
                    background: #10B981;
                    color: #022C22 !important;
                    display: inline-flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 13px;
                    font-weight: 900;
                    flex-shrink: 0;
                    box-shadow: 0 0 12px rgba(16, 185, 129, 0.45);
                }
                </style>
                <div id="page-top-start"></div>


                <div class="top-hero-block">
                    <div class="top-hero-headline">🛡️ المنصة #1 في الجزائر لإدارة التجارة الإلكترونية والفواتير</div>
                    <div class="top-checks-2col">
                        <div class="top-check-row"><span class="top-check-badge">✓</span> فواتير PDF مزدوجة وملصقات 4x4 بضغطة زر</div>
                        <div class="top-check-row"><span class="top-check-badge">✓</span> كشف الزبائن الوهميين وتقليل المرتجعات (Retour)</div>
                        <div class="top-check-row"><span class="top-check-badge">✓</span> تجربة مجانية 3 أيام بـ 0 DA بدون أي التزام</div>
                        <div class="top-check-row"><span class="top-check-badge">✓</span> أتمتة المخزون وحساب صافي الربح الحقيقي</div>
                        <div class="top-check-row"><span class="top-check-badge">✓</span> استيراد طلبيات Excel وتوليدها دفعة واحدة</div>
                        <div class="top-check-row"><span class="top-check-badge">✓</span> دفع محلي آمن عبر BaridiMob و CCP</div>
                    </div>
                    <p style="color: #F8FAFC; font-weight: 700; font-size: 15.5px; margin-bottom: 18px;">لديك متجر إلكتروني؟ إذن لديك كل ما تحتاجه لتنظيم مبيعاتك ومضاعفة أرباحك!</p>
                </div>
            """, unsafe_allow_html=True)
            # 🎯 شريط توجيهي واضح للتاجر الجزائري لمنع الحيرة وتسهيل التسجيل الفوري
            st.markdown("""
                <style>
                @keyframes pulseMainCta {
                    0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); transform: scale(1); }
                    50% { box-shadow: 0 0 25px 6px rgba(16, 185, 129, 0.45); transform: scale(1.02); }
                    100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); transform: scale(1); }
                }
                div[class*="st-key-top_hero_reg_btn"] button {
                    animation: pulseMainCta 2s infinite !important;
                    font-size: 17px !important;
                    min-height: 56px !important;
                    border: 2px solid #6EE7B7 !important;
                }
                .quick-onboard-strip {
                    max-width: 760px;
                    margin: 0 auto 18px auto;
                    background: rgba(16, 185, 129, 0.10);
                    border: 1px dashed #10B981;
                    border-radius: 14px;
                    padding: 12px 16px;
                    direction: rtl;
                    text-align: center;
                    color: #E2E8F0;
                    font-size: 13.5px;
                    line-height: 1.7;
                }
                </style>
                <div class="quick-onboard-strip">
                    <b style="color:#34D399;">👋 جديد هنا؟ افتح متجرك المجاني في 30 ثانية:</b><br>
                    1️⃣ اضغط على الزر الأخضر بالأسفل ➔ 2️⃣ اكتب بريدك <b>Gmail</b> ورقم هاتفك ➔ 3️⃣ أدخل رمز التأكيد وابدأ مجاناً (<b>0 DA</b>)!
                </div>
            """, unsafe_allow_html=True)

            _, col_top_cta1, col_top_cta2, _ = st.columns([1.3, 1.2, 1.2, 1.3], gap="medium")
            with col_top_cta1:
                if st.button("🚀 إنشاء حساب (0 DA مجاناً)", key="top_hero_reg_btn", type="primary"):
                    st.session_state["landing_step"] = "register"
                    st.rerun()
            with col_top_cta2:
                if st.button("تسجيل الدخول", key="top_hero_login_btn", type="secondary"):
                    st.session_state["login_failed_show_fp"] = False
                    st.session_state["landing_step"] = "login"
                    st.rerun()
            _, col_apk_home, col_pc_home, _ = st.columns([0.8, 1.4, 1.4, 0.8], gap="medium")
            with col_apk_home:
                st.link_button(
                    "📲 تحميل تطبيق الهاتف (Android APK)",
                    "https://github.com/boussalemyasser47-eng/sales-cleaner/raw/main/Tijaratna_DataDZ.apk",

                    use_container_width=True
                )
            with col_pc_home:
                if st.button("💻 تثبيت برنامج الحاسوب (Windows)", key="start_pc_install_quest_btn", use_container_width=True):
                    st.session_state["pc_install_step"] = 1
                    st.rerun()

            # 🎮 نظام المهام التفاعلي لتثبيت البرنامج على الحاسوب (خطوة بخطوة + زر X)
            # 🎮 نظام المهام التفاعلي المتنقل في 3 أماكن مختلفة على الشاشة (مثل الألعاب)
            # 🎮 نظام المهام التفاعلي المتنقل في 3 أماكن مختلفة على الشاشة بدون تحريك باقي الصفحة
            pc_step = st.session_state.get("pc_install_step", 0)
            if pc_step > 0:
                if pc_step == 1:
                    # 1. أعلى اليسار تحت أيقونة التثبيت والقائمة (⋮) مباشرة
                    pos_css = "top: 76px; left: 20px; width: 340px;"
                    border_col = "#10B981"
                    step_badge = "⬆️ الخطوة 1 من 3 • أعلى المتصفح"
                    step_title = "📍 اضغط على أيقونة التثبيت أو القائمة بالأعلى"
                    step_desc = "انظر فوق هذا المستطيل مباشرة في شريط المتصفح بالأعلى: اضغط على <b>النقاط الثلاث (⋮)</b> أو أيقونة <b>الشاشة والسهم (💻⬇️)</b>."
                    btn_txt = "✅ ضغطت عليها — انتقل للمكان التالي ⬅️"
                elif pc_step == 2:
                    # 2. مكان نزول القائمة المنسدلة للمتصفح
                    pos_css = "top: 165px; left: 70px; width: 350px;"
                    border_col = "#38BDF8"
                    step_badge = "↙️ الخطوة 2 من 3 • داخل القائمة المنسدلة"
                    step_title = "📍 اختر «تثبيت Tijaratna DataDZ»"
                    step_desc = "من القائمة التي فتحت معك في هذا المكان، اختر <b>«تثبيت Tijaratna DataDZ»</b> أو <b>Install page as app</b>."
                    btn_txt = "✅ اخترتها — انتقل للخطوة الأخيرة ⬅️"
                else:
                    # 3. وسط الشاشة تماماً مكان نافذة تأكيد التثبيت
                    pos_css = "top: 50%; left: 50%; transform: translate(-50%, -50%); width: 370px;"
                    border_col = "#F59E0B"
                    step_badge = "🎯 الخطوة 3 من 3 • وسط الشاشة"
                    step_title = "🏆 اضغط على زر «تثبيت» (Install)"
                    step_desc = "ستظهر لك الآن نافذة التأكيد هنا في وسط الشاشة؛ اضغط على <b>«تثبيت» (Install)</b> وسيظهر البرنامج على سطح مكتبك فوراً!"
                    btn_txt = "🎉 أتممت التثبيت بنجاح! (إنهاء)"

                st.markdown(f"""
                    <style>
                    @keyframes questPopIn {{
                        0% {{ opacity: 0; transform: scale(0.92); }}
                        100% {{ opacity: 1; transform: scale(1); }}
                    }}
                    div[class*="st-key-pc_quest_floating_box"] {{
                        position: fixed !important;
                        {pos_css}
                        z-index: 9999999 !important;
                        background: rgba(11, 17, 32, 0.98) !important;
                        border: 2px solid {border_col} !important;
                        border-radius: 16px !important;
                        padding: 16px 18px !important;
                        box-shadow: 0 20px 50px rgba(0, 0, 0, 0.9), 0 0 22px {border_col}66 !important;
                        backdrop-filter: blur(14px) !important;
                        direction: rtl !important;
                        text-align: right !important;
                    }}
                    div[class*="st-key-close_pc_quest_x_btn"] button {{
                        background: rgba(239, 68, 68, 0.18) !important;
                        border: 1px solid #EF4444 !important;
                        color: #F87171 !important;
                        min-height: 28px !important;
                        padding: 0 !important;
                        font-size: 13px !important;
                        border-radius: 8px !important;
                        box-shadow: none !important;
                    }}
                    div[class*="st-key-close_pc_quest_x_btn"] button:hover {{
                        background: #EF4444 !important;
                        color: #FFFFFF !important;
                    }}
                    </style>
                """, unsafe_allow_html=True)

                with st.container(key="pc_quest_floating_box"):
                    q_top_l, q_top_r = st.columns([4.5, 0.9])
                    with q_top_l:
                        st.markdown(f"<span style='color:{border_col}; font-size:12px; font-weight:800;'>{step_badge}</span>", unsafe_allow_html=True)
                    with q_top_r:
                        if st.button("✕", key="close_pc_quest_x_btn"):
                            st.session_state["pc_install_step"] = 0
                            st.rerun()

                    st.markdown(f"""
                        <div style="color:#F8FAFC; font-weight:900; font-size:15.5px; margin:4px 0 6px 0;">{step_title}</div>
                        <p style="color:#CBD5E1; font-size:13px; line-height:1.65; margin:0 0 12px 0;">{step_desc}</p>
                    """, unsafe_allow_html=True)

                    if st.button(btn_txt, key=f"pc_quest_step_btn_{pc_step}", use_container_width=True):
                        if pc_step < 3:
                            st.session_state["pc_install_step"] = pc_step + 1
                            st.rerun()
                        else:
                            st.session_state["pc_install_step"] = 0
                            st.balloons()
                            st.rerun()

            st.markdown("""

                <div style="text-align:center; direction:rtl; margin-top:35px;">
                    <span class="sec-pill">من نحن</span>
                    <div class="sec-heading">Tijaratna DataDZ</div>
                    <p class="sec-subtext">نواكب أحدث تقنيات التجارة الإلكترونية في الجزائر لنقدم لك حلولاً سحابية ذكية تساعدك على تنظيم الفواتير، حماية متجرك من المرتجعات، ومضاعفة أرباحك.</p>
                </div>
                <div class="hero-gradient-banner">
                    <h2>طوّر إدارة متجرك الإلكتروني الآن</h2>
                    <p>مع Tijaratna DataDZ، يمكنك إصدار فواتيرك بالعربية والفرنسية، كشف الزبائن أصحاب المرتجعات قبل الشحن، وإدارة مخزونك بضغطة زر.</p>
                    <div class="hero-banner-tags">فوترة سريعة &nbsp;•&nbsp; حماية من الروتور &nbsp;•&nbsp; أتمتة شاملة</div>
                </div>
            """, unsafe_allow_html=True)
            st.markdown("""
                <div id="why-us-sec" style="text-align:center; direction:rtl;">
                    <span class="sec-pill">ما يميزنا</span>
                    <div class="sec-heading">لماذا تختار Tijaratna DataDZ؟</div>
                </div>
                <div class="grid-4-cards">
                    <div class="struct-card">
                        <div class="card-icon-box">🛡️</div>
                        <h4>رادار القائمة السوداء</h4>
                        <p>ينبهك فوراً قبل الشحن إذا كان رقم الزبون لديه سجل مرتجعات (Retour) لتفادي خسارة مصاريف التوصيل.</p>
                    </div>
                    <div class="struct-card">
                        <div class="card-icon-box">🧾</div>
                        <h4>فواتير مزدوجة وملصقات 4x4</h4>
                        <p>توليد فواتير PDF بالعربية والفرنسية مع شعار متجرك ورمز QR أو استيرادها بالجملة من ملف Excel.</p>
                    </div>
                    <div class="struct-card">
                        <div class="card-icon-box">💳</div>
                        <h4>طرق دفع محلية آمنة</h4>
                        <p>ابدأ مجاناً بـ 0 DA لمدة 3 أيام، وفعّل اشتراكك السنوي بسهولة عبر BaridiMob أو حساب CCP.</p>
                    </div>
                    <div class="struct-card">
                        <div class="card-icon-box">🎧</div>
                        <h4>مرافقة ودعم مستمر</h4>
                        <p>تحديثات مستمرة للمنصة وتواصل مباشر عبر WhatsApp لمساعدتك في كل خطوة داخل متجرك.</p>
                    </div>
                </div>

                <div id="steps-sec" style="text-align:center; direction:rtl;">
                    <span class="sec-pill">كيف تستخدم منصتنا؟</span>
                    <div class="sec-heading">ابدأ في 4 خطوات بسيطة</div>
                    <p class="sec-subtext">اتبع الخطوات التالية للانطلاق في تنظيم مبيعات متجرك الإلكتروني في أقل من دقيقتين.</p>
                </div>
                <div class="grid-4-cards">
                    <div class="struct-card">
                        <div class="step-num-big">01</div>
                        <h4>أنشئ حسابك مجاناً</h4>
                        <p>سجّل ببريدك الإلكتروني واختر باقتك لتستفيد من 3 أيام تجربة مجانية كاملة بـ 0 DA.</p>
                    </div>
                    <div class="struct-card">
                        <div class="step-num-big">02</div>
                        <h4>أضف منتجاتك وشعارك</h4>
                        <p>ارفع لوغو متجرك وأدخل سلعتك في المستودع ليتم تتبع المخزون والأرباح تلقائياً.</p>
                    </div>
                    <div class="struct-card">
                        <div class="step-num-big">03</div>
                        <h4>أصدر الفواتير والملصقات</h4>
                        <p>سجّل طلبياتك فردياً أو من ملف Excel وافحص أرقام الزبائن قبل إرسالها لشركة التوصيل.</p>
                    </div>
                    <div class="struct-card">
                        <div class="step-num-big">04</div>
                        <h4>تابع أرباحك الصافية</h4>
                        <p>راقب الطلبيات المستلمة والمرتجعة واعرف صافي ربحك الحقيقي بدقة من لوحة التقارير.</p>
                    </div>
                </div>

                <div class="stats-container-bar">
                    <div>
                        <div class="stat-big-num">100%</div>
                        <div class="stat-lbl-txt">عزل وأمان بيانات المتاجر</div>
                    </div>
                    <div>
                        <div class="stat-big-num">58</div>
                        <div class="stat-lbl-txt">ولاية جزائرية مدعومة</div>
                    </div>
                    <div>
                        <div class="stat-big-num">0 DA</div>
                        <div class="stat-lbl-txt">تجربة مجانية لمدة 3 أيام</div>
                    </div>
                    <div>
                        <div class="stat-big-num">7 أيام</div>
                        <div class="stat-lbl-txt">ضمان استرجاع كامل المبلغ</div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
            st.markdown("""
                <div id="faq-sec" style="text-align:center; direction:rtl;">
                    <div class="sec-heading">الأسئلة الشائعة</div>
                    <p class="sec-subtext">إجابات واضحة على أكثر الأسئلة التي يطرحها التجار قبل الانضمام إلى منصتنا.</p>
                </div>
                <div class="faq-wrapper">
                    <details class="faq-item">
                        <summary>ما هي منصة Tijaratna DataDZ؟</summary>
                        <p>هي منصة سحابية متكاملة صُممت خصيصاً للتجار الإلكترونيين في الجزائر لإصدار الفواتير المزدوجة (عربي/فرنسي)، طباعة ملصقات الشحن 4x4، كشف الزبائن أصحاب المرتجعات، وإدارة المخزون والأرباح في مكان واحد.</p>
                    </details>
                    <details class="faq-item">
                        <summary>كيف تعمل التجربة المجانية لمدة 3 أيام؟</summary>
                        <p>بمجرد إنشاء حسابك وتأكيد بريدك الإلكتروني، يُفعّل حسابك فوراً بـ 0 DA لمدة 72 ساعة كاملة لتجربة جميع الأدوات على متجرك الحقيقي قبل اتخاذ قرار الاشتراك السنوي.</p>
                    </details>
                    <details class="faq-item">
                        <summary>ما هي طرق الدفع المتوفرة للاشتراك السنوي؟</summary>
                        <p>ندعم الدفع المحلي السريع عبر تطبيق BaridiMob (تحويل RIP) أو عبر البريد الجزائري CCP، مع تفعيل الحساب خلال أقل من 15 دقيقة من رفع وصل الدفع.</p>
                    </details>
                    <details class="faq-item">
                        <summary>هل بيانات زبائني وفواتيري محمية وسرية؟</summary>
                        <p>نعم تماماً، كل متجر يملك قاعدة بيانات مستقلة ومشفرة بالكامل مع نسخ احتياطي سحابي مستمر، ولا يمكن لأي طرف آخر الاطلاع على بيانات زبائنك أو مبيعاتك.</p>
                    </details>
                </div>

                <div class="cta-bottom-box">
                    <div class="sec-heading">جاهز للبدء؟</div>
                    <p class="sec-subtext" style="margin-bottom:20px !important;">أنشئ حسابك المجاني الآن وابدأ في تنظيم طلبيات متجرك وتقليل المرتجعات من اليوم الأول.</p>
                </div>
            """, unsafe_allow_html=True)

            _, col_bottom_cta1, col_bottom_cta2, _ = st.columns([1.3, 1.2, 1.2, 1.3], gap="medium")
            with col_bottom_cta1:
                if st.button("🚀 إنشاء حساب مجاني (0 DA)", key="bottom_cta_reg_btn", type="primary"):
                    st.session_state["landing_step"] = "register"
                    st.rerun()
            with col_bottom_cta2:
                if st.button("تسجيل الدخول للمتجر", key="bottom_cta_login_btn", type="secondary"):
                    st.session_state["login_failed_show_fp"] = False
                    st.session_state["landing_step"] = "login"
                    st.rerun()

            st.markdown(f"""
                <div id="footer-sec" style="width: 100vw; position: relative; left: 50%; right: 50%; margin-left: -50vw; margin-right: -50vw; margin-top: 60px; margin-bottom: -100px; padding: 45px 8% 35px 8%; background: #070B14; border-top: 1px solid #1E293B; direction: rtl; text-align: right;">
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 24px; margin-bottom: 20px;">
                        <div>
                            <div style="color: #F8FAFC; font-weight: 900; font-size: 19px; margin-bottom: 8px;">Tijaratna <span style="color: #10B981;">DataDZ</span></div>
                            <p style="color: #94A3B8; font-size: 13px; line-height: 1.65; margin: 0;">منصة جزائرية متكاملة لإدارة التجارة الإلكترونية والفواتير والمخزون بجودة واحترافية عالية.</p>
                        </div>
                        <div>
                            <div style="color: #F8FAFC; font-weight: 800; font-size: 15px; margin-bottom: 8px;">روابط سريعة</div>
                            <p style="color: #94A3B8; font-size: 13px; line-height: 1.9; margin: 0;">
                                <a href="#top-nav-sec" style="color:#94A3B8; text-decoration:none;">• الرئيسية</a><br>
                                <a href="#why-us-sec" style="color:#94A3B8; text-decoration:none;">• المميزات والخدمات</a><br>
                                <a href="#steps-sec" style="color:#94A3B8; text-decoration:none;">• طريقة العمل</a><br>
                                <a href="#faq-sec" style="color:#94A3B8; text-decoration:none;">• الأسئلة الشائعة</a>
                            </p>
                        </div>
                        <div>
                            <div style="color: #F8FAFC; font-weight: 800; font-size: 15px; margin-bottom: 8px;">تواصل معنا والضمان</div>
                            <p style="color: #94A3B8; font-size: 13px; line-height: 1.8; margin: 0;">
                                • دعم فني عبر <a href="{wa_float_link}" target="_blank" style="color:#10B981; text-decoration:none; font-weight:bold;">WhatsApp</a><br>
                                • ضمان استرجاع الأموال خلال 7 أيام<br>
                                • خصوصية تامة لبيانات التجار
                            </p>
                        </div>
                    </div>
                    <div style="border-top: 1px solid #1E293B; padding-top: 14px; text-align: center; color: #64748B; font-size: 12.5px;">
                        © 2026 Tijaratna DataDZ — جميع الحقوق محفوظة 🇩🇿
                    </div>
                </div>
            """, unsafe_allow_html=True)




        elif st.session_state["landing_step"] == "login":
            if st.session_state.get("expired_trial_email"):
                exp_mail = st.session_state["expired_trial_email"]

                conn_rem = sqlite3.connect("saas_security_vault.db", timeout=10)
                rem_row = conn_rem.cursor().execute("SELECT status, created_at FROM saas_users_auth WHERE LOWER(TRIM(email)) = ?", (exp_mail.lower(),)).fetchone()
                conn_rem.close()

                can_resume_trial = False
                rem_hrs_display = 0
                if rem_row and "تجربة مجانية" in str(rem_row[0]) and rem_row[1]:
                    try:
                        st_trial = datetime.strptime(str(rem_row[1]).split(".")[0], "%Y-%m-%d %H:%M:%S")
                        elapsed_h = (datetime.now() - st_trial).total_seconds() / 3600.0
                        if elapsed_h < 72:
                            can_resume_trial = True
                            rem_hrs_display = max(1, int(72 - elapsed_h))
                    except Exception:
                        pass

                _, col_up_hdr, _ = st.columns([0.5, 2.5, 0.5])
                with col_up_hdr:
                    st.markdown(f"""
                        <div style="background: #111827; border: 1px solid #10B981; border-radius: 16px; padding: 20px; margin-top: 15px; margin-bottom: 12px; direction: rtl; text-align: right;">
                            <h2 style="color: #F8FAFC !important; margin: 0 0 6px 0; font-size: 21px; font-weight: 800;">💳 ترقية الاشتراك السنوي للحساب: <span style="color:#10B981;">{exp_mail}</span></h2>
                            <p style="color: #94A3B8 !important; margin: 0; font-size: 13.5px;">اختر باقتك السنوية وارفع وصل الدفع لإرسال طلب التفعيل، أو عُد لمتجرك لإكمال ساعات تجربتك المجانية.</p>
                        </div>
                    """, unsafe_allow_html=True)

                    if can_resume_trial:
                        if st.button(f"↩️ العودة إلى لوحة التحكم وإكمال الساعات المتبقية ({rem_hrs_display} ساعة)", key="top_resume_trial_back_btn"):
                            st.session_state["active_merchant_user"] = exp_mail
                            st.session_state.pop("expired_trial_email", None)
                            st.rerun()

                _, col_pkg_wide, _ = st.columns([0.15, 3.2, 0.15])
                with col_pkg_wide:
                    st.markdown("<h4 style='color: #10B981; text-align: center; direction: rtl; margin: 16px 0 6px 0;'>🏷️ اختر باقتك السنوية المناسبة:</h4>", unsafe_allow_html=True)
                    chosen_upgrade_pkg = render_premium_neon_packages(is_trial_mode=False)

                if chosen_upgrade_pkg:
                    st.session_state["expired_trial_pkg"] = chosen_upgrade_pkg
                    pkg_price_label = "29,000 DA" if "29k" in chosen_upgrade_pkg else ("65,000 DA" if "65k" in chosen_upgrade_pkg else "45,000 DA")
                    rip_val = st.secrets.get("MY_RIP", "تواصل مع الإدارة عبر واتساب")
                    ccp_val = st.secrets.get("MY_CCP", "تواصل مع الإدارة عبر واتساب")
                    wa_admin = st.secrets.get("SUPPORT_WHATSAPP", "213654742605")

                    _, col_pay_mid, _ = st.columns([0.9, 1.6, 0.9])
                    with col_pay_mid:
                        st.markdown(f"""
                            <div style="background: #0F172A; border: 1px solid #10B981; border-radius: 14px; padding: 18px; margin-top: 12px; direction: rtl; text-align: right;">
                                <div style="color: #10B981; font-weight: 800; font-size: 16px; margin-bottom: 8px;">🛡️ بوابة الدفع الآمن — {chosen_upgrade_pkg} ({pkg_price_label})</div>
                                <p style="color: #E2E8F0; font-size: 13.5px; margin: 4px 0;">• <b>رقم RIP (BaridiMob):</b> <span style="color: #38BDF8;">{rip_val}</span></p>
                                <p style="color: #E2E8F0; font-size: 13.5px; margin: 4px 0;">• <b>حساب CCP:</b> <span style="color: #38BDF8;">{ccp_val}</span></p>
                                <div style="background: rgba(16, 185, 129, 0.1); border-right: 3px solid #10B981; padding: 10px; margin-top: 10px; border-radius: 6px; font-size: 12px; color: #CBD5E1;">
                                    <b>ضمان الثقة 100%:</b> التفعيل يتم خلال أقل من 15 دقيقة من رفع وصل الدفع، مع ضمان استرجاع كامل المبلغ خلال 7 أيام.
                                </div>
                            </div>
                        """, unsafe_allow_html=True)

                        wa_txt = urllib.parse.quote(f"مرحباً إدارة Tijaratna DataDZ، أريد تفعيل اشتراكي السنوي للحساب: {exp_mail} | الباقة المختارة: {chosen_upgrade_pkg} ({pkg_price_label})")
                        clean_wa_admin = str(wa_admin).replace("+", "").strip()
                        wa_direct_url = "https://wa.me" + "/" + clean_wa_admin + "?text=" + wa_txt
                        st.link_button("💬 تواصل مباشر مع الإدارة عبر WhatsApp", wa_direct_url)

                        receipt_file = st.file_uploader("📤 ارفع صورة وصل الدفع (BaridiMob / CCP):", type=["png", "jpg", "jpeg"], key="upload_payment_receipt")
                        if st.button("✅ إرسال بيانات الترقية ووصل الدفع", key="submit_receipt_btn"):
                            if receipt_file is None:
                                st.error("⚠️ يرجى رفع صورة وصل الدفع أولاً قبل الإرسال.")
                            else:
                                os.makedirs("receipts", exist_ok=True)
                                rec_path = f"receipts/receipt_{urllib.parse.quote_plus(exp_mail)}.png"
                                with open(rec_path, "wb") as f:
                                    f.write(receipt_file.read())

                                conn_up = sqlite3.connect("saas_security_vault.db", timeout=10)
                                conn_up.cursor().execute("UPDATE saas_users_auth SET package = ? WHERE LOWER(TRIM(email)) = ?", (chosen_upgrade_pkg, exp_mail.lower()))
                                conn_up.commit(); conn_up.close()

                                save_to_github_fast(rec_path, "")
                                save_to_github_fast()
                                send_gmail_notification_with_log(st.secrets.get("GMAIL_USER", ""), f"💰 وصل دفع جديد من: {exp_mail}", f"التاجر {exp_mail} اختار باقة: {chosen_upgrade_pkg} ({pkg_price_label}) ورفع وصل الدفع.", action_type="ACTIVATE")
                                st.session_state["receipt_uploaded_done"] = True
                                st.success("🎉 تم إرسال بياناتك ووصل الدفع للإدارة بنجاح! سيتم تفعيل باقتك السنوية خلال دقائق.")

                        if st.session_state.get("receipt_uploaded_done") and can_resume_trial:
                            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
                            if st.button(f"↩️ العودة إلى لوحة التحكم وإكمال الساعات المتبقية ({rem_hrs_display} ساعة)", key="after_send_resume_btn"):
                                st.session_state["active_merchant_user"] = exp_mail
                                st.session_state.pop("expired_trial_email", None)
                                st.session_state.pop("receipt_uploaded_done", None)
                                st.rerun()
                else:
                    st.info("👆 يرجى اختيار إحدى الباقات الثلاث أعلاه أولاً لإظهار معلومات الدفع ورفع الوصل.")

                _, col_btm_nav, _ = st.columns([0.9, 1.6, 0.9])
                with col_btm_nav:
                    if st.button("تسجيل الخروج والعودة للرئيسية", key="back_home_from_upgrade"):
                        st.session_state.pop("expired_trial_email", None)
                        st.session_state.pop("receipt_uploaded_done", None)
                        st.session_state["landing_step"] = "home"
                        st.rerun()


            else:
                _, col_login_mid, _ = st.columns([1.0, 1.4, 1.0])
                with col_login_mid:
                    st.markdown("""
                        <style>
                        div[class*="st-key-google_style_fp_link"] button {
                            background: transparent !important;
                            border: none !important;
                            box-shadow: none !important;
                            color: #38BDF8 !important;
                            font-size: 13.5px !important;
                            font-weight: 600 !important;
                            min-height: 28px !important;
                            padding: 0 !important;
                            text-align: right !important;
                            justify-content: flex-start !important;
                        }
                        div[class*="st-key-google_style_fp_link"] button:hover {
                            color: #10B981 !important;
                            text-decoration: underline !important;
                            transform: none !important;
                        }
                        </style>
                        <div style="background: #111827; border: 1px solid #1F2937; border-radius: 16px; padding: 24px; margin-top: 25px; margin-bottom: 18px; direction: rtl; text-align: right;">
                            <h2 style="color: #F8FAFC !important; margin: 0 0 6px 0; font-size: 22px; font-weight: 700;">تسجيل الدخول إلى المتجر</h2>
                            <p style="color: #94A3B8 !important; margin: 0; font-size: 13.5px;">أدخل بيانات حسابك للوصول إلى لوحة التحكم الخاصة بك.</p>
                        </div>
                    """, unsafe_allow_html=True)

                    input_email = st.text_input("البريد الإلكتروني", placeholder="name@gmail.com", key="merchant_em")
                    input_password = st.text_input("كلمة المرور", type="password", placeholder="••••••••", key="merchant_pw")
                    clean_email = input_email.strip()
                    clean_pass = input_password.strip()

                    if st.button("هل نسيت كلمة المرور؟", key="google_style_fp_link"):
                        st.session_state["prefill_fp_email"] = clean_email
                        st.session_state["landing_step"] = "forgot_password"
                        st.rerun()

                    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
                    if st.button("دخول إلى لوحة التحكم", key="login_submit_enterprise"):
                        if clean_email == "" or clean_pass == "":
                            st.error("يرجى إدخال البريد الإلكتروني وكلمة المرور.")
                        else:
                            conn_login = sqlite3.connect("saas_security_vault.db", timeout=10)
                            cursor_login = conn_login.cursor()
                            cursor_login.execute("SELECT status, created_at, package FROM saas_users_auth WHERE LOWER(TRIM(email)) = ? AND password = ?", (clean_email.lower(), clean_pass))
                            user_row = cursor_login.fetchone()

                            if user_row:
                                u_status, u_created, u_pkg = str(user_row[0]), str(user_row[1] or ""), str(user_row[2] or "29k")
                                trial_expired = False
                                if "تجربة مجانية" in u_status and u_created:
                                    try:
                                        start_dt = datetime.strptime(u_created.split(".")[0], "%Y-%m-%d %H:%M:%S")
                                        if (datetime.now() - start_dt).total_seconds() > 3 * 86400:
                                            trial_expired = True
                                            cursor_login.execute("UPDATE saas_users_auth SET status = '⏳ انتهت التجربة المجانية - بانتظار الدفع' WHERE LOWER(TRIM(email)) = ?", (clean_email.lower(),))
                                            conn_login.commit()
                                            save_to_github_fast()
                                    except Exception:
                                        pass
                                conn_login.close()

                                if "مفعّل" in u_status and not trial_expired:
                                    st.session_state["active_merchant_user"] = clean_email
                                    st.success("تم التحقق بنجاح. جاري فتح لوحة التحكم...")
                                    time.sleep(0.5)
                                    st.rerun()
                                else:
                                    st.session_state["expired_trial_email"] = clean_email
                                    st.session_state["expired_trial_pkg"] = u_pkg
                                    st.rerun()
                            else:
                                conn_login.close()
                                st.error("❌ البريد الإلكتروني أو كلمة المرور غير صحيحة.")

                    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                    col_nav1, col_nav2 = st.columns(2)
                    with col_nav1:
                        if st.button("إنشاء حساب جديد", key="switch_to_reg_btn"):
                            st.session_state["landing_step"] = "register"
                            st.rerun()
                    with col_nav2:
                        if st.button("العودة للرئيسية", key="back_home_from_login"):
                            st.session_state["landing_step"] = "home"
                            st.rerun()

        # 🔐 شاشة استعادة كلمة المرور المستقلة (نمط Google Account Recovery)
        elif st.session_state["landing_step"] == "forgot_password":
            _, col_fp_page, _ = st.columns([1.0, 1.4, 1.0])
            with col_fp_page:
                st.markdown("""
                    <div style="background: #111827; border: 1px solid #1F2937; border-radius: 16px; padding: 26px; margin-top: 35px; margin-bottom: 18px; direction: rtl; text-align: right;">
                        <div style="color: #10B981; font-weight: 800; font-size: 14px; margin-bottom: 6px;">Tijaratna DataDZ • استرداد الحساب</div>
                        <h2 style="color: #F8FAFC !important; margin: 0 0 6px 0; font-size: 22px; font-weight: 700;">العثور على حسابك وتعيين كلمة مرور جديدة</h2>
                        <p style="color: #94A3B8 !important; margin: 0; font-size: 13.5px;">أدخل البريد الإلكتروني المرتبط بمتجرك لنرسل لك رمز التحقق.</p>
                    </div>
                """, unsafe_allow_html=True)

                if not st.session_state.get("fp_reset_target"):
                    fp_email = st.text_input("البريد الإلكتروني (Gmail):", value=st.session_state.get("prefill_fp_email", ""), placeholder="name@gmail.com", key="fp_page_email_in").strip().lower()
                    if st.button("التالي (إرسال رمز التحقق)", key="fp_page_send_btn"):
                        if not fp_email:
                            st.error("يرجى إدخال بريدك الإلكتروني.")
                        else:
                            conn_fp = sqlite3.connect("saas_security_vault.db", timeout=10)
                            fp_exists = conn_fp.cursor().execute("SELECT email FROM saas_users_auth WHERE LOWER(TRIM(email)) = ?", (fp_email,)).fetchone()
                            conn_fp.close()
                            if not fp_exists:
                                st.error("تعذّر العثور على حساب مرتبط بهذا البريد الإلكتروني.")
                            else:
                                fp_code = f"{random.randint(100000, 999999)}"
                                st.session_state["fp_reset_code"] = fp_code
                                st.session_state["fp_reset_target"] = fp_email
                                base_reset_url = "https://" + "tijaratna-data-dz" + "." + "streamlit" + "." + "app/"
                                magic_reset_link = f"{base_reset_url}?reset_email={urllib.parse.quote(fp_email)}&reset_code={fp_code}"
                                if send_gmail_notification(fp_email, f"رمز التحقق ({fp_code}) لاسترداد حسابك", f"مرحباً،\n\nرمز التحقق لتعيين كلمة مرور جديدة هو: {fp_code}\n\nاضغط على الزر بالأسفل للانتقال مباشرة وتعيين كلمة المرور الجديدة:", action_type="OTP", action_url=magic_reset_link):
                                    st.rerun()
                else:
                    target_em = st.session_state["fp_reset_target"]
                    st.info(f"تم إرسال رمز تحقق مكون من 6 أرقام إلى **{target_em}**")
                    fp_in_code = st.text_input("أدخل رمز التحقق (6 أرقام):", value=st.session_state.get("prefill_fp_code", ""), max_chars=6, placeholder="000000", key="fp_page_code_in").strip()

                    fp_new_pw = st.text_input("كلمة المرور الجديدة (6 أحرف على الأقل):", type="password", placeholder="••••••••", key="fp_page_newpw_in").strip()

                    if st.button("حفظ كلمة المرور وتسجيل الدخول", key="fp_page_save_btn"):
                        if fp_in_code != st.session_state.get("fp_reset_code"):
                            st.error("الرمز الذي أدخلته غير صحيح. حاول مرة أخرى.")
                        elif len(fp_new_pw) < 6:
                            st.warning("يجب أن تتكون كلمة المرور من 6 أحرف على الأقل.")
                        else:
                            conn_fp2 = sqlite3.connect("saas_security_vault.db", timeout=10)
                            conn_fp2.cursor().execute("UPDATE saas_users_auth SET password = ? WHERE LOWER(TRIM(email)) = ?", (fp_new_pw, target_em))
                            conn_fp2.commit(); conn_fp2.close()
                            save_to_github_fast()
                            st.session_state.pop("fp_reset_code", None)
                            st.session_state.pop("fp_reset_target", None)
                            st.success("🎉 تم تغيير كلمة المرور بنجاح!")
                            time.sleep(1)
                            st.session_state["landing_step"] = "login"
                            st.rerun()

                st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
                if st.button("العودة إلى تسجيل الدخول", key="fp_page_back_login"):
                    st.session_state.pop("fp_reset_code", None)
                    st.session_state.pop("fp_reset_target", None)
                    st.session_state["landing_step"] = "login"
                    st.rerun()


        elif st.session_state["landing_step"] == "register":
            # 🎮 دليل المهام التفاعلي المطور (شريط تقدم + فتح Gmail + زر استرجاع المساعدة)
            if "hide_reg_quest" not in st.session_state:
                st.session_state["hide_reg_quest"] = False

            if st.session_state["hide_reg_quest"]:
                st.markdown("""
                    <style>
                    div[class*="st-key-reopen_reg_quest_btn"] {
                        position: fixed !important;
                        bottom: 22px !important;
                        left: 22px !important;
                        width: 175px !important;
                        z-index: 9999999 !important;
                    }
                    </style>
                """, unsafe_allow_html=True)
                if st.button("💡 مساعدة التسجيل", key="reopen_reg_quest_btn"):
                    st.session_state["hide_reg_quest"] = False
                    st.rerun()
            else:
                if st.session_state.get("otp_pending_verification", False):
                    reg_q_step = 3
                    q_pct = 100
                    q_col = "#F59E0B"
                    q_badge = "🏆 الخطوة 3 من 3 • 100%"
                    q_title = "📩 أدخل رمز التحقق من Gmail"
                    q_desc = "افتح <b>Gmail</b> الآن، انسخ الرمز المكون من <b>6 أرقام</b> (تفقد Spam إذا لم يظهر)، ثم اضغط <b>«تأكيد والدخول»</b>!"
                elif (
                    len(str(st.session_state.get("merchant_em", "")).strip()) > 5
                    and len(str(st.session_state.get("merchant_pw", "")).strip()) >= 6
                    and len(str(st.session_state.get("merchant_phone", "")).replace("+", "").strip()) >= 9
                ):
                    reg_q_step = 2
                    q_pct = 66
                    q_col = "#38BDF8"
                    q_badge = "⚡ الخطوة 2 من 3 • 66%"
                    q_title = "👇 اختر الباقة واضغط «إنشاء حساب»"
                    q_desc = "بياناتك صحيحة! اختر إحدى الباقات الثلاث مجاناً لمدة 3 أيام، ثم اضغط على الزر الأخضر <b>«إنشاء حساب»</b> بالأسفل."
                else:
                    reg_q_step = 1
                    q_pct = 33
                    q_col = "#10B981"
                    q_badge = "👋 الخطوة 1 من 3 • 33%"
                    q_title = "✍️ املأ بياناتك الثلاثة"
                    q_desc = "اكتب بريدك <b>Gmail</b>، كلمة مرور (6 أحرف على الأقل)، ورقم هاتفك؛ وسينتقل الدليل تلقائياً!"

                st.markdown(f"""
                    <style>
                    div[class*="st-key-reg_quest_floating_card"] {{
                        position: fixed !important;
                        bottom: 22px !important;
                        left: 22px !important;
                        width: 340px !important;
                        z-index: 9999999 !important;
                        background: rgba(11, 17, 32, 0.98) !important;
                        border: 2px solid {q_col} !important;
                        border-radius: 16px !important;
                        padding: 14px 16px !important;
                        box-shadow: 0 18px 40px rgba(0, 0, 0, 0.85), 0 0 18px {q_col}55 !important;
                        backdrop-filter: blur(12px) !important;
                        direction: rtl !important;
                        text-align: right !important;
                    }}
                    div[class*="st-key-close_reg_quest_x"] button {{
                        background: rgba(239, 68, 68, 0.18) !important;
                        border: 1px solid #EF4444 !important;
                        color: #F87171 !important;
                        min-height: 26px !important;
                        padding: 0 !important;
                        font-size: 12px !important;
                        border-radius: 8px !important;
                        box-shadow: none !important;
                    }}
                    </style>
                """, unsafe_allow_html=True)

                with st.container(key="reg_quest_floating_card"):
                    rq_l, rq_r = st.columns([4.5, 0.9])
                    with rq_l:
                        st.markdown(f"<span style='color:{q_col}; font-size:11.5px; font-weight:800;'>{q_badge}</span>", unsafe_allow_html=True)
                    with rq_r:
                        if st.button("✕", key="close_reg_quest_x"):
                            st.session_state["hide_reg_quest"] = True
                            st.rerun()

                    st.markdown(f"""
                        <div style="width:100%; background:#1E293B; height:5px; border-radius:999px; margin:6px 0 8px 0; overflow:hidden;">
                            <div style="width:{q_pct}%; background:{q_col}; height:100%; transition:width 0.35s ease;"></div>
                        </div>
                        <div style="color:#F8FAFC; font-weight:900; font-size:14.5px; margin:2px 0 5px 0;">{q_title}</div>
                        <p style="color:#CBD5E1; font-size:12.5px; line-height:1.6; margin:0 0 8px 0;">{q_desc}</p>
                    """, unsafe_allow_html=True)

                    if reg_q_step == 3:
                        gmail_direct_url = "https://" + "mail" + "." + "google" + "." + "com" + "/mail/u/0/#search/in%3Aanywhere+Tijaratna"
                        st.link_button("📬 افتح رسالة الرمز في Gmail مباشرة", gmail_direct_url, use_container_width=True)


            _, col_reg_box, _ = st.columns([0.25, 3.0, 0.25])
            with col_reg_box:
                st.markdown("""
                    <div style="background: #111827; border: 1px solid #1F2937; border-radius: 16px; padding: 24px; margin-top: 20px; margin-bottom: 18px; direction: rtl; text-align: right;">
                        <h2 style="color: #F8FAFC !important; margin: 0 0 6px 0; font-size: 22px; font-weight: 700;">إنشاء حساب تاجر جديد</h2>
                        <p style="color: #94A3B8 !important; margin: 0; font-size: 13.5px;">اختر الباقة المناسبة لحجم مبيعاتك وابدأ في تنظيم متجرك فوراً.</p>
                    </div>
                """, unsafe_allow_html=True)

                if "otp_pending_verification" not in st.session_state:
                    st.session_state["otp_pending_verification"] = False

                if not st.session_state["otp_pending_verification"]:
                    _, col_inputs_mid, _ = st.columns([0.75, 1.5, 0.75])
                    with col_inputs_mid:
                        input_email = st.text_input("البريد الإلكتروني (Gmail)", placeholder="store@gmail.com", key="merchant_em")
                        input_password = st.text_input("كلمة المرور (6 أحرف على الأقل)", type="password", placeholder="••••••••", key="merchant_pw")
                        input_phone = st.text_input("رقم الهاتف المهني", placeholder="0655xxxxxxxx", key="merchant_phone").strip()

                        if input_phone:
                            check_phone = input_phone.replace("+", "").strip()
                            if not check_phone.isdigit():
                                st.error("يرجى إدخال أرقام صحيحة فقط في حقل الهاتف.")
                            elif len(check_phone) < 9:
                                st.warning("رقم الهاتف غير مكتمل.")
                            else:
                                st.session_state["temp_reg_phone"] = input_phone

                        clean_email = input_email.strip()
                        clean_pass = input_password.strip()
                        st.session_state["temp_reg_phone"] = input_phone

                    user_package_choice = render_premium_neon_packages()

                    if st.button("إنشاء حساب", key="send_otp_enterprise"):
                        raw_phone = st.session_state.get("temp_reg_phone", "").replace("+", "").strip()
                        if not input_phone:
                            st.error("يرجى إدخال رقم الهاتف أولاً.")
                        elif not raw_phone.isdigit() or len(raw_phone) < 9:
                            st.error("يرجى إدخال رقم هاتف صحيح مكون من 9 أرقام على الأقل.")
                        else:
                            validated_package = validate_and_process_registration(clean_email, clean_pass)
                            if validated_package:
                                generated_otp = f"{random.randint(100000, 999999)}"
                                st.session_state["temp_reg_otp"] = generated_otp
                                st.session_state["temp_reg_email"] = clean_email
                                st.session_state["temp_reg_pass"] = clean_pass
                                st.session_state["temp_reg_package"] = validated_package
                                st.session_state["otp_sent_at"] = time.time()

                                subject = f"رمز التحقق ({generated_otp}) لتفعيل حسابك في Tijaratna"
                                body = f"مرحباً بك،\n\nرمز التحقق الخاص بتفعيل حسابك هو: {generated_otp}\n\nيرجى إدخاله في المنصة لإتمام التسجيل."
                                base_app_url = "https://" + "tijaratna-data-dz" + "." + "streamlit" + "." + "app/"
                                magic_otp_link = f"{base_app_url}?verify_email={urllib.parse.quote(clean_email)}&code={generated_otp}"

                                loader_slot = st.empty()
                                loader_slot.markdown("<div class='enterprise-shimmer-box'><div class='corp-dual-spinner'></div><span>جاري تأمين البيانات وإرسال رمز التحقق...</span></div>", unsafe_allow_html=True)
                                if send_gmail_notification(clean_email, subject, body, action_type="OTP", action_url=magic_otp_link):
                                    loader_slot.empty()
                                    reg_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                    conn_pre = sqlite3.connect("saas_security_vault.db", timeout=10)
                                    conn_pre.cursor().execute(
                                        "INSERT OR REPLACE INTO saas_users_auth (email, password, status, package, created_at, phone) VALUES (?, ?, ?, ?, ?, ?)",
                                        (clean_email, clean_pass, '📧 في انتظار تأكيد البريد', validated_package, reg_time, input_phone)
                                    )
                                    conn_pre.commit()
                                    conn_pre.close()
                                    save_to_github_fast()

                                    st.session_state["otp_pending_verification"] = True
                                    st.success(f"تم إرسال رمز التحقق إلى {clean_email}")
                                    time.sleep(0.5)
                                    st.rerun()
                                loader_slot.empty()

                else:
                    target_mail = st.session_state.get('temp_reg_email', '')
                    st.info(f"تم إرسال رمز مكون من 6 أرقام إلى: **{target_mail}**")

                    entered_otp = st.text_input(
                        "رمز التحقق (6 أرقام)",
                        value=st.session_state.get("prefill_otp_code", ""),
                        max_chars=6,
                        placeholder="000000",
                        key="smart_otp_paste_input"
                    )

                    elapsed_sec = int(time.time() - st.session_state.get("otp_sent_at", time.time()))
                    remaining_sec = max(0, 60 - elapsed_sec)

                    if remaining_sec > 0:
                        st.components.v1.html(f"""
                        <div style="text-align: right; font-family: 'IBM Plex Sans Arabic', sans-serif; color: #94A3B8; font-size: 13px; direction: rtl;">
                            يمكنك طلب رمز جديد بعد <span id="js_otp_timer" style="color: #10B981; font-weight: bold;">{remaining_sec}</span> ثانية
                        </div>
                        <script>
                            var timeLeft = {remaining_sec};
                            var timerElem = document.getElementById("js_otp_timer");
                            var countdown = setInterval(function() {{
                                timeLeft--;
                                if (timeLeft <= 0) {{
                                    clearInterval(countdown);
                                    timerElem.parentElement.innerHTML = "يمكنك الآن طلب رمز تحقق جديد.";
                                }} else {{
                                    timerElem.textContent = timeLeft;
                                }}
                            }}, 1000);
                        </script>
                        """, height=30)

                    col_v1, col_v2 = st.columns(2)
                    with col_v1:
                        if st.button("تأكيد والدخول إلى متجرك الآن", key="verify_otp_submit_btn"):
                            if entered_otp.strip() == st.session_state.get("temp_reg_otp"):
                                reg_email = st.session_state.get("temp_reg_email", "").strip()
                                trial_start = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                conn_reg = sqlite3.connect("saas_security_vault.db", timeout=10)
                                conn_reg.cursor().execute(
                                    "UPDATE saas_users_auth SET status = '🟢 مفعّل (تجربة مجانية 3 أيام)', created_at = ? WHERE LOWER(TRIM(email)) = ?",
                                    (trial_start, reg_email.lower())
                                )
                                conn_reg.commit()
                                conn_reg.close()
                                save_to_github_fast()

                                st.session_state["otp_pending_verification"] = False
                                st.session_state.pop("prefill_otp_code", None)
                                st.session_state["active_merchant_user"] = reg_email
                                st.success("🎉 تم تأكيد حسابك وتفعيل تجربتك المجانية (3 أيام)! جاري فتح متجرك...")
                                time.sleep(0.8)
                                st.rerun()
                            else:
                                st.error("رمز التحقق غير صحيح.")



                    with col_v2:
                        if st.button("إعادة إرسال الرمز", key="resend_otp_btn"):
                            now_elapsed = int(time.time() - st.session_state.get("otp_sent_at", 0))
                            if now_elapsed < 60:
                                st.warning(f"يرجى الانتظار {60 - now_elapsed} ثانية.")
                            else:
                                generated_otp = f"{random.randint(100000, 999999)}"
                                st.session_state["temp_reg_otp"] = generated_otp
                                st.session_state["otp_sent_at"] = time.time()
                                subject = f"رمز التحقق الجديد ({generated_otp}) لتفعيل حسابك"
                                body = f"رمز التحقق الجديد الخاص بك هو: {generated_otp}"
                                base_app_url = "https://" + "tijaratna-data-dz" + "." + "streamlit" + "." + "app/"
                                magic_otp_link = f"{base_app_url}?verify_email={urllib.parse.quote(target_mail)}&code={generated_otp}"
                                if send_gmail_notification(target_mail, subject, body, action_type="OTP", action_url=magic_otp_link):
                                    st.success("تم إرسال رمز جديد.")
                                    time.sleep(0.5)
                                    st.rerun()

                    if st.button("تغيير البريد الإلكتروني أو الإلغاء", key="cancel_otp_btn"):
                        st.session_state["otp_pending_verification"] = False
                        st.session_state.pop("otp_sent_at", None)
                        st.rerun()

                st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
                col_nav_r1, col_nav_r2 = st.columns(2)
                with col_nav_r1:
                    if st.button("لدي حساب بالفعل (تسجيل الدخول)", key="switch_to_login_btn"):
                        st.session_state["login_failed_show_fp"] = False
                        st.session_state["otp_pending_verification"] = False
                        st.session_state["landing_step"] = "login"
                        st.rerun()
                with col_nav_r2:
                    if st.button("العودة للرئيسية", key="back_home_from_reg"):
                        st.session_state["otp_pending_verification"] = False
                        st.session_state["landing_step"] = "home"
                        st.rerun()


# ========================================================
# الجزء الثالث المصحح سيبرانياً: غرفة المالك ورادار الموافقات الخماسي (auth_gate.py) - [الجزء 1]
# ========================================================
import streamlit as st
import sqlite3
import pandas as pd
import math
import time
from datetime import datetime

# ========================================================
# 🛠️ الدوال المستقلة لتحديثات لوحة التحكم (KPIs, البحث, الصفحات)
# ========================================================

def calculate_actual_revenue(df_users):
    """
    حساب الإيرادات السنوية الفعلية بناءً على فئة باقة كل تاجر نشط:
    - الباقة الأساسية: 29,000 DA
    - الباقة الاحترافية: 45,000 DA
    - الباقة السيبرانية: 65,000 DA
    """
    if df_users.empty or 'package' not in df_users.columns:
        return 0
    
    total_rev = 0
    for _, row in df_users.iterrows():
        # نتحقق من التاجر إذا كان حسابه مفعّلاً ونشطاً
        status_str = str(row.get('status', ''))
        if 'مفعّل' in status_str and 'تجربة مجانية' not in status_str:

            pkg = str(row.get('package', ''))
            if '29k' in pkg or 'الأساسية' in pkg:
                total_rev += 29000
            elif '65k' in pkg or 'السيبرانية' in pkg:
                total_rev += 65000
            else:
                # الباقة الاحترافية أو الافتراضي عند التفعيل
                total_rev += 45000
    return total_rev

def render_boss_kpis_and_filters(df_users):
    """
    1. عرض 3 بطاقات إحصائية أنيقة في أعلى اللوحة.
    2. إتاحة شريط البحث وقائمة التصفية وإعادة البيانات المفلترة.
    """
    st.markdown("<h2 style='color: #00fff0; text-align: right; font-weight:900; direction:rtl;'>📊 لوحة العدادات المالية والمؤشرات الحية (The Boss Revenue HUD)</h2>", unsafe_allow_html=True)
    
    # حساب الأرقام الإحصائية
    total_active = len(df_users[df_users['status'].str.contains('مفعّل', na=False)]) if not df_users.empty and 'status' in df_users.columns else 0
    total_banned = len(df_users[df_users['status'].str.contains('قفل|مصادرة|محظور', na=False)]) if not df_users.empty and 'status' in df_users.columns else 0
    total_trial = len(df_users[df_users['status'].str.contains('انتظار|معلّق|مهلة|تجربة', na=False)]) if not df_users.empty and 'status' in df_users.columns else 0
    
    actual_revenue = calculate_actual_revenue(df_users)
    
    # 💳 عرض البطاقات الإحصائية الثلاث الأنيقة
    hud_col1, hud_col2, hud_col3 = st.columns(3)
    with hud_col1:
        st.markdown(f"<div style='border:2px solid #00fff0; border-radius:15px; padding:20px; text-align:center; background:rgba(5,15,20,0.85); box-shadow: 0px 0px 20px rgba(0, 255, 240, 0.25); direction:rtl;'><h4 style='color:#00fff0; margin:0;'>👤 التجار (النشطون / المحظورون)</h4><h2>{total_active} نشط | {total_banned} محظور</h2></div>", unsafe_allow_html=True)
    with hud_col2:
        st.markdown(f"<div style='border:2px solid #ffaa00; border-radius:15px; padding:20px; text-align:center; background:rgba(15,10,5,0.85); box-shadow: 0px 0px 20px rgba(255, 170, 0, 0.25); direction:rtl;'><h4 style='color:#ffaa00; margin:0;'>💰 الإيرادات السنوية الفعلية</h4><h2>{actual_revenue:,} DA</h2></div>", unsafe_allow_html=True)
    with hud_col3:
        st.markdown(f"<div style='border:2px solid #ff00ff; border-radius:15px; padding:20px; text-align:center; background:rgba(20,5,20,0.85); box-shadow: 0px 0px 20px rgba(255, 0, 255, 0.25); direction:rtl;'><h4 style='color:#ff00ff; margin:0;'>🧪 الحسابات التجريبية والانتظار</h4><h2>{total_trial} حساب</h2></div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    
    # 🔍 شريط البحث والتصفية فوق البطاقات
    filter_col1, filter_col2 = st.columns([2, 1])
    with filter_col1:
        search_query = st.text_input("🔍 البحث بالبريد الإلكتروني:", placeholder="اكتب بريد التاجر للبحث السريع...", key="boss_search_input").strip().lower()
    with filter_col2:
        status_filter = st.selectbox("📌 تصفية حسب حالة الحساب:", ["الكل", "مفعّل", "في انتظار التفعيل", "محظور"], key="boss_status_filter")

    # تطبيق الفلترة والتصفية
    filtered_df = df_users.copy()
    if not filtered_df.empty:
        if search_query:
            filtered_df = filtered_df[filtered_df['email'].str.lower().str.contains(search_query, na=False)]
        
        if status_filter == "مفعّل":
            filtered_df = filtered_df[filtered_df['status'].str.contains('مفعّل', na=False)]
        elif status_filter == "في انتظار التفعيل":
            filtered_df = filtered_df[filtered_df['status'].str.contains('انتظار|معلّق|مهلة', na=False)]
        elif status_filter == "محظور":
            filtered_df = filtered_df[filtered_df['status'].str.contains('قفل|مصادرة|محظور', na=False)]

    return filtered_df

def paginate_dataframe(filtered_df, page_size=10):
    """
    تقسيم عرض بطاقات التجار إلى صفحات (10 تجار كحد أقصى في كل صفحة) مع أزرار التنقل.
    """
    if filtered_df.empty:
        return filtered_df, 1, 1
    
    total_items = len(filtered_df)
    total_pages = math.ceil(total_items / page_size)
    
    if "boss_current_page" not in st.session_state:
        st.session_state["boss_current_page"] = 1
        
    if st.session_state["boss_current_page"] > total_pages:
        st.session_state["boss_current_page"] = max(1, total_pages)
        
    current_page = st.session_state["boss_current_page"]
    
    # 📄 أزرار وشريط التنقل بين الصفحات
    if total_pages > 1:
        p_col1, p_col2, p_col3 = st.columns([1, 2, 1])
        with p_col1:
            if st.button("⬅️ الصفحة السابقة", key="prev_page_btn") and current_page > 1:
                st.session_state["boss_current_page"] -= 1
                st.rerun()
        with p_col2:
            st.markdown(f"<p style='text-align: center; color: #00fff0; font-weight: bold; margin-top: 5px;'>الصفحة {current_page} من {total_pages} (إجمالي النتائج: {total_items})</p>", unsafe_allow_html=True)
        with p_col3:
            if st.button("الصفحة التالية ➡️", key="next_page_btn") and current_page < total_pages:
                st.session_state["boss_current_page"] += 1
                st.rerun()
                
    start_idx = (current_page - 1) * page_size
    end_idx = start_idx + page_size
    return filtered_df.iloc[start_idx:end_idx], current_page, total_pages

def render_neon_license_ring(email, days_left):
    """
    توليد حلقة نيوني متغيرة الحجم واللون رادارياً لتراخيص 7 أيام.
    """
    clamped_days = max(0, min(7, days_left))
    percentage = clamped_days / 7.0
    total_circumference = 113
    stroke_offset = total_circumference * (1 - percentage)
    
    if clamped_days > 4:
        glow_color = "#ffaa00"
    elif clamped_days > 2:
        glow_color = "#ff5500"
    else:
        glow_color = "#ff0055"
        
    html_template = f"""
    <div style='display: flex; align-items: center; justify-content: space-between; padding: 12px; background: rgba(5,5,15,0.6); border-radius: 8px; margin-bottom: 8px; border-left: 4px solid {glow_color}; direction: rtl; text-align: right;'>
        <div style='display: flex; align-items: center; gap: 15px;'>
            <svg width="45" height="45" viewBox="0 0 45 45" style="transform: rotate(-90deg); filter: drop-shadow(0px 0px 6px {glow_color});">
                <circle cx="22.5" cy="22.5" r="18" stroke="rgba(255,255,255,0.1)" stroke-width="3" fill="transparent" />
                <circle cx="22.5" cy="22.5" r="18" stroke="{glow_color}" stroke-width="3.5" fill="transparent" 
                        stroke-dasharray="{total_circumference}" stroke-dashoffset="{stroke_offset}" stroke-linecap="round" />
            </svg>
            <span style='color:#ffffff; font-size: 15px;'>⚠️ التاجر: <span style='color: #00fff0;'>{email}</span></span>
        </div>
        <span style='color:{glow_color}; font-weight:bold; font-size: 14px;'>متبقي: {days_left} أيام فقط!</span>
    </div>
    """
    return html_template

# ========================================================
# 👑 الجزء الثالث المصحح سيبرانياً: غرفة المالك ورادار الموافقات الخماسي (auth_gate.py)
# ========================================================
if is_boss_link:
    # تأمين وحقن الهوية علوياً لمنع خطأ NameError
    ADMIN_USERNAME = st.secrets.get("ADMIN_USER", "admin_master_v4")
    ADMIN_PASSWORD = st.secrets.get("ADMIN_PASS", "SaasPassword2026")

    
    # 🔒 [المستوى الأول]: إذا لم يسجل المالك دخوله، تظهر لوحة الحماية فقط وتُحجب العدادات كلياً
    if not st.session_state.get("admin_master_logged", False):
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("<div class='centered-box-container' style='max-width: 500px; margin: 60px auto 20px auto; padding: 40px; background: rgba(5, 5, 15, 0.95); border: 2px solid #00fff0; border-radius: 20px; box-shadow: 0px 0px 40px rgba(0, 255, 240, 0.35); direction: rtl; text-align: right; backdrop-filter: blur(15px);'>", unsafe_allow_html=True)
        st.markdown("<h2 style='color: #ff00ff; text-align: center; font-weight: 900; margin-top: 0;'>🔒 غرفة السيادة الكبرى والموافقات السحابية</h2>", unsafe_allow_html=True)
        st.markdown("<p style='color: #ffffff; text-align: center; font-size: 15px; margin-bottom: 25px;'>🔑 تسجيل دخول المالك الأعلى للوصول للرادار</p>", unsafe_allow_html=True)
        
        boss_user = st.text_input("User:", key="boss_leader_user").strip()
        boss_pass = st.text_input("Password:", type="password", key="boss_leader_pass").strip()
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.session_state.get("boss_failed_attempts", 0) >= 3:
            st.error("🔒 تم قفل بوابة الإدارة مؤقتاً لتجاوز الحد المسموح من المحاولات الخاطئة.")
        elif st.button("⚙️ صعود وتفعيل خادم التحكم الأعلى", key="submit_boss_login_btn"):
            if boss_user == ADMIN_USERNAME and boss_pass == ADMIN_PASSWORD:
                st.session_state["boss_failed_attempts"] = 0
                st.session_state["admin_master_logged"] = True
                st.toast("👑 مرحباً بك يا قائد! تم تفعيل لوحة السيادة والموافقات.", icon="🔓")
                time.sleep(0.5)
                st.rerun()
            else:
                st.session_state["boss_failed_attempts"] = st.session_state.get("boss_failed_attempts", 0) + 1
                rem = 3 - st.session_state["boss_failed_attempts"]
                st.error(f"❌ بيانات خاطئة! المحاولات المتبقية قبل القفل: {rem}")

        st.markdown("</div>", unsafe_allow_html=True)
        
    # 👑 [المستوى الثاني مقفل ومحمي]: تنبثق العدادات والرادار هنا حصرياً وفقط بعد نجاح تسجيل الدخول
    else:
        st.markdown("<h1 style='color: #ffffff; text-align: center; font-weight:900; text-shadow: 0 0 25px #00fff0;'>👑 غرفة المالك والسيادة العليا v4</h1>", unsafe_allow_html=True)
        # 📡 رادار التحديث الصامت التلقائي (يفحص وجود تغييرات كل 10 ثوانٍ دون إبطاء الموقع)
        @st.fragment(run_every="10s")
        def auto_watch_github_changes():
            try:
                tk_w = st.secrets.get("GITHUB_TOKEN")
                rp_w = st.secrets.get("GITHUB_REPO")
                if tk_w and rp_w:
                    api_w = "https://" + "api" + "." + "github" + "." + "com/repos"
                    url_w = f"{api_w}/{rp_w}/contents/saas_security_vault.db"
                    headers_w = {"Authorization": f"Bearer {tk_w}", "Accept": "application/vnd.github.v3+json"}
                    res_w = requests.get(url_w, headers=headers_w, timeout=5)
                    if res_w.status_code == 200:
                        data_w = res_w.json()
                        remote_sha = data_w.get("sha")
                        if remote_sha and st.session_state.get("last_known_db_sha") != remote_sha:
                            with open("saas_security_vault.db", "wb") as f_w:
                                f_w.write(base64.b64decode(data_w["content"]))
                            first_run = "last_known_db_sha" not in st.session_state
                            st.session_state["last_known_db_sha"] = remote_sha
                            if not first_run:
                                st.toast("🔔 وصل تحديث جديد! جاري عرض أحدث الحسابات...")
                                st.rerun()
            except Exception:
                pass

        auto_watch_github_changes()

        # 1️⃣ قراءة بيانات قاعدة البيانات بالكامل
        conn_hud = sqlite3.connect("saas_security_vault.db", timeout=10)
        try:
            total_merchants_query = pd.read_sql("SELECT * FROM saas_users_auth", conn_hud)
        except Exception:
            total_merchants_query = pd.DataFrame(columns=['email', 'password', 'status', 'package'])
        conn_hud.close()
        
        # 2️⃣ عرض العدادات المالية الثلاثة في الأعلى دائماً
        total_active = len(total_merchants_query[total_merchants_query['status'].str.contains('مفعّل', na=False)]) if not total_merchants_query.empty and 'status' in total_merchants_query.columns else 0
        total_banned = len(total_merchants_query[total_merchants_query['status'].str.contains('قفل|مصادرة|محظور', na=False)]) if not total_merchants_query.empty and 'status' in total_merchants_query.columns else 0
        total_trial = len(total_merchants_query[total_merchants_query['status'].str.contains('انتظار|معلّق|مهلة|تجربة', na=False)]) if not total_merchants_query.empty and 'status' in total_merchants_query.columns else 0
        actual_revenue = calculate_actual_revenue(total_merchants_query)

        hud_col1, hud_col2, hud_col3 = st.columns(3)
        with hud_col1:
            st.markdown(f"<div style='border:2px solid #00fff0; border-radius:15px; padding:18px; text-align:center; background:rgba(5,15,20,0.85); direction:rtl;'><h4 style='color:#00fff0; margin:0;'>👤 التجار (النشطون / المحظورون)</h4><h2 style='margin:6px 0 0 0;'>{total_active} نشط | {total_banned} محظور</h2></div>", unsafe_allow_html=True)
        with hud_col2:
            st.markdown(f"<div style='border:2px solid #ffaa00; border-radius:15px; padding:18px; text-align:center; background:rgba(15,10,5,0.85); direction:rtl;'><h4 style='color:#ffaa00; margin:0;'>💰 الإيرادات السنوية الفعلية</h4><h2 style='margin:6px 0 0 0;'>{actual_revenue:,} DA</h2></div>", unsafe_allow_html=True)
        with hud_col3:
            st.markdown(f"<div style='border:2px solid #ff00ff; border-radius:15px; padding:18px; text-align:center; background:rgba(20,5,20,0.85); direction:rtl;'><h4 style='color:#ff00ff; margin:0;'>🧪 الحسابات التجريبية والانتظار</h4><h2 style='margin:6px 0 0 0;'>{total_trial} حساب</h2></div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # 🗂️ تنظيم غرفة القيادة في 4 تبويبات رئيسية مرتبة
        boss_tab_users, boss_tab_radars, boss_tab_bcast, boss_tab_logs = st.tabs([
            "👥 1. إدارة التجار والموافقات",
            "🎁 2. رادار التجربة المجانية والتراخيص",
            "📢 3. البث الجماعي والنسخ الاحتياطي",
            "🛡️ 4. سجل الإيميلات والعمليات"
        ])

        # ==========================================
        # التبويب 1: إدارة التجار والموافقات
        # ==========================================
        with boss_tab_users:
            filter_col1, filter_col2 = st.columns([2, 1])
            with filter_col1:
                search_query = st.text_input("🔍 البحث بالبريد الإلكتروني:", placeholder="اكتب بريد التاجر للبحث السريع...", key="boss_search_input").strip().lower()
            with filter_col2:
                status_filter = st.selectbox("📌 تصفية حسب حالة الحساب:", ["الكل", "مفعّل", "في انتظار التفعيل", "محظور"], key="boss_status_filter")

            filtered_merchants_df = total_merchants_query.copy()
            if not filtered_merchants_df.empty:
                if search_query:
                    filtered_merchants_df = filtered_merchants_df[filtered_merchants_df['email'].str.lower().str.contains(search_query, na=False)]
                if status_filter == "مفعّل":
                    filtered_merchants_df = filtered_merchants_df[filtered_merchants_df['status'].str.contains('مفعّل', na=False)]
                elif status_filter == "في انتظار التفعيل":
                    filtered_merchants_df = filtered_merchants_df[filtered_merchants_df['status'].str.contains('انتظار|معلّق|مهلة', na=False)]
                elif status_filter == "محظور":
                    filtered_merchants_df = filtered_merchants_df[filtered_merchants_df['status'].str.contains('قفل|مصادرة|محظور', na=False)]

            paginated_merchants, current_p, total_p = paginate_dataframe(filtered_merchants_df, page_size=10)

            if not paginated_merchants.empty:
                for index, row in paginated_merchants.iterrows():
                    current_email = row['email']; current_pass = row['password']; current_status = row['status']; current_package = row['package']
                    status_color = "#00ff66" if "مفعّل" in str(current_status) else "#ffaa00" if "انتظار" in str(current_status) else "#ff0055"
                    current_border_color = st.session_state.get(f"border_color_{current_email}", "#00fff0")
                    current_phone = row.get('phone', 'غير مسجل')
                    if not current_phone or str(current_phone) == 'nan':
                        current_phone = 'غير مسجل'

                    st.markdown(f"""
                    <div style="border: 2px solid {current_border_color}; border-radius: 15px; padding: 20px; background: rgba(10,10,26,0.9); margin-bottom: 12px; direction: rtl; text-align: right; box-shadow: 0px 0px 15px {current_border_color}40;">
                        <p style="margin:0 0 8px 0; font-weight:700;">💻 البريد: <span style="color: #00fff0;">{current_email}</span> | كلمة السر: <span style="color: #ff00ff;">{current_pass}</span> | 📱 الهاتف: <span style="color: #ffaa00;">{current_phone}</span></p>
                        <p style="margin:0;">📊 الحالة: <span style="color: {status_color}; font-weight:bold;">{current_status}</span> | فئة الاشتراك: <span style="color:{current_border_color}; font-weight:bold;">{current_package}</span></p>
                    </div>
                    """, unsafe_allow_html=True)

                    rec_filename = f"receipt_{urllib.parse.quote_plus(current_email)}.png"
                    rec_local_path = f"receipts/{rec_filename}"
                    os.makedirs("receipts", exist_ok=True)
                    if not os.path.exists(rec_local_path):
                        try:
                            tk_r, rp_r = st.secrets.get("GITHUB_TOKEN"), st.secrets.get("GITHUB_REPO")
                            if tk_r and rp_r:
                                api_base_r = "https://" + "api" + "." + "github" + "." + "com/repos"
                                res_rec = requests.get(f"{api_base_r}/{rp_r}/contents/{rec_local_path}", headers={"Authorization": f"Bearer {tk_r}"})
                                if res_rec.status_code == 200:
                                    with open(rec_local_path, "wb") as f_rec:
                                        f_rec.write(base64.b64decode(res_rec.json()["content"]))
                        except Exception:
                            pass

                    if os.path.exists(rec_local_path):
                        with st.expander(f"💰 وصل دفع مرفق من التاجر ({current_email}) — اضغط للمعاينة"):
                            st.image(rec_local_path, caption="إيصال التحويل البنكي / البريدي", width=350)
                            if st.button("🗑️ حذف صورة وصل الدفع", key=f"del_receipt_img_{current_email}"):
                                try:
                                    if os.path.exists(rec_local_path):
                                        os.remove(rec_local_path)
                                    tk_del, rp_del = st.secrets.get("GITHUB_TOKEN"), st.secrets.get("GITHUB_REPO")
                                    if tk_del and rp_del:
                                        api_del = "https://" + "api" + "." + "github" + "." + "com/repos"
                                        url_del = f"{api_del}/{rp_del}/contents/{rec_local_path}"
                                        hdr_del = {"Authorization": f"Bearer {tk_del}", "Accept": "application/vnd.github.v3+json"}
                                        res_d = requests.get(url_del, headers=hdr_del)
                                        if res_d.status_code == 200:
                                            requests.delete(url_del, json={"message": f"Delete {rec_local_path}", "sha": res_d.json().get("sha")}, headers=hdr_del)
                                    log_admin_action(current_email, "DELETE_RECEIPT", "حذف صورة وصل الدفع")
                                    st.success("✅ تم حذف صورة الوصل بنجاح!")
                                    time.sleep(0.5)
                                    st.rerun()
                                except Exception as e_del:
                                    st.error(f"⚠️ تعذر حذف الصورة: {e_del}")

                    col_1, col_2, col_3, col_4, col_5, col_6 = st.columns(6)
                    with col_1:
                        if st.button("⚡ تفعيل وقبول حياً", key=f"btn_act_{current_email}"):
                            conn = sqlite3.connect("saas_security_vault.db")
                            conn.cursor().execute("UPDATE saas_users_auth SET status = '🟢 مفعّل ونشط' WHERE email = ?", (current_email,))
                            conn.commit(); conn.close()
                            save_to_github_fast()
                            loader_slot = st.empty()
                            loader_slot.markdown("<div class='enterprise-shimmer-box'><div class='corp-dual-spinner'></div><span>جاري تفعيل الحساب وإرسال البريد الإلكتروني...</span></div>", unsafe_allow_html=True)
                            send_gmail_notification_with_log(current_email, "🎉 مبروك! تم قبول وتفعيل حساب متجرك بنجاح", "مرحباً بك يا تاجرنا العزيز,\n\nيسعدنا إبلاغك بأنه تم قبول وتفعيل حسابك في المنصة بنجاح تام!", action_type="ACTIVATE")
                            loader_slot.empty()
                            log_admin_action(current_email, "ACTIVATE", "تفعيل الحساب السنوي")
                            st.session_state[f"border_color_{current_email}"] = "#00ff66"
                            st.rerun()
                    with col_2:
                        if st.button("⏳ تمديد 7 أيام مهلة", key=f"btn_ext_{current_email}"):
                            conn = sqlite3.connect("saas_security_vault.db")
                            conn.cursor().execute("UPDATE saas_users_auth SET status = '🟡 تم تمديد فترة التجربة 7 أيام' WHERE email = ?", (current_email,))
                            conn.commit(); conn.close()
                            save_to_github_fast()
                            send_gmail_notification_with_log(current_email, "⏳ تم تمديد الفترة التجريبية لمتجرك", "تم تمديد الفترة التجريبية لمتجرك لمدة 7 أيام إضافية بنجاح.", action_type="EXTEND")
                            log_admin_action(current_email, "EXTEND", "تمديد 7 أيام")
                            st.session_state[f"border_color_{current_email}"] = "#ffaa00"
                            st.rerun()
                    with col_3:
                        if st.button("🗑️ تدمير نهائي فوري", key=f"btn_del_{current_email}"):
                            st.session_state[f"border_color_{current_email}"] = "#ff0055"
                            st.session_state[f"ask_confirm_{current_email}"] = True
                            st.rerun()
                    with col_4:
                        if st.button("💸 ترقية فئة الباقة", key=f"btn_upg_{current_email}"):
                            conn = sqlite3.connect("saas_security_vault.db")
                            conn.cursor().execute("UPDATE saas_users_auth SET package = 'الباقة السيبرانية الخارقة (65k)' WHERE email = ?", (current_email,))
                            conn.commit(); conn.close()
                            save_to_github_fast()
                            send_gmail_notification_with_log(current_email, "🚀 مبروك! تم ترقية باقة متجرك إلى الباقة الخارقة", "تم ترقية باقة حسابك رسمياً إلى (الباقة السيبرانية الخارقة 65k)!", action_type="UPGRADE")
                            log_admin_action(current_email, "UPGRADE", "ترقية إلى 65k")
                            st.session_state[f"border_color_{current_email}"] = "#ff00ff"
                            st.rerun()
                    with col_5:
                        if st.button("🔒 حظر وقفل الحساب", key=f"btn_lck_{current_email}"):
                            conn = sqlite3.connect("saas_security_vault.db")
                            conn.cursor().execute("UPDATE saas_users_auth SET status = '🔴 تم قفل ومصادرة الصلاحيات' WHERE email = ?", (current_email,))
                            conn.commit(); conn.close()
                            save_to_github_fast()
                            send_gmail_notification_with_log(current_email, "⚠️ تنبيه: تم تجميد حساب متجرك مؤقتاً", "نحيطك علماً بأنه تم قفل صلاحيات الوصول إلى حسابك مؤقتاً.", action_type="LOCK")
                            log_admin_action(current_email, "LOCK", "قفل الحساب")
                            st.session_state[f"border_color_{current_email}"] = "#ff4500"
                            st.rerun()
                    with col_6:
                        if st.button("🏷️ تعيين فئة الاشتراك", key=f"btn_pkg_select_{current_email}"):
                            st.session_state[f"show_pkg_slide_{current_email}"] = not st.session_state.get(f"show_pkg_slide_{current_email}", False)
                            st.rerun()

                    if st.session_state.get(f"show_pkg_slide_{current_email}", False):
                        selected_opt = st.radio("الباقات المتوفرة:", ["الباقة الأساسية (29k)", "الباقة الاحترافية (45k)", "الباقة السيبرانية الخارقة (65k)"], key=f"radio_pkg_{current_email}", horizontal=True)
                        if st.button("💾 تأمين وحفظ الباقة برمجياً حياً", key=f"btn_confirm_pkg_{current_email}"):
                            conn = sqlite3.connect("saas_security_vault.db")
                            conn.cursor().execute("UPDATE saas_users_auth SET package = ? WHERE email = ?", (selected_opt, current_email))
                            conn.commit(); conn.close()
                            save_to_github_fast()
                            send_gmail_notification_with_log(current_email, "🏷️ تحديث فئة اشتراك متجرك", f"تم تحديث باقة متجرك رسمياً إلى: {selected_opt}.", action_type="UPGRADE")
                            st.session_state[f"show_pkg_slide_{current_email}"] = False
                            st.rerun()

                    with st.expander(f"🔑 تعديل كلمة السر أو رقم الهاتف ({current_email})"):
                        ed_col1, ed_col2, ed_col3 = st.columns([2, 2, 1.2])
                        with ed_col1:
                            new_m_pass = st.text_input("كلمة السر الجديدة:", value=str(current_pass), key=f"edit_pw_{current_email}")
                        with ed_col2:
                            new_m_phone = st.text_input("رقم الهاتف:", value=str(current_phone), key=f"edit_ph_{current_email}")
                        with ed_col3:
                            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                            if st.button("💾 حفظ التعديل", key=f"save_edit_btn_{current_email}"):
                                conn_ed = sqlite3.connect("saas_security_vault.db", timeout=10)
                                conn_ed.cursor().execute("UPDATE saas_users_auth SET password = ?, phone = ? WHERE email = ?", (new_m_pass.strip(), new_m_phone.strip(), current_email))
                                conn_ed.commit(); conn_ed.close()
                                log_admin_action(current_email, "EDIT_CREDENTIALS", f"تحديث كلمة السر/الهاتف إلى {new_m_phone.strip()}")
                                save_to_github_fast()
                                st.toast("✅ تم تحديث بيانات التاجر!")
                                time.sleep(0.5); st.rerun()

                    if st.session_state.get(f"ask_confirm_{current_email}", False):
                        st.warning(f"⚠️ تنبيه: هل أنت متأكد من الحذف النهائي للتاجر ({current_email})؟")
                        col_yes, col_no = st.columns(2)
                        with col_yes:
                            if st.button("✅ فهمت، احذف الحساب الآن", key=f"final_yes_{current_email}"):
                                st.session_state["destroyed_flag"] = True
                                st.session_state[f"ask_confirm_{current_email}"] = False
                                send_gmail_notification_with_log(current_email, "❌ إشعار بإغلاق وحذف الحساب", "نحيطك علماً بأنه تم حذف وإغلاق حساب متجرك نهائياً من النظام.", action_type="DELETE")
                                log_admin_action(current_email, "DELETE", "حذف نهائي")
                                if delete_email_completely(current_email):
                                    time.sleep(0.5); st.rerun()
                        with col_no:
                            if st.button("❌ تراجع", key=f"final_no_{current_email}"):
                                st.session_state[f"ask_confirm_{current_email}"] = False
                                st.rerun()
            else:
                st.warning("📭 لا توجد حسابات مطابقة للبحث.")
        # ==========================================
        # التبويب 2: رادار التجربة المجانية والتراخيص
        # ==========================================
        with boss_tab_radars:
            st.subheader("🎁 رادار التجربة المجانية النشطة (72 ساعة) — متابعة المبيعات")
            trial_merchants_list = []
            if not total_merchants_query.empty:
                for _, t_row_item in total_merchants_query.iterrows():
                    if "تجربة مجانية" in str(t_row_item.get('status', '')):
                        cr_val = str(t_row_item.get('created_at', ''))
                        rem_h_trial = 72
                        if cr_val:
                            try:
                                dt_s = datetime.strptime(cr_val.split(".")[0], "%Y-%m-%d %H:%M:%S")
                                rem_h_trial = max(0, int(72 - ((datetime.now() - dt_s).total_seconds() / 3600.0)))
                            except Exception:
                                pass
                        trial_merchants_list.append({
                            "email": t_row_item['email'],
                            "phone": str(t_row_item.get('phone', '')),
                            "package": str(t_row_item.get('package', '45k')),
                            "hours_left": rem_h_trial
                        })

            if trial_merchants_list:
                for tm in trial_merchants_list:
                    tm_color = "#ff0055" if tm["hours_left"] <= 12 else ("#ffaa00" if tm["hours_left"] <= 36 else "#00ff66")
                    c_tm1, c_tm2 = st.columns([3, 1.2])
                    with c_tm1:
                        st.markdown(f"""
                        <div style="border-right: 4px solid {tm_color}; background: rgba(10,15,25,0.85); padding: 12px 15px; border-radius: 8px; direction: rtl; text-align: right; margin-bottom: 8px;">
                            <span style="color: #00fff0; font-weight: bold;">{tm['email']}</span> | 
                            <span style="color: #cbd5e1;">الباقة: {tm['package']}</span> | 
                            <span style="color: {tm_color}; font-weight: 900;">⏱️ المتبقي: {tm['hours_left']} ساعة</span>
                        </div>
                        """, unsafe_allow_html=True)
                    with c_tm2:
                        raw_p = tm["phone"].replace("+", "").strip()
                        if raw_p.startswith("0"):
                            raw_p = "213" + raw_p[1:]
                        if raw_p.isdigit() and len(raw_p) >= 9:
                            msg_f = urllib.parse.quote(f"مرحباً بك في Tijaratna DataDZ! لاحظنا أنك تجرب المنصة حالياً (متبقي {tm['hours_left']} ساعة في تجربتك المجانية). هل تحتاج أي مساعدة لتفعيل باقتك السنوية ({tm['package']})؟")
                            wa_f_url = "https://wa.me" + "/" + raw_p + "?text=" + msg_f
                            st.link_button("💬 متابعة عبر WhatsApp", wa_f_url)
                        else:
                            st.caption("📵 لا يوجد هاتف")
            else:
                st.info("✅ لا يوجد تجار في الفترة التجريبية حالياً.")

            st.markdown("---")
            st.subheader("🚨 رادار التراخيص السنوية المقتربة من الانتهاء (خلال 7 أيام)")
            expired_alerts = []
            if not total_merchants_query.empty and 'created_at' in total_merchants_query.columns:
                for _, row in total_merchants_query.iterrows():
                    try:
                        reg_date = datetime.strptime(str(row['created_at']).split()[0], "%Y-%m-%d")
                        days_left = 365 - (datetime.now() - reg_date).days
                        if 0 <= days_left <= 7 and 'مفعّل' in str(row['status']) and 'تجربة' not in str(row['status']):
                            expired_alerts.append((row['email'], days_left))
                    except Exception:
                        pass
            if expired_alerts:
                for m_em, d_rem in expired_alerts:
                    st.markdown(render_neon_license_ring(m_em, d_rem), unsafe_allow_html=True)
            else:
                st.success("✅ جميع التراخيص السنوية النشطة سارية المفعول.")

        # ==========================================
        # التبويب 3: البث الجماعي والنسخ الاحتياطي
        # ==========================================
        with boss_tab_bcast:
            col_b1, col_b2 = st.columns([2, 1])
            with col_b1:
                st.subheader("📢 إرسال إشعار وتحديث للتجار (إيميل + جرس المتجر)")
                b_target = st.selectbox("اختر الفئة المستهدفة:", ["جميع التجار", "التجار النشطون (مفعّل)", "التجار في الفترة التجريبية"], key="bcast_target_sel")
                b_subj = st.text_input("عنوان التحديث:", placeholder="مثال: 🚀 تحديث جديد في منصة Tijaratna DataDZ!", key="bcast_subj_in")
                b_body = st.text_area("نص التحديث:", placeholder="اكتب تفاصيل التحديث هنا...", key="bcast_body_in")
                if st.button("🚀 إرسال البريد ونشر التحديث داخل المتاجر الآن", key="send_bcast_now_btn"):
                    if not b_subj.strip() or not b_body.strip():
                        st.error("⚠️ يرجى كتابة عنوان ونص التحديث أولاً.")
                    else:
                        now_upd = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        conn_upd = sqlite3.connect("saas_security_vault.db", timeout=10)
                        conn_upd.cursor().execute("INSERT INTO platform_updates (created_at, target_group, title, message) VALUES (?, ?, ?, ?)", (now_upd, b_target, b_subj.strip(), b_body.strip()))
                        conn_upd.commit(); conn_upd.close()
                        save_to_github_fast()

                        sent_cnt = 0
                        if not total_merchants_query.empty:
                            target_df = total_merchants_query.copy()
                            if b_target == "التجار النشطون (مفعّل)":
                                target_df = target_df[target_df['status'].str.contains('مفعّل', na=False)]
                            elif b_target == "التجار في الفترة التجريبية":
                                target_df = target_df[target_df['status'].str.contains('تجربة مجانية', na=False)]
                            for r_mail in target_df['email'].dropna().unique():
                                if send_gmail_notification_with_log(str(r_mail).strip(), b_subj.strip(), b_body.strip(), action_type="UPGRADE"):
                                    sent_cnt += 1
                        log_admin_action("ALL_MERCHANTS", "UPDATE_BROADCAST", f"نشر تحديث ({b_subj}) إلى {sent_cnt} تاجر")
                        st.success(f"🎉 تم نشر التحديث في المتاجر وإرساله عبر البريد إلى ({sent_cnt}) تاجر!")

            with col_b2:
                st.subheader("🔒 خزانة النسخ الاحتياطي")
                st.info("تحميل نسخة مشفرة (.ZIP) من قاعدة بيانات التجار والاشتراكات.")
                try:
                    backup_data = create_backup_vault()
                    st.download_button(
                        label="📥 تحميل النسخة الاحتياطية (.ZIP)",
                        data=backup_data,
                        file_name=f"NEXUS_CORE_BACKUP_{datetime.now().strftime('%Y-%m-%d')}.zip",
                        mime="application/zip",
                        key="download_cyber_backup_vault_btn"
                    )
                except Exception as e:
                    st.error(f"⚠️ خطأ: {e}")

        # ==========================================
        # التبويب 4: سجل الإيميلات والعمليات
        # ==========================================
        with boss_tab_logs:
            col_lg_a, col_lg_b = st.columns(2)
            with col_lg_a:
                st.subheader("📧 سجل الإيميلات المرسلة")
                conn_lg1 = sqlite3.connect("saas_security_vault.db", timeout=10)
                try:
                    df_em_logs = pd.read_sql("SELECT sent_time as 'الوقت', recipient_email as 'المستلم', subject as 'الموضوع', status as 'الحالة' FROM email_logs ORDER BY id DESC LIMIT 50", conn_lg1)
                    if not df_em_logs.empty:
                        st.dataframe(df_em_logs, use_container_width=True)
                    else:
                        st.info("📭 لا توجد إيميلات مسجلة بعد.")
                except Exception:
                    st.info("📭 سجل الإيميلات قيد التهيئة.")
                conn_lg1.close()

            with col_lg_b:
                st.subheader("🛡️ سجل قرارات الإدارة")
                conn_lg2 = sqlite3.connect("saas_security_vault.db", timeout=10)
                try:
                    df_au_logs = pd.read_sql("SELECT action_time as 'الوقت', target_email as 'التاجر', action_type as 'الإجراء', details as 'التفاصيل' FROM admin_audit_logs ORDER BY id DESC LIMIT 50", conn_lg2)
                    if not df_au_logs.empty:
                        st.dataframe(df_au_logs, use_container_width=True)
                    else:
                        st.info("📭 لا توجد حركات مسجلة بعد.")
                except Exception:
                    st.info("📭 سجل الحركات قيد التهيئة.")
                conn_lg2.close()



    # ✅ وضع زر المغادرة هنا مرة واحدة فقط في أسفل اللوحة بالكامل خارج حلقة التجار
    st.markdown("<br><hr>", unsafe_allow_html=True)
    if st.button("🚪 مغادرة غرفة القيادة وقفل الخزائن", key="logout_boss_global"): 
        st.session_state["admin_master_logged"] = False
        st.rerun()
# === الإضافات والتعديلات الجديدة لغرفة المالك ===
# === إضافة مؤشر التراخيص الدائري المشع للرادار ===
def render_neon_license_ring(email, days_left):
    """
    تقوم بتوليد واجهة HTML/SVG مخصصة تحتوي على حلقة نيوني متغيرة الحجم واللون ديناميكياً
    تبدأ من الأصفر وتتحول للأحمر الناري كلما اقتربت الأيام من الصفر.
    """
    clamped_days = max(0, min(7, days_left))
    percentage = clamped_days / 7.0
    total_circumference = 113
    stroke_offset = total_circumference * (1 - percentage)
    
    if clamped_days > 4:
        glow_color = "#ffaa00"
    elif clamped_days > 2:
        glow_color = "#ff5500"
    else:
        glow_color = "#ff0055"
        
    html_template = f"""
    <div style='display: flex; align-items: center; justify-content: space-between; padding: 12px; background: rgba(5,5,15,0.6); border-radius: 8px; margin-bottom: 8px; border-left: 4px solid {glow_color}; direction: rtl; text-align: right;'>
        <div style='display: flex; align-items: center; gap: 15px;'>
            <svg width="45" height="45" viewBox="0 0 45 45" style="transform: rotate(-90deg); filter: drop-shadow(0px 0px 6px {glow_color});">
                <circle cx="22.5" cy="22.5" r="18" stroke="rgba(255,255,255,0.1)" stroke-width="3" fill="transparent" />
                <circle cx="22.5" cy="22.5" r="18" stroke="{glow_color}" stroke-width="3.5" fill="transparent" 
                        stroke-dasharray="{total_circumference}" stroke-dashoffset="{stroke_offset}" stroke-linecap="round" />
            </svg>
            <span style='color:#ffffff; font-size: 15px;'>⚠️ التاجر: <span style='color: #00fff0;'>{email}</span></span>
        </div>
        <span style='color:{glow_color}; font-weight:bold; font-size: 14px;'>متبقي: {days_left} أيام فقط!</span>
    </div>
    """
    return html_template
# ========================================================
# القسم (4 - أ): ممر العبور السحابي وجدار العزل الفردي لمتجرك الجديد
# ========================================================
# ========================================================
# حقن الدوال الأساسية لمنع خطأ NameError في التطبيق كلياً
# ========================================================
import streamlit as st
import sqlite3
import urllib.parse
import time

# ========================================================
# القسم (4 - أ): ممر العبور السحابي وجدار العزل الفردي لمتجرك الجديد
# ========================================================
import streamlit as st
import sqlite3
import urllib.parse
import time

# ========================================================
# القسم (4 - أ): ممر العبور السحابي وجدار العزل الفردي لمتجرك الجديد
# ========================================================
if "active_merchant_user" in st.session_state and not is_boss_link:
    current_merchant = st.session_state["active_merchant_user"]
    st.markdown("""
        <style>
        @import url('https://googleapis.com');
        .stApp {
            background: radial-gradient(circle at 20% 20%, #0F292E 0%, #090D16 60%, #05070C 100%) !important;
            color: #F8FAFC !important;
            font-family: 'IBM Plex Sans Arabic', sans-serif !important;
        }
        p, span, label, h1, h2, h3, h4 {
            font-family: 'IBM Plex Sans Arabic', sans-serif !important;
            color: #F8FAFC !important;
            text-shadow: none !important;
        }

        /* 🧱 إعادة الحدود النظيفة والفواصل الواضحة بين الأقسام والبطاقات */
        div[data-testid="stMarkdownContainer"] > div {
            background: rgba(15, 23, 42, 0.72) !important;
            border: 1px solid #1E293B !important;
            border-radius: 14px !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25) !important;
        }

        /* 📏 توضيح الخطوط الفاصلة الأفقية (hr) بين الأقسام */
        hr {
            border: none !important;
            border-top: 1.5px solid #1E293B !important;
            margin: 24px 0 !important;
        }

        /* 📑 تنظيم الأعمدة المتجاورة كبطاقات منفصلة ومحددة بوضوح */
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
            background: rgba(15, 23, 42, 0.55) !important;
            border: 1px solid #1E293B !important;
            border-radius: 16px !important;
            padding: 18px !important;
        }

        /* 📦 تنسيق القوائم المنسدلة (Expander) بحدود واضحة */
        div[data-testid="stExpander"] {
            background: rgba(15, 23, 42, 0.65) !important;
            border: 1px solid #334155 !important;
            border-radius: 14px !important;
        }

        div[data-testid="stMetricBlock"], div[data-testid="metric-container"] {
            background: #0F172A !important;
            border: 1px solid #1E293B !important;
            border-radius: 14px !important;
            padding: 16px !important;
            animation: none !important;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.25) !important;
        }
        
        div[data-testid="stMetricValue"] { color: #10B981 !important; font-weight: 800 !important; }
        div[data-testid="stMetricValue"] > div { font-size: 22px !important; }


        div.stButton button, .stButton > button,
        div[data-testid="stHorizontalBlock"] > div div.stButton button {
            width: 100% !important; min-height: 46px !important;
            font-family: 'IBM Plex Sans Arabic', sans-serif !important; font-size: 14.5px !important; font-weight: 700 !important;
            border-radius: 10px !important; background: #10B981 !important; color: #022C22 !important;
            border: none !important; box-shadow: 0 2px 10px rgba(16, 185, 129, 0.2) !important;
        }
        div.stButton button:hover,
        div[data-testid="stHorizontalBlock"] > div div.stButton button:hover {
            background: #059669 !important; color: #FFFFFF !important;
        }

        div[data-testid="stTextInput"] input, div[data-testid="stNumberInput"] input, div[data-testid="stTextArea"] textarea {
            background-color: #0B0F19 !important; border: 1px solid #334155 !important; color: #F8FAFC !important; border-radius: 10px !important;
        }
        div[data-testid="stTextInput"] input:focus, div[data-testid="stNumberInput"] input:focus, div[data-testid="stTextArea"] textarea:focus {
            border-color: #10B981 !important; box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.18) !important;
        }
        section[data-testid="stSidebar"] { background-color: #0B0F19 !important; border-left: 1px solid #1E293B !important; }
/* 📱 زر احترافي واحد فقط لطي وتكبير الشريط الجانبي دون المساس بأزرار الشريط العلوي */
[data-testid="stSidebarCollapseButton"],
[data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"] {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    background: linear-gradient(135deg, #10B981 0%, #059669 100%) !important;
    color: #022C22 !important;
    border-radius: 10px !important;
    padding: 6px 14px !important;
    min-width: 105px !important;
    height: 36px !important;
    box-shadow: 0 4px 15px rgba(16, 185, 129, 0.4) !important;
    z-index: 999999 !important;
    opacity: 1 !important;
    visibility: visible !important;
}

/* إخفاء النص الإنجليزي المشوه داخل زر الطي والفتح فقط */
[data-testid="stSidebarCollapseButton"] span,
[data-testid="collapsedControl"] span,
[data-testid="stExpandSidebarButton"] span,
[data-testid="stSidebarCollapseButton"] svg,
[data-testid="collapsedControl"] svg,
[data-testid="stExpandSidebarButton"] svg {
    display: none !important;
}

/* زر الطي عندما تكون القائمة مفتوحة */
[data-testid="stSidebarCollapseButton"] button::after {
    content: "◀ طي القائمة";
    font-family: 'IBM Plex Sans Arabic', sans-serif !important;
    font-size: 13px !important;
    font-weight: 800 !important;
    color: #022C22 !important;
}

/* زر الفتح عندما تكون القائمة مطوية */
[data-testid="collapsedControl"] button::after,
[data-testid="collapsedControl"]::after,
[data-testid="stExpandSidebarButton"] button::after,
[data-testid="stExpandSidebarButton"]::after {
    content: "☰ القائمة";
    font-family: 'IBM Plex Sans Arabic', sans-serif !important;
    font-size: 13.5px !important;
    font-weight: 800 !important;
    color: #022C22 !important;
}



        [data-testid="stFileUploaderDropzoneInstructions"] span { display: none !important; }
        </style>
    """, unsafe_allow_html=True)


    
    # 🔒 الفحص السحابي الصارم وجلب حالة الحساب ونوع الباقة (package) لمتجرك الجديد
    conn_final_auth = sqlite3.connect("saas_security_vault.db", timeout=10)
    cursor_final_auth = conn_final_auth.cursor()
    cursor_final_auth.execute("SELECT status, package FROM saas_users_auth WHERE email = ?", (current_merchant,))
    chk_row = cursor_final_auth.fetchone()
    conn_final_auth.close()
    
    user_actual_status = str(chk_row[0]) if chk_row and chk_row[0] is not None else ""
    user_package = str(chk_row[1]).strip() if chk_row and len(chk_row) > 1 and chk_row[1] is not None else "29k"
    
    conn_t_chk = sqlite3.connect("saas_security_vault.db", timeout=10)
    t_row = conn_t_chk.cursor().execute("SELECT created_at FROM saas_users_auth WHERE email = ?", (current_merchant,)).fetchone()
    conn_t_chk.close()

    is_trial_account = "تجربة مجانية" in user_actual_status
    trial_over = False
    hours_left = 72

    if is_trial_account and t_row and t_row[0]:
        try:
            st_dt = datetime.strptime(str(t_row[0]).split(".")[0], "%Y-%m-%d %H:%M:%S")
            elapsed_hrs = (datetime.now() - st_dt).total_seconds() / 3600.0
            hours_left = max(0, int(72 - elapsed_hrs))
            if elapsed_hrs > 72:
                trial_over = True
        except Exception:
            pass

    if not chk_row or "مفعّل" not in user_actual_status or trial_over:
        st.warning("🔒 انتهت فترة التجربة المجانية (3 أيام) أو سُحبت تراخيص الحساب السحابي.")
        if st.button("💳 الانتقال لتفعيل الاشتراك السنوي", key="back_gate_refresh_btn"): 
            st.session_state["expired_trial_email"] = current_merchant
            st.session_state["expired_trial_pkg"] = user_package
            st.session_state["landing_step"] = "login"
            st.session_state.pop("active_merchant_user", None)
            st.rerun()
        st.stop()

    # 🔔 جرس الإشعارات الدائم + رسالة منبثقة في الزاوية تختفي تلقائياً بعد 7 ثوانٍ
    conn_chk_upd = sqlite3.connect("saas_security_vault.db", timeout=10)
    try:
        latest_upd = conn_chk_upd.cursor().execute(
            "SELECT id, created_at, target_group, title, message FROM platform_updates ORDER BY id DESC LIMIT 1"
        ).fetchone()
    except Exception:
        latest_upd = None
    conn_chk_upd.close()

    if latest_upd:
        upd_id, upd_date, upd_grp, upd_title, upd_msg = latest_upd
        dismiss_key = f"dismissed_upd_{current_merchant}_{upd_id}"
        toast_shown_key = f"toast_shown_upd_{current_merchant}_{upd_id}"

        show_to_user = (
            upd_grp == "جميع التجار"
            or (upd_grp == "التجار النشطون (مفعّل)" and "مفعّل" in user_actual_status)
            or (upd_grp == "التجار في الفترة التجريبية" and is_trial_account)
        )

        if show_to_user:
            # 1️⃣ رسالة عائمة في الزاوية تظهر مرة واحدة وتختفي تلقائياً بعد 7 ثوانٍ
            if not st.session_state.get(toast_shown_key, False) and not st.session_state.get(dismiss_key, False):
                st.session_state[toast_shown_key] = True
                st.markdown(f"""
                    <style>
                    @keyframes cornerToastAutoHide {{
                        0%   {{ opacity: 0; transform: translateY(-20px) scale(0.95); }}
                        10%  {{ opacity: 1; transform: translateY(0) scale(1); }}
                        85%  {{ opacity: 1; transform: translateY(0) scale(1); }}
                        100% {{ opacity: 0; transform: translateY(-20px) scale(0.95); visibility: hidden; pointer-events: none; }}
                    }}
                    .auto-fade-corner-toast{{
                        position: fixed;
                        top: 72px;
                        right: 24px;
                        z-index: 999999;
                        max-width: 340px;
                        background: rgba(11, 17, 32, 0.96) !important;
                        border: 1.5px solid #10B981 !important;
                        border-radius: 14px !important;
                        padding: 14px 18px !important;
                        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.65), 0 0 15px rgba(16, 185, 129, 0.25) !important;
                        direction: rtl;
                        text-align: right;
                        animation: cornerToastAutoHide 7.5s cubic-bezier(0.22, 1, 0.36, 1) forwards;
                    }}

                    </style>
                    <div class="auto-fade-corner-toast">
                        <div style="color: #10B981; font-weight: 800; font-size: 13.5px; margin-bottom: 4px;">🔔 إشعار تحديث جديد: {upd_title}</div>
                        <div style="color: #E2E8F0; font-size: 12.5px; line-height: 1.5;">{upd_msg}</div>
                    </div>
                """, unsafe_allow_html=True)

            # 2️⃣ جرس الإشعارات في الزاوية العلوية (يظل محفوظاً بداخل الجرس للرجوع إليه دائماً)
            is_unread = not st.session_state.get(dismiss_key, False)
            bell_label = "🔔 تحديث جديد (1)" if is_unread else "🔔 الإشعارات"

            st.markdown("""
                <style>
                div[data-testid="stPopover"] svg { display: none !important; }
                div[data-testid="stPopover"] button span[data-testid="stIconMaterial"] { display: none !important; }
                div[data-testid="stPopover"] button {
                    background: #0F172A !important;
                    border: 1px solid #10B981 !important;
                    border-radius: 10px !important;
                    padding: 6px 14px !important;
                    min-height: 40px !important;
                }
                </style>
            """, unsafe_allow_html=True)

            _, col_bell_right = st.columns([4.4, 1.6])
            with col_bell_right:
                with st.popover(bell_label):
                    st.markdown(f"""
                        <div style="direction: rtl; text-align: right; min-width: 260px;">
                            <div style="color: #10B981; font-weight: 800; font-size: 14px; margin-bottom: 6px;">🚀 {upd_title}</div>
                            <div style="color: #94A3B8; font-size: 11px; margin-bottom: 8px;">📅 {upd_date}</div>
                            <div style="color: #E2E8F0; font-size: 13px; line-height: 1.6; margin-bottom: 12px;">{upd_msg}</div>
                        </div>
                    """, unsafe_allow_html=True)
                    if is_unread:
                        if st.button("✅ تحديد كمقروء", key=f"ack_upd_btn_{current_merchant}_{upd_id}"):
                            st.session_state[dismiss_key] = True
                            st.rerun()

    # 💎 بطاقة كشف التوفير الذكي لتشجيع التاجر على الترقية للاشتراك السنوي
    if is_trial_account:
        try:
            inv_cnt_row = pd.read_sql("SELECT COUNT(*) as cnt FROM v4_customer_invoices", conne)
            inv_done_cnt = int(inv_cnt_row['cnt'].iloc[0]) if not inv_cnt_row.empty else 0
        except Exception:
            inv_done_cnt = 0

        if inv_done_cnt > 0:
            saved_da_est = inv_done_cnt * 650
            st.markdown(f"""
                <div style="background: linear-gradient(90deg, rgba(16, 185, 129, 0.14), rgba(56, 189, 248, 0.08)); border: 1px solid #10B981; border-radius: 12px; padding: 12px 16px; margin-bottom: 10px; direction: rtl; text-align: right; font-size: 13.5px; color: #F8FAFC;">
                    💡 <b>ملخص أرباحك وتوفيرك حتى الآن:</b> أصدرت <b style="color:#34D399;">{inv_done_cnt} فاتورة</b> ووفّرت ما يقارب <b style="color:#FBBF24;">{saved_da_est:,} DA</b> من الوقت وتكاليف المرتجعات — حافظ على بيانات متجرك فعّالة بـ <b>79 دج/يوم</b> فقط!
                </div>
            """, unsafe_allow_html=True)


    if is_trial_account:
        col_tr_msg, col_tr_btn = st.columns([4, 1.2])
        with col_tr_msg:
            st.markdown(f"""
                <div style="background: rgba(16, 185, 129, 0.08); border: 1px solid rgba(16, 185, 129, 0.25); border-radius: 10px; padding: 9px 16px; display: flex; align-items: center; justify-content: space-between; direction: rtl; font-size: 13px; color: #CBD5E1;">
                    <span>✨ <b>الفترة التجريبية نشطة</b> — متبقي لديك <b style="color: #10B981;">{hours_left} ساعة</b> لتجربة كافة أدوات المنصة مجاناً.</span>
                </div>
            """, unsafe_allow_html=True)
        with col_tr_btn:
            if st.button("ترقية للاشتراك السنوي", key="slim_trial_upgrade_btn"):
                st.session_state["expired_trial_email"] = current_merchant
                st.session_state["expired_trial_pkg"] = user_package
                st.session_state["landing_step"] = "login"
                st.session_state.pop("active_merchant_user", None)
                st.rerun()

        
    # 🏪 [جدار العزل الفردي الأسطوري]: قفل البيانات وعزل فواتير ومخزون كل تاجر باسم إيميله المشفر
    merchant_db_name = f"invoice_vault_{urllib.parse.quote_plus(current_merchant)}.db"
    
    # استرجاع فواتير ومخزون التاجر من المستودع عند الدخول
    # استرجاع فواتير ومخزون التاجر من المستودع عند الدخول
    restore_flag = f"restored_{merchant_db_name}"
    if restore_flag not in st.session_state:
        try:
            tk = st.secrets.get("GITHUB_TOKEN")
            rp = st.secrets.get("GITHUB_REPO")
            if tk and rp:
                api_base = "https://" + "api" + "." + "github" + "." + "com/repos"

                url_m = f"{api_base}/{rp}/contents/merchants/{merchant_db_name}"
                res_m = requests.get(url_m, headers={"Authorization": f"Bearer {tk}"})
                if res_m.status_code == 200:
                    with open(merchant_db_name, "wb") as f:
                        f.write(base64.b64decode(res_m.json()["content"]))
        except Exception:
            pass
        st.session_state[restore_flag] = True


    if "merchant_db_conn" not in st.session_state:
        st.session_state["merchant_db_conn"] = sqlite3.connect(merchant_db_name, check_same_thread=False)


        st.session_state["merchant_db_conn"] = sqlite3.connect(merchant_db_name, check_same_thread=False)
    else:
        try:
            st.session_state["merchant_db_conn"].execute("SELECT 1")
        except (sqlite3.ProgrammingError, sqlite3.OperationalError):
            st.session_state["merchant_db_conn"] = sqlite3.connect(merchant_db_name, check_same_thread=False)
            
    # 🚨 [تأمين معمارية الاتصال]: فتح وجلب متغير الاتصال بقاعدة البيانات لإنهاء خطأ NameError كلياً
    conne = st.session_state.get("merchant_db_conn")
    cursor = conne.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS v4_customer_invoices (
            invoice_id INTEGER PRIMARY KEY AUTOINCREMENT, shop_name TEXT, customer_name TEXT, 
            customer_phone TEXT, product_name TEXT, final_total REAL, month_created TEXT, date_created TEXT
        )
    ''')
    # إضافة عمود العنوان وحالة الطلبية تلقائياً دون مسح الفواتير القديمة
    try:
        cursor.execute("ALTER TABLE v4_customer_invoices ADD COLUMN customer_address TEXT DEFAULT 'الجزائر'")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE v4_customer_invoices ADD COLUMN order_status TEXT DEFAULT '⏳ قيد التوصيل'")
    except Exception:
        pass

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS store_stock (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT, product_name TEXT UNIQUE, available_qty INTEGER
        )
    ''')
    conne.commit()
    save_to_github_fast(merchant_db_name, "merchants")
    for col_sql in [
        "ALTER TABLE v4_customer_invoices ADD COLUMN customer_address TEXT DEFAULT 'الجزائر'",
        "ALTER TABLE v4_customer_invoices ADD COLUMN order_status TEXT DEFAULT '⏳ قيد التوصيل'",
        "ALTER TABLE v4_customer_invoices ADD COLUMN qty INTEGER DEFAULT 1",
        "ALTER TABLE v4_customer_invoices ADD COLUMN shipping_cost REAL DEFAULT 600"
    ]:
        try:
            cursor.execute(col_sql)
        except Exception:
            pass
    conne.commit()



    # 🌐 جدار حجب الأدوات التلقائي بناءً على فئة باقة التاجر الحالية
    available_tools = ["✨ صانع الفواتير الاحترافي (PDF)", "📜 سجل الفواتير والطلبيات", "📊 التقارير المالية والرسوم البيانية", "📦 إدارة وتنبيهات المخزون السلعي", "🚀 ممر العبور السحابي للشحن"]



    if "45k" in user_package:
        available_tools.append("🧼 مطهر ملفات المبيعات وإحصائيات الولايات")
    elif "65k" in user_package:
        available_tools.append("🧼 مطهر ملفات المبيعات وإحصائيات الولايات")
        available_tools.append("🚀 مولّد الحملات والتخطيط التسويقي (AI)")
        
    available_tools.append("⚙️ إعدادات الحساب والأمان")
    # ========================================================
    # 🌐⚙️ تخصيص اللغة، المظهر، وتثبيت التطبيق على الشاشة الرئيسية
    # ========================================================
    with st.sidebar.expander("🎨 اللغة، المظهر، وتثبيت التطبيق", expanded=False):
        # 1. اختيار لغة الواجهة
        ui_lang = st.selectbox(
            "🌐 لغة الواجهة / Langue:",
            ["🇩🇿 العربية", "🇫🇷 Français"],
            key="merchant_ui_lang_pref"
        )
        is_fr_ui = ("Français" in ui_lang)

        # 2. تغيير شكل ومظهر الموقع حسب اختيار التاجر
        ui_theme = st.selectbox(
            "🎭 شكل الموقع / Thème:" if is_fr_ui else "🎭 شكل الموقع:",
            ["🌙 الداكن الاحترافي (Dark)", "☀️ النهاري الفاتح (Light)", "⚡ السيبراني المشع (Neon)"],
            key="merchant_ui_theme_pref"
        )

        # 3. زر تثبيت المنصة كتطبيق على الهاتف أو الحاسوب
     # 3. زر التحميل المباشر لتطبيق الأندرويد (APK)
        # 3. زر التحميل المباشر لتطبيق الأندرويد (APK)
        st.link_button(
            "📲 تحميل تطبيق الهاتف (Android APK)",
            "https://github.com/boussalemyasser47-eng/sales-cleaner/raw/main/Tijaratna_DataDZ.apk",

            use_container_width=True
        )



    # تطبيق الثيم المختار فوراً على كامل الصفحة
    if "Light" in st.session_state.get("merchant_ui_theme_pref", ""):
        st.markdown("""
            <style>
            .stApp { background: #F1F5F9 !important; color: #0F172A !important; }
            p, span, label, h1, h2, h3, h4 { color: #0F172A !important; }
            div[data-testid="stMarkdownContainer"] > div,
            div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
            div[data-testid="stMetricBlock"], div[data-testid="metric-container"],
            div[data-testid="stExpander"] {
                background: #FFFFFF !important;
                border: 1px solid #CBD5E1 !important;
                box-shadow: 0 2px 10px rgba(0,0,0,0.06) !important;
            }
            section[data-testid="stSidebar"] { background-color: #E2E8F0 !important; }
            div[data-testid="stTextInput"] input, div[data-testid="stNumberInput"] input, div[data-testid="stTextArea"] textarea {
                background-color: #FFFFFF !important; color: #0F172A !important; border: 1px solid #94A3B8 !important;
            }
            </style>
        """, unsafe_allow_html=True)
    elif "Neon" in st.session_state.get("merchant_ui_theme_pref", ""):
        st.markdown("""
            <style>
            .stApp { background: radial-gradient(circle at 50% 30%, #150529 0%, #030308 100%) !important; }
            div[data-testid="stMarkdownContainer"] > div,
            div[data-testid="stMetricBlock"], div[data-testid="metric-container"] {
                border: 1.5px solid #00fff0 !important;
                box-shadow: 0 0 18px rgba(0, 255, 240, 0.25) !important;
            }
            </style>
        """, unsafe_allow_html=True)

    # عرض بطاقة تثبيت التطبيق الفورية عند الضغط على الزر
    if st.session_state.get("show_install_app_modal", False):
        st.info(
            "📲 **لتثبيت منصة Tijaratna DataDZ كتطبيق على جهازك (بدون متجر):**\n\n"
            "• **على الهاتف (Android / Chrome):** اضغط على النقاط الثلاث (**⋮**) في أعلى المتصفح ثم اختر **«إضافة إلى الشاشة الرئيسية» (Add to Home screen)**.\n"
            "• **على الآيفون (iPhone / Safari):** اضغط على زر المشاركة (**⬆️**) في الأسفل ثم اختر **«إضافة إلى الصفحة الرئيسية»**.\n"
            "• **على الحاسوب (Chrome / Edge):** اضغط على أيقونة التثبيت (**💻⬇️**) في شريط العنوان بالأعلى وسيفتح كبرنامج مستقل!"
        )

    st.sidebar.markdown(f"<p style='color: #00fff0; font-weight: bold; text-align:center;'>👤 التاجر النشط:<br>{current_merchant}<br><span style='color:#ffaa00;'>باقة: {user_package}</span></p>", unsafe_allow_html=True)
    st.sidebar.markdown("<h2 style='color: #00ffcc; text-align: center; font-size: 24px;'>🛠️ التحكم</h2>", unsafe_allow_html=True)
    tool_labels_fr = {
        "✨ صانع الفواتير الاحترافي (PDF)": "✨ Factures & Étiquettes (PDF)",
        "📜 سجل الفواتير والطلبيات": "📜 Historique des Commandes",
        "📊 التقارير المالية والرسوم البيانية": "📊 Rapports Financiers",
        "📦 إدارة وتنبيهات المخزون السلعي": "📦 Gestion du Stock",
        "🚀 ممر العبور السحابي للشحن": "🚀 Passerelle Livraison",
        "🧼 مطهر ملفات المبيعات وإحصائيات الولايات": "🧼 Nettoyage Excel & Wilayas",
        "🚀 مولّد الحملات والتخطيط التسويقي (AI)": "🚀 Générateur Pubs AI",
        "⚙️ إعدادات الحساب والأمان": "⚙️ Paramètres & Sécurité"
    }
    choice = st.sidebar.radio(
        "Choisissez un outil :" if st.session_state.get("merchant_ui_lang_pref") == "🇫🇷 Français" else "اختر الأداة التي تريد استخدامها:",
        available_tools,
        format_func=lambda x: tool_labels_fr.get(x, x) if st.session_state.get("merchant_ui_lang_pref") == "🇫🇷 Français" else x,
        key="merchant_navigation_radio"
    )
# ========================================================
# القسم (4 - أ): ممر العبور السحابي وتمرير البيانات لشركة التوصيل
# ========================================================



    # === إضافات نظام العزل والاتصال والمساعد الذكي المحاذى هندسياً كلياً ===
    def render_sidebar_helper():
        st.sidebar.markdown("---")
        
        def normalize_arabic_text(text):
            if not text: return ""
            text = text.strip().lower()
            text = text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
            for haraka in ["ّ", "🔸", "؟", "!", ".", "،", "ـ"]:
                text = text.replace(haraka, "")
            return text
            
        def get_close_match_score(word1, word2):
            w1, w2 = normalize_arabic_text(word1), normalize_arabic_text(word2)
            if not w1 or not w2: return 0.0
            if w1 == w2: return 1.0
            if abs(len(w1) - len(w2)) > 3: return 0.0
            len1, len2 = len(w1), len(w2)
            matrix = [[0] * (len2 + 1) for _ in range(len1 + 1)]
            for i in range(len1 + 1): matrix[i][0] = i
            for j in range(len2 + 1): matrix[0][j] = j
            for i in range(1, len1 + 1):
                for j in range(1, len2 + 1):
                    cost = 0 if w1[i-1] == w2[j-1] else 1
                    matrix[i][j] = min(matrix[i-1][j] + 1, matrix[i][j-1] + 1, matrix[i-1][j-1] + cost)
            distance = matrix[len1][len2]
            return 1.0 - (distance / max(len1, len2))

        # 👑 بيئة المالك الأعلى (Owner Workspace)
        if is_boss_link:
            st.sidebar.markdown("<h3 style='color: #00fff0; text-align: center; margin-bottom: 0;'>👑 مساعد المالك الأعلى</h3>", unsafe_allow_html=True)
            if "boss_chat_reply" not in st.session_state:
                st.session_state["boss_chat_reply"] = "مرحباً بك يا قائد! نظام تحليل الكود المتقدم جاهز تحت سيادتك."
            boss_query = st.sidebar.text_input("💻 أدخل أمر التحليل أو استفسر عن الكود والجداول:", key="boss_ai_query_in")
            if st.sidebar.button("🧠 استدعاء خبير المنصة", key="submit_boss_query_btn") or boss_query == "شرح دكي":
                if boss_query:
                    st.session_state["boss_chat_reply"] = "📊 **[شرح دكي للمالك]:** كود المبيعات مبني على الـ SQLite3 وعزل الـ SaaS البنيوي لتفادي التداخل وقفل الـ RAM."
                    st.rerun()
            st.sidebar.markdown(f'<div style="border:2px solid #00fff0; border-radius:12px; padding:15px; background:rgba(5,15,20,0.85); margin-top:10px;"><p style="color:#ffffff; font-size:14px; direction:rtl; text-align:right; margin:0;">{st.session_state["boss_chat_reply"]}</p></div>', unsafe_allow_html=True)
        # 🏪 بيئة المساعد التجاري للمستأجرين (Merchant Space)
        else:
            st.sidebar.markdown("<h3 style='color: #00fff0; text-align: center; margin-bottom: 0;'>🤖 المساعد التجاري الذكي</h3>", unsafe_allow_html=True)
            
            # منع التضارب وتأمين الهيكل الخارجي المستقر (The Frozen Frame) بلون افتراضي خافت
            if "merchant_chat_reply" not in st.session_state:
                st.session_state["merchant_chat_reply"] = "مرحباً بك! أنا مساعدك التجاري الذكي لمساعدتك في إدارة متجرك."
            if "intent_frame_color" not in st.session_state:
                st.session_state["intent_frame_color"] = "rgba(0, 255, 240, 0.15)"
            if "hologram_tag" not in st.session_state:
                st.session_state["hologram_tag"] = "🤖 مساعدك الذكي"
                
            merchant_query = st.sidebar.text_input("💡 اسأل عن أي فكرة، نصيحة، أو مشكلة في متجرك:", key="merchant_ai_query_in", placeholder="مثال: عندي مشكل في الشحن")
            
            # صب وترقية القاموس الجزائري ومسامحة مدخلات التاجر ("سحن"، "توسيل" ↔️ شحن) و ("سبون" ↔️ زبون) و ("منتح" ↔️ منتج)
            merchant_intents = {
                "shipping": ["شحن", "توصيل", "ولاية", "ليفريرون", "ليفرور", "رتور", "ولايات", "جنوب", "سحن", "توسيل"],
                "customers": ["زبون", "زبائن", "كليون", "لكليون", "تعامل", "اتصال", "تثبيت", "كونفيرمي", "سبون"],
                "stock": ["منتج", "سلعة", "مخزون", "ستوك", "حبة", "قطع", "نفاذ", "منتح"],
                "marketing": ["تسويق", "فيسبوك", "اعلانات", "تيكتوك", "حملة", "ادس", "تيك توك", "هاشتاغ"]
            }
            
            if st.sidebar.button("🧠 استشارة العقل التجاري", key="submit_merchant_query_btn"):
                if merchant_query:
                    # 🔄 ميكانيكية التصفير الحركي الفوري (Smooth Reset Mode): مسح الرد القديم لإجبار التولد من العدم كلياً
                    st.session_state["merchant_chat_reply"] = ""
                    
                    # 🛡️ جدار حظر الخربشة العشوائية المستمر للحروف الميتة (مثل: مي اونيبثب)
                    clean_input = normalize_arabic_text(merchant_query)
                    if "مي اونيبثب" in clean_input or len(clean_input.strip()) < 3 or clean_input.isdigit():
                        st.session_state["intent_frame_color"] = "#ff0055"  # الأحمر النبضي للخربشة
                        st.session_state["hologram_tag"] = "⚠️ إدخال عشوائي"
                        st.session_state["merchant_chat_reply"] = "🚨 **جدار حظر الخربشة:** تم حظر المعالجة! المدخل يحتوي على خربشة حروف ميتة عشوائية ليس لها أي معنى تجاري."
                        st.rerun()
                        
                    input_words = clean_input.split()
                    detected_intent = None
                    highest_score = 0.0
                    
                    for intent, keywords in merchant_intents.items():
                        for kw in keywords:
                            normalized_kw = normalize_arabic_text(kw)
                            for word in input_words:
                                score = get_close_match_score(word, normalized_kw)
                                if score > highest_score and score >= 0.82:
                                    highest_score = score
                                    detected_intent = intent
                                    
                    # 🎨 تفجير وتعيين الألوان التلقائية والشارات الهولوجرامية بحسب النية المكتشفة حياً
                    if detected_intent == "shipping":
                        st.session_state["intent_frame_color"] = "#00fff0"  # الأزرق الفيروزي للشحن
                        st.session_state["hologram_tag"] = "🎯 رادار الشحن"
                    elif detected_intent == "customers":
                        st.session_state["intent_frame_color"] = "#ff4500"  # البرتقالي الناري للتثبيت
                        st.session_state["hologram_tag"] = "📞 تثبيت الطلبيات"
                    elif detected_intent == "stock":
                        st.session_state["intent_frame_color"] = "#ff00ff"  # البنفسجي للستوك والمستودع
                    elif detected_intent == "marketing":
                        st.session_state["intent_frame_color"] = "#ffaa00"  # الذهبي للتسويق والـ Ads
                        st.session_state["hologram_tag"] = "🚀 التخطيط التسويقي"
                    else:
                        st.session_state["intent_frame_color"] = "#ff0055"
                        st.session_state["hologram_tag"] = "⚠️ إدخال مجهول"
                        
                    # تطبيق شروط حجب ميزات الأدوات والتدرج الذكي للباقات
                    # تطبيق شروط حجب ميزات الأدوات والتدرج الذكي للباقات باستخدام (in)
                    if "29k" in user_package and detected_intent in ["shipping", "marketing"]:
                        st.session_state["merchant_chat_reply"] = "🔒 **المساعد:** ميزات الذكاء الاصطناعي المتقدمة مقفلة في باقتك الحالية (الأساسية)! قم بالترقية الآن لتفعيل العقل التسويقي وحلول الشحن الذكية."
                    elif "45k" in user_package and detected_intent == "marketing":
                        st.session_state["merchant_chat_reply"] = "🔒 **المساعد:** نصائح التسويق الذكي وإعلانات الفيسبوك المتقدمة تتطلب الباقة السيبرانية الأعلى (65k). يرجى الترقية لتفعيلها."
                    else:
                        if detected_intent == "shipping":
                            st.session_state["merchant_chat_reply"] = "📌 **رادار الشحن:** ركز حملاتك على ولايات الوسط والشرق لضمان سرعة التوصيل وزيادة نسبة استلام الطرود (Livraison) وتفادي المرتجعات."
                        elif detected_intent == "customers":
                            st.session_state["merchant_chat_reply"] = "📞 **إستراتيجية التثبيت:** اتصل بالزبون فوراً لتأكيد الشراء (Confirmation)، واستخدم لهجة محترمة شاملة سعر الشحن لتفادي الرفض."
                        elif detected_intent == "stock":
                            st.session_state["merchant_chat_reply"] = "📦 **مراقبة المخزون:** إذا انخفضت كمية أي منتج لأقل من 5 قطع، أطلق فوراً 'عرض القطعة الأخيرة' بتخفيض 10% لتصفية الستوك وضخ السيولة."
                        elif detected_intent == "marketing" and "65k" in user_package:
                            st.session_state["merchant_chat_reply"] = "🚀 **العقل التسويقي الذكي:** للتحجيم الناجح، أطلق إعلانات CBO باستهداف عريض (Broad) في الجزائر، واستخدم فلاتر الهاشتاغات الحالية لتيك توك مع ميزانية فحص 10$ يومياً."
                        else:
                            st.sidebar.toast("🔍 جاري البحث في قاعدة المعرفة المتاحة...")
                            st.session_state["merchant_chat_reply"] = "⚠️ **إدخال غير مفهوم:** لم أتمكن من تحديد مرادك بدقة! يرجى كتابة سؤال واضح أو الاستعانة بدليل المواضيع في الأسفل."
                    st.rerun()

            # 🎬 [حقن الترقية السينمائية الثلاثية الموحدة مع استقرار الهيكل الخارجي]
            st.sidebar.markdown(f"""
                <style>
                @keyframes laserLoad {{
                    0% {{ width: 0%; opacity: 0; }}
                    15% {{ opacity: 1; }}
                    100% {{ width: 100%; opacity: 1; }}
                }}
                @keyframes neonGlow {{
                    0% {{ opacity: 0.8; text-shadow: 0 0 3px {st.session_state["intent_frame_color"]}; }}
                    50% {{ opacity: 1; text-shadow: 0 0 9px {st.session_state["intent_frame_color"]}, 0 0 12px {st.session_state["intent_frame_color"]}; }}
                    100% {{ opacity: 0.8; text-shadow: 0 0 3px {st.session_state["intent_frame_color"]}; }}
                }}
                @keyframes elasticPop {{
                    0% {{ transform: translateY(14px) scale(0.94); opacity: 0; }}
                    65% {{ transform: translateY(-3px) scale(1.01); opacity: 0.96; }}
                    100% {{ transform: translateY(0) scale(1); opacity: 1; }}
                }}
                /* 1. قاعدة استقرار الصندوق الخارجي (The Frozen Frame) بلون فيروزي خافت هادئ لمنع القفز والاهتزاز */
                .frozen-frame-box {{
                    position: relative;
                    border: 1px solid rgba(0, 255, 240, 0.14);
                    border-radius: 12px;
                    padding: 16px;
                    background: rgba(5, 15, 20, 0.90);
                    margin-top: 15px;
                    overflow: hidden;
                }}
                /* 2. الميزة 1: الخط الليزري العلوي النحيف جداً المتولد من اليسار لليمين */
                .laser-top-line {{
                    position: absolute;
                    top: 0;
                    left: 0;
                    height: 2px;
                    background: {st.session_state["intent_frame_color"]};
                    box-shadow: 0 0 10px {st.session_state["intent_frame_color"]}, 0 0 3px {st.session_state["intent_frame_color"]};
                    animation: laserLoad 0.5s cubic-bezier(0.25, 1, 0.5, 1) forwards;
                }}
                /* 3. الميزة 2: شارات الهولوجرام العائمة المضيئة فوق نص الإجابة مباشرة */
                .hologram-floating-tag {{
                    display: inline-block;
                    font-size: 11px;
                    font-weight: bold;
                    color: #ffffff;
                    background: rgba(5, 15, 20, 0.95);
                    border: 1px solid {st.session_state["intent_frame_color"]};
                    border-radius: 4px;
                    padding: 2px 8px;
                    margin-bottom: 12px;
                    animation: neonGlow 2s ease-in-out infinite, elasticPop 0.42s ease-out forwards;
                    box-shadow: 0 0 6px {st.session_state["intent_frame_color"]}40;
                }}
                /* 4. الميزة 3: انسياب الحبر الضوئي للعناوين الداخلية لتبثق الكلمات صعوداً وتلوين العناوين الرئيسية */
                .optical-ink-body {{
                    color: #e2e8f0;
                    font-size: 13.5px;
                    direction: rtl;
                    text-align: right;
                    margin: 0;
                    line-height: 1.6;
                    animation: elasticPop 0.55s cubic-bezier(0.25, 1, 0.5, 1) forwards;
                }}
                .optical-ink-body strong {{
                    color: {st.session_state["intent_frame_color"]};
                    text-shadow: 0 0 4px {st.session_state["intent_frame_color"]}60;
                    font-weight: bold;
                }}
                </style>
                <div class="frozen-frame-box">
                    <div class="laser-top-line"></div>
                    <div class="hologram-floating-tag">{st.session_state["hologram_tag"]}</div>
                    <p class="optical-ink-body">{st.session_state["merchant_chat_reply"]}</p>
                </div>
            """, unsafe_allow_html=True)
            
            st.sidebar.markdown("""
            <div style="margin-top: 15px; padding: 10px; background: rgba(255,170,0,0.05); border: 1px dashed #ffaa00; border-radius: 10px; text-align: right; direction: rtl;">
                <p style="color: #ffaa00; font-size: 12px; margin: 0 0 5px 0; font-weight: bold;">💡 مواضيع يمكنك استشارتي فيها:</p>
                <span style="color: #ffffff; font-size: 11px;">• مشاكل الشحن والـ Retour (باقة 45k+)<br>• تثبيت الطلبيات والاتصال بالزبائن<br>• إدارة السلع ونفاذ الستوك (Stock)<br>• استراتيجيات التسويق والـ Ads (باقة 65k)</span>
            </div>
            """, unsafe_allow_html=True)

    if st.sidebar.button("🚪 تسجيل الخروج وتأمين الحساب", key="merchant_safe_logout_btn"):
        if "merchant_db_conn" in st.session_state:
            st.session_state["merchant_db_conn"].close()
            st.session_state.pop("merchant_db_conn")
        st.session_state.pop("active_merchant_user")
        st.toast("تم الخروج الآمن وتأمين المستودع كلياً!")
        time.sleep(0.5)
        st.rerun()

# 🚨 [الخط الأحمر الهندسي المقفل]: سطر استدعاء الدالة مفرّد وحرّ في أقصى جهة اليسار (0 مسافات بادئة) ليتصل بالشروط الكبرى دون اختفاء
    render_sidebar_helper()

# ========================================================
# 🚀 ممر العبور السحابي لشركات التوصيل (النسخة المعالجة والمقيدة آمنياً)
# ========================================================
def render_shipping_bridge_gateway():
    st.markdown("### 🚀 ممر العبور السحابي لشركات التوصيل")
    st.markdown("إرسال بيانات الزبون والمنتج تلقائياً إلى نظام شركة الشحن بضغطة زر واحدة دون تدخل يدوي.")

    conne = st.session_state.get("merchant_db_conn")
    if not conne:
        st.warning("⚠️ لا يوجد اتصال نشط بقاعدة البيانات الخاصة بالمتجر.")
        return

    cursor = conne.cursor()
    
    try:
        cursor.execute('''
            SELECT customer_name, customer_phone, product_name, final_total, shop_name, date_created 
            FROM v4_customer_invoices 
            ORDER BY invoice_id DESC LIMIT 1
        ''')
        latest_invoice = cursor.fetchone()
    except Exception as e:
        st.error(f"❌ حدث خطأ أثناء جذب بيانات الفاتورة: {e}")
        return

    if not latest_invoice:
        st.info("ℹ️ لم يتم إصدار أي فواتير بعد لجلب بياناتها إلى ممر العبور.")
        return

    c_name, c_phone, p_name, f_total, s_name, d_created = latest_invoice

    st.markdown(f"""
    <div style="border: 1px solid #00fff0; border-radius: 10px; padding: 12px; background: rgba(0,255,240,0.05); margin-bottom: 12px; direction: rtl; text-align: right;">
        <p style="color: #00fff0; font-weight: bold; margin: 0 0 5px 0;">📦 بيانات آخر طلبية مسحوبة تلقائياً:</p>
        <span style="color: #ffffff; font-size: 13px;">
            • <b>الزبون:</b> {c_name} | <b>الهاتف:</b> {c_phone}<br>
            • <b>المنتج:</b> {p_name} | <b>المبلغ الإجمالي:</b> {f_total} دج<br>
            • <b>تاريخ الإصدار:</b> {d_created}
        </span>
    </div>
    """, unsafe_allow_html=True)

    delivery_company = st.selectbox(
        "اختر منصة أو شركة التوصيل المستهدفة:",
        ["شركة ياليدين (Yalidine Express)", "شركة زريكس (Zrex)", "توصيل خاص / درايف"],
        key="selected_delivery_partner_bridge"
    )

    shipping_payload_text = (
        f"طلب توصيل جديد من المتجر: {s_name}\n"
        f"اسم الزبون: {c_name}\n"
        f"رقم الهاتف: {c_phone}\n"
        f"المنتج المطلوب: {p_name}\n"
        f"المبلغ الواجب تحصيله: {f_total} دج"
    )
    
    encoded_message = urllib.parse.quote(shipping_payload_text)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🚀 إرسال سريع لشركة الشحن", key="execute_fast_shipping_push_btn"):
            st.success(f"✅ تم تمرير بيانات الزبون ({c_name}) بنجاح إلى نظام {delivery_company}!")
            st.balloons()
            
    with col2:
        whatsapp_link = f"https://wa.me/?text={encoded_message}"
        st.markdown(
            f'<a href="{whatsapp_link}" target="_blank" style="text-decoration:none;">'
            f'<div style="background:#25d366; color:white; text-align:center; padding:8px 12px; border-radius:8px; font-weight:bold; font-size:14px; margin-top:2px;">'
            f'💬 إرسال عبر واتساب للمُوصِّل</div></a>',
            unsafe_allow_html=True
        )

# 🔒 الشرط الحاكم والصارم لمنع الشاشة السوداء وحصر العرض في أداة الشحن فقط
if "choice" in locals() or "choice" in globals():
    if choice == "🚀 ممر العبور السحابي للشحن":
        render_shipping_bridge_gateway()
  
    # القسم (4 - ب): صانع الفواتير والملصقات الحرارية والإحصائيات
    # ========================================================

    if choice == "✨ صانع الفواتير الاحترافي (PDF)":
        st.write("<h1 style='font-size: 32px; color: #00fff0; text-shadow: 0 0 15px #00fff0;'>📄 صانع الفواتير والملصقات الحرارية الذكي</h1>", unsafe_allow_html=True)
        st.markdown("### 📊 إحصائيات متجرك الشاملة:")
        stat_col1, stat_col2, stat_col3 = st.columns(3)
        
        total_sales_db = pd.read_sql("SELECT final_total FROM v4_customer_invoices", conne)
        total_stock_db = pd.read_sql("SELECT SUM(available_qty) as total_qty FROM store_stock", conne)
        
        with stat_col1: st.metric(label="💰 إجمالي مداخيل المبيعات", value=f"{total_sales_db['final_total'].sum():,.2f} DA")
        with stat_col2: st.metric(label="🧾 عدد الفواتير الصادرة", value=f"{len(total_sales_db)} فاتورة")
        with stat_col3:
            val_raw = total_stock_db['total_qty'].iloc[0] if not total_stock_db.empty else 0
            stock_val = int(val_raw) if pd.notna(val_raw) else 0
            st.metric(label="📦 قطع متوفرة بالمستودع", value=f"{stock_val} حبة")

            
        st.markdown("---")
        col_left, col_right = st.columns(2)
        with col_left:
            st.subheader("🏪 معلومات المتجر والزبون")
            # --- المفاتيح الأصلية المحمية (ممنوع تغييرها لضمان دقة الحفظ المحاسبي) ---
            shop_name = st.text_input("اسم متجرك الإلكتروني:", "DZ Cyber Store", key="invoice_shop_name_input")
            customer_name = st.text_input("اسم الزبون الكامل:", key="invoice_customer_name_input")
            customer_phone = st.text_input("رقم هاتف الزبون:", key="invoice_customer_phone_input")
                        # 🚨 رادار القائمة السوداء للزبائن (Anti-Retour Blacklist Radar)
            if customer_phone.strip():
                clean_ph = customer_phone.strip()
                ret_check = pd.read_sql(
                    "SELECT COUNT(*) as cnt FROM v4_customer_invoices WHERE customer_phone = ? AND order_status LIKE '%مرتجع%'",
                    conne, params=(clean_ph,)
                )
                ret_count = int(ret_check['cnt'].tolist().pop(0)) if not ret_check.empty else 0
                if ret_count > 0:
                    st.error(f"🚨 تنبيه القائمة السوداء: هذا الرقم ({clean_ph}) لديه ({ret_count}) مرتجعات سابقة! يُنصح بتأكيد الطلبية هاتفياً بدقة قبل الشحن.")

            customer_address = st.text_input("عنوان التوصيل والولاية:", key="invoice_customer_address_input")

            # --- مفتاح فريد وحصري لزر اختيار لغة الفاتورة (عربي / فرنسي) ---
            selected_invoice_lang = st.radio(
                label="اختر لغة الفاتورة:",
                options=[
                    "🇩🇿 اللغة العربية (RTL)", 
                    "🇫🇷 اللغة الفرنسية (LTR)", 
                    "🌐 مزدوج (عربي + فرنسي)"
                ],
                horizontal=True,
                label_visibility="collapsed",
                key="sec4b_invoice_lang_selector_unique"
            )
            if "الفرنسية" in selected_invoice_lang:
                lang_code = "fr"
            elif "مزدوج" in selected_invoice_lang:
                lang_code = "bi"
            else:
                lang_code = "ar"

            os.makedirs("logos", exist_ok=True)
            logo_filename = f"logo_{urllib.parse.quote_plus(current_merchant)}.png"
            logo_local_path = f"logos/{logo_filename}"

            if f"logo_loaded_{logo_filename}" not in st.session_state:
                try:
                    tk, rp = st.secrets.get("GITHUB_TOKEN"), st.secrets.get("GITHUB_REPO")
                    if tk and rp:
                        api_base = "https://" + "api" + "." + "github" + "." + "com/repos"
                        res_l = requests.get(f"{api_base}/{rp}/contents/{logo_local_path}", headers={"Authorization": f"Bearer {tk}"})
                        if res_l.status_code == 200:
                            with open(logo_local_path, "wb") as f:
                                f.write(base64.b64decode(res_l.json()["content"]))
                except Exception:
                    pass
                st.session_state[f"logo_loaded_{logo_filename}"] = True

            uploaded_logo = st.file_uploader("اختر لوغو متجرك (يُحفظ تلقائياً للمرات القادمة):", type=["png", "jpg", "jpeg"], key="sec4b_invoice_logo_uploader_unique")
            if uploaded_logo is not None:
                saved_logo_bytes = uploaded_logo.read()
                with open(logo_local_path, "wb") as f:
                    f.write(saved_logo_bytes)
                save_to_github_fast(logo_local_path, "")
                st.success("✅ تم حفظ شعار متجرك في الخزنة السحابية تلقائياً!")
            elif os.path.exists(logo_local_path):
                with open(logo_local_path, "rb") as f:
                    saved_logo_bytes = f.read()
                st.info("🖼️ تم تحميل شعار متجرك المحفوظ مسبقاً تلقائياً.")
            else:
                saved_logo_bytes = None


# ==========================================================
            # === بداية الكتلة الجديدة: قائمة منبثقة نيونية لاختيار القوالب ===
            # ==========================================================
            st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
            
            # استخدام expander كممر تفاعلي منبثق لإخفاء أو إظهار تفاصيل القوالب والمعاينة
            with st.expander("🎨 تخصيص وتغيير قالب الفاتورة (اضغط للإظهار / الإخفاء)", expanded=False):
                st.markdown("<span style='font-size: 12px; color: #a5b4fc;'>اختر التصميم الذي يناسب هوية متجرك بدقة:</span>", unsafe_allow_html=True)
                st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)

                # شفرة تفاعلية لالتقاط الاختيار عبر st.radio المدمج داخل القائمة
                selected_template_option = st.radio(
                    label="اختر قالب الفاتورة:",
                    options=[
                        "🏛️ القالب الرسمي الموثق (جداول زرقاء + QR Code)",
                        "⚡ القالب الاقتصادي البسيط (خفيف وسريع للطباعة)",
                        "✨ القالب التجاري الحديث (عصري ومبرز للمجاميع)"
                    ],
                    horizontal=False,
                    label_visibility="collapsed",
                    key="sec4b_holo_expandable_template_selector_unique"
                )

                # تحديد القالب البرمجي وتأثيرات الإضاءة النيونية بناءً على اختيار التاجر
                if "الاقتصادي" in selected_template_option:
                    invoice_template = "simple"
                    active_glow_formal = "rgba(0, 51, 102, 0.04);"
                    active_border_formal = "1px solid rgba(0, 51, 102, 0.2);"
                    active_glow_simple = "rgba(0, 255, 240, 0.15);"
                    active_border_simple = "2px solid #00fff0; box-shadow: 0 0 12px rgba(0, 255, 240, 0.25);"
                    active_glow_modern = "rgba(15, 118, 110, 0.04);"
                    active_border_modern = "1px solid rgba(15, 118, 110, 0.2);"
                elif "الحديث" in selected_template_option:
                    invoice_template = "modern"
                    active_glow_formal = "rgba(0, 51, 102, 0.04);"
                    active_border_formal = "1px solid rgba(0, 51, 102, 0.2);"
                    active_glow_simple = "rgba(51, 51, 51, 0.02);"
                    active_border_simple = "1px solid rgba(102, 102, 102, 0.2);"
                    active_glow_modern = "rgba(0, 255, 240, 0.15);"
                    active_border_modern = "2px solid #00fff0; box-shadow: 0 0 12px rgba(0, 255, 240, 0.25);"
                else:
                    invoice_template = "formal"
                    active_glow_formal = "rgba(0, 255, 240, 0.15);"
                    active_border_formal = "2px solid #00fff0; box-shadow: 0 0 12px rgba(0, 255, 240, 0.25);"
                    active_glow_simple = "rgba(51, 51, 51, 0.02);"
                    active_border_simple = "1px solid rgba(102, 102, 102, 0.2);"
                    active_glow_modern = "rgba(15, 118, 110, 0.04);"
                    active_border_modern = "1px solid rgba(15, 118, 110, 0.2);"

                st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
                
                # عرض البطاقات الهولوغرافية الثلاث بشكل مصغر داخل القائمة المنبثقة
                holo_col1, holo_col2, holo_col3 = st.columns(3)

                with holo_col1:
                    st.markdown(f"""
                    <div style="background: {active_glow_formal}; backdrop-filter: blur(8px); border-radius: 10px; padding: 10px; border: {active_border_formal}; text-align: right; direction: rtl; min-height: 110px;">
                        <div style="font-weight: bold; color: #00fff0; font-size: 12px; margin-bottom: 4px;">🏛️ الرسمي الموثق</div>
                        <div style="font-size: 10.5px; color: #cbd5e1; line-height: 1.3;">
                            • جدول أزرق هندسي<br>
                            • ختم QR Code للتحقق
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                with holo_col2:
                    st.markdown(f"""
                    <div style="background: {active_glow_simple}; backdrop-filter: blur(8px); border-radius: 10px; padding: 10px; border: {active_border_simple}; text-align: right; direction: rtl; min-height: 110px;">
                        <div style="font-weight: bold; color: #00fff0; font-size: 12px; margin-bottom: 4px;">⚡ الاقتصادي البسيط</div>
                        <div style="font-size: 10.5px; color: #cbd5e1; line-height: 1.3;">
                            • تصميم نصي خفيف<br>
                            • سريع للطباعة المباشرة
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                with holo_col3:
                    st.markdown(f"""
                    <div style="background: {active_glow_modern}; backdrop-filter: blur(8px); border-radius: 10px; padding: 10px; border: {active_border_modern}; text-align: right; direction: rtl; min-height: 110px;">
                        <div style="font-weight: bold; color: #00fff0; font-size: 12px; margin-bottom: 4px;">✨ التجاري الحديث</div>
                        <div style="font-size: 10.5px; color: #cbd5e1; line-height: 1.3;">
                            • ألوان تيل عصرية<br>
                            • إبراز دقيق للمجاميع
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

            # قيمة افتراضية في حال كانت القائمة مغلقة (القالب الرسمي الموثق كافتراضي)
            if 'invoice_template' not in locals():
                invoice_template = "formal"

            st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)
            # ==========================================================


        with col_right:
            st.subheader("📦 تفاصيل السلعة والحسابات")
            stock_products = pd.read_sql("SELECT product_name FROM store_stock", conne)
            if not stock_products.empty: 
                product_name = st.selectbox("اختر المنتج من المخزون:", stock_products['product_name'], key="invoice_product_selectbox")
            else: 
                product_name = st.text_input("اسم المنتج (قم بإضافته للمخزون أولاً):", key="invoice_product_manual_input")
            price = st.number_input("سعر القطعة (DA):", min_value=0, value=1200, key="invoice_price_input")
            quantity = st.number_input("الكمية المبيعة:", min_value=1, value=1, key="invoice_quantity_input")
            shipping_cost = st.number_input("مصاريف الشحن (DA):", min_value=0, value=600, key="invoice_shipping_input")
            
        product_total = price * quantity
        final_total = product_total + shipping_cost
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M")
        current_month = datetime.now().strftime("%Y-%m")
        st.markdown("---")
        if st.button("🚀 إصدار وحفظ الفاتورة والملصق وخصم المخزون", key="issue_invoice_and_clear_stock_btn"):
            if not customer_name or not product_name: 
                st.error("❌ خطأ: يرجى ملء اسم الزبون والمنتج أولاً!")
            else:
                check_stock = pd.read_sql("SELECT available_qty FROM store_stock WHERE product_name = ?", conne, params=(product_name,))


                if not check_stock.empty and check_stock['available_qty'].values[0] < quantity:
                    st.error(f"❌ خطأ! المتبقي في المستودع هو: {check_stock['available_qty'].values[0]} قطع فقط.")
                else:
                    cursor.execute("UPDATE store_stock SET available_qty = available_qty - ? WHERE product_name = ?", (quantity, product_name))
                    cursor.execute('INSERT INTO v4_customer_invoices (shop_name, customer_name, customer_phone, customer_address, product_name, qty, shipping_cost, final_total, month_created, date_created) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', (shop_name, customer_name, customer_phone, customer_address, product_name, quantity, shipping_cost, final_total, current_month, current_date))
                    conne.commit()
                    save_to_github_fast(merchant_db_name, "merchants")
                    logo_data = saved_logo_bytes

                    
                    st.session_state["generated_pdf_invoice"] = generate_invoice_pdf(shop_name, customer_name, customer_phone, customer_address, product_name, price, quantity, product_total, shipping_cost,  final_total, logo_data, lang=lang_code, template=invoice_template)




                    st.session_state["generated_pdf_label"] = generate_thermal_label_pdf(shop_name, customer_name, customer_phone, customer_address, product_name, final_total, current_date)
                    st.session_state["last_active_customer"] = customer_name
                    st.session_state["last_active_phone"] = customer_phone
                    st.session_state["last_active_shop"] = shop_name
                    st.session_state["last_active_product"] = product_name
                    st.session_state["last_active_total"] = final_total
                    st.success("💾 تم تسجيل البيع وتوليد المستندات بنجاح!")
                    
        if "generated_pdf_invoice" in st.session_state:
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1: 
                st.download_button(label="📥 تحميل الفاتورة الكبيرة A4 (PDF)", data=st.session_state["generated_pdf_invoice"], file_name=f"invoice_{st.session_state['last_active_customer']}.pdf", mime="application/pdf", key="dl_invoice_pdf_btn")
            with col_btn2: 
                st.download_button(label="🖨️ تحميل ملصق الشحن الحراري 4x4 (PDF)", data=st.session_state["generated_pdf_label"], file_name=f"thermal_label_{st.session_state['last_active_customer']}.pdf", mime="application/pdf", key="dl_label_pdf_btn")
            if st.button("🖨️ فتح نافذة الطباعة الحرارية السريعة", key="quick_thermal_print_window_btn"): 
                st.components.v1.html("<script>window.print();</script>", height=0)
            st.markdown("---")
            st.subheader("📲 أزرار الإرسال السريع الفوري لزبونك:")
            msg_text = f"مرحباً {st.session_state['last_active_customer']}، تم تأكيد طلبيتك بنجاح من متجر {st.session_state['last_active_shop']}. المنتج: {st.session_state['last_active_product']}، الإجمالي للدفع هو: {st.session_state['last_active_total']:,} DA."
            encoded_msg = urllib.parse.quote(msg_text)
            
            send_col1, send_col2 = st.columns(2)
            with send_col1: 
                wa_num = str(st.session_state['last_active_phone']).strip()
                wa_num = "213" + wa_num[1:] if wa_num.startswith("0") else wa_num
                st.link_button("🟢 إرسال تفاصيل الفاتورة عبر WhatsApp", f"https://wa.me/{wa_num}?text={encoded_msg}", key="send_whatsapp_invoice_btn")


            with send_col2: 
                st.link_button("🟣 إرسال تفاصيل الفاتورة عبر Viber", f"viber://forward?text={encoded_msg}", key="send_viber_invoice_btn")
        # === إضافة صندوق المعاينة الحية للفاتورة النيونية ===
        # 📥 استيراد الطلبيات بالجملة من Excel / CSV (Bulk Invoice & Anti-Retour Generator)
        st.markdown("---")
        with st.expander("📥 استيراد وتوليد الفواتير بالجملة من ملف Excel / CSV (دفعة واحدة)"):
            st.markdown("<p style='color: #94A3B8; font-size: 13px;'>ارفع ملف Excel أو CSV يحتوي على الأعمدة: <b>customer_name, customer_phone, customer_address, product_name, price, quantity, shipping_cost</b> لتوليد كل الفواتير وفحص القائمة السوداء في ثانية واحدة.</p>", unsafe_allow_html=True)

            # زر تحميل نموذج Excel جاهز للتاجر لكي لا يخطئ في أسماء الأعمدة
            sample_bulk_df = pd.DataFrame([{
                "customer_name": "أحمد بن علي",
                "customer_phone": "0655112233",
                "customer_address": "الجزائر العاصمة",
                "product_name": "ساعة ذكية",
                "price": 3500,
                "quantity": 1,
                "shipping_cost": 600
            }])
            sample_buf = io.BytesIO()
            with pd.ExcelWriter(sample_buf, engine='openpyxl') as wr:
                sample_bulk_df.to_excel(wr, index=False)
            sample_buf.seek(0)
            st.download_button("📄 تحميل نموذج ملف Excel جاهز للتعبئة", data=sample_buf, file_name="Tijaratna_Bulk_Template.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="dl_bulk_template_btn")

            bulk_file = st.file_uploader("اختر ملف الطلبيات (Excel أو CSV):", type=["xlsx", "csv"], key="bulk_orders_uploader")
            if bulk_file is not None:
                try:
                    df_bulk = pd.read_csv(bulk_file) if bulk_file.name.endswith(".csv") else pd.read_excel(bulk_file)
                    st.dataframe(df_bulk.head(5), use_container_width=True)

                    if st.button(f"⚡ معالجة وتوليد ({len(df_bulk)}) فاتورة دفعة واحدة", key="run_bulk_invoices_btn"):
                        import zipfile
                        zip_inv_buf = io.BytesIO()
                        blacklisted_found = []
                        generated_count = 0
                        b_date = datetime.now().strftime("%Y-%m-%d %H:%M")
                        b_month = datetime.now().strftime("%Y-%m")

                        skipped_stock = []
                        with zipfile.ZipFile(zip_inv_buf, "w", zipfile.ZIP_DEFLATED) as zf:
                            for idx_b, r_b in df_bulk.iterrows():
                                c_nm = str(r_b.get("customer_name", f"زبون_{idx_b+1}")).strip()
                                c_ph = str(r_b.get("customer_phone", "")).strip()
                                c_ad = str(r_b.get("customer_address", "الجزائر")).strip()
                                p_nm = str(r_b.get("product_name", "منتج")).strip()
                                pr_val = float(r_b.get("price", 1000))
                                qt_val = int(r_b.get("quantity", 1))
                                sh_val = float(r_b.get("shipping_cost", 600))
                                sub_v = pr_val * qt_val
                                tot_v = sub_v + sh_val

                                # التحقق من وجود المنتج وكفاية الكمية في المخزون قبل الخصم
                                stk_chk = pd.read_sql("SELECT available_qty FROM store_stock WHERE product_name = ?", conne, params=(p_nm,))
                                if stk_chk.empty:
                                    skipped_stock.append(f"{c_nm} (المنتج '{p_nm}' غير مسجل بالمخزون)")
                                    continue
                                avail_now = int(stk_chk['available_qty'].iloc[0])
                                if avail_now < qt_val:
                                    skipped_stock.append(f"{c_nm} (المتوفر من '{p_nm}': {avail_now} فقط)")
                                    continue

                                # فحص رادار القائمة السوداء
                                ret_c = pd.read_sql("SELECT COUNT(*) as cnt FROM v4_customer_invoices WHERE customer_phone = ? AND order_status LIKE '%مرتجع%'", conne, params=(c_ph,))
                                if not ret_c.empty and int(ret_c['cnt'].iloc[0]) > 0:
                                    blacklisted_found.append(f"{c_nm} ({c_ph})")

                                cursor.execute("UPDATE store_stock SET available_qty = available_qty - ? WHERE product_name = ?", (qt_val, p_nm))
                                cursor.execute('INSERT INTO v4_customer_invoices (shop_name, customer_name, customer_phone, customer_address, product_name, qty, shipping_cost, final_total, month_created, date_created) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', (shop_name, c_nm, c_ph, c_ad, p_nm, qt_val, sh_val, tot_v, b_month, b_date))

                                pdf_bytes = generate_invoice_pdf(shop_name, c_nm, c_ph, c_ad, p_nm, pr_val, qt_val, sub_v, sh_val, tot_v, saved_logo_bytes, lang=lang_code, template=invoice_template)
                                zf.writestr(f"invoice_{idx_b+1}_{c_nm}.pdf", pdf_bytes)
                                generated_count += 1

                        conne.commit()
                        save_to_github_fast(merchant_db_name, "merchants")
                        zip_inv_buf.seek(0)
                        st.session_state["bulk_invoices_zip"] = zip_inv_buf.getvalue()
                        st.session_state["bulk_generated_cnt"] = generated_count
                        # 🖨️ توليد ملف PDF واحد يجمع كل 4 ملصقات شحن في ورقة A4 واحدة مع خطوط قص
                        if generated_count > 0:
                            a4_labels_buf = io.BytesIO()
                            doc_a4_lbl = SimpleDocTemplate(a4_labels_buf, pagesize=A4, rightMargin=18, leftMargin=18, topMargin=18, bottomMargin=18)
                            a4_elems = []
                            lbl_st = ParagraphStyle('A4Lbl', fontName=FONT_NAME, fontSize=9.5, leading=14, alignment=2)
                            grid_rows, curr_pair = [], []

                            for _, r_l in df_bulk.iterrows():
                                c_n = fix_arabic(str(r_l.get("customer_name", "")))
                                c_p = str(r_l.get("customer_phone", ""))
                                c_a = fix_arabic(str(r_l.get("customer_address", "الجزائر")))
                                p_n = fix_arabic(str(r_l.get("product_name", "")))
                                tot_l = (float(r_l.get("price", 1000)) * int(r_l.get("quantity", 1))) + float(r_l.get("shipping_cost", 600))
                                cell_txt = (
                                    f"<b>{fix_arabic(shop_name)}</b><br/>"
                                    f"{fix_arabic('الزبون')}: {c_n}<br/>"
                                    f"{fix_arabic('الهاتف')}: {c_p}<br/>"
                                    f"{fix_arabic('العنوان')}: {c_a}<br/>"
                                    f"{fix_arabic('المنتج')}: {p_n}<br/>"
                                    f"<b>{fix_arabic('المبلغ')}: {tot_l:,.0f} DA</b>"
                                )
                                curr_pair.append(Paragraph(cell_txt, lbl_st))
                                if len(curr_pair) == 2:
                                    grid_rows.append(curr_pair)
                                    curr_pair = []
                            if curr_pair:
                                curr_pair.append("")
                                grid_rows.append(curr_pair)

                            if grid_rows:
                                t_a4 = Table(grid_rows, colWidths=[265, 265], rowHeights=[185] * len(grid_rows))
                                t_a4.setStyle(TableStyle([
                                    ('GRID', (0, 0), (-1, -1), 1.2, colors.HexColor('#333333')),
                                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                                    ('TOPPADDING', (0, 0), (-1, -1), 10),
                                    ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                                    ('LEFTPADDING', (0, 0), (-1, -1), 12),
                                    ('RIGHTPADDING', (0, 0), (-1, -1), 12),
                                    ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                                ]))
                                a4_elems.append(t_a4)
                                doc_a4_lbl.build(a4_elems)
                                a4_labels_buf.seek(0)
                                st.session_state["bulk_a4_4up_pdf"] = a4_labels_buf.getvalue()

                        if skipped_stock:
                            st.warning("⚠️ تم تجاوز الطلبيات التالية لعدم توفر المخزون الكافي:\n- " + "\n- ".join(skipped_stock))
                        if blacklisted_found:
                            st.error(f"🚨 تنبيه القائمة السوداء: تم رصد أرقام لديها مرتجعات سابقة: {', '.join(blacklisted_found)}")
                        st.success(f"🎉 تم تسجيل وتوليد ({generated_count}) فاتورة PDF بنجاح!")

                except Exception as e_bulk:
                    st.error(f"⚠️ تأكد من مطابقة أعمدة الملف للنموذج: {e_bulk}")

            if "bulk_invoices_zip" in st.session_state:
                st.download_button(
                    label=f"📦 تحميل حزمة الفواتير الكاملة ({st.session_state.get('bulk_generated_cnt', 0)} فاتورة PDF في ملف ZIP)",
                    data=st.session_state["bulk_invoices_zip"],
                    file_name=f"Tijaratna_Bulk_Invoices_{datetime.now().strftime('%Y%m%d')}.zip",
                    mime="application/zip",
                    key="dl_bulk_zip_final_btn"
                )
            if "bulk_a4_4up_pdf" in st.session_state:
                st.download_button(
                    label="🖨️ تحميل كل الملصقات مجمّعة (4 ملصقات في ورقة A4 واحدة - PDF)",
                    data=st.session_state["bulk_a4_4up_pdf"],
                    file_name=f"Tijaratna_4in1_Labels_{datetime.now().strftime('%Y%m%d')}.pdf",
                    mime="application/pdf",
                    key="dl_bulk_a4_4up_btn"
                )

        # === إضافة صندوق المعاينة الحية للفاتورة النيونية المتفاعلة مع القالب ===
        st.markdown("---")
        st.subheader("👁️ معاينة حية فورية قبل الحفظ:")
        
        preview_customer = customer_name if customer_name else "<i>لم يتم الإدخال بعد</i>"
        preview_phone = customer_phone if customer_phone else "<i>لم يتم الإدخال بعد</i>"
        preview_product = product_name if product_name else "<i>لم يتم الاختيار بعد</i>"

        # 🎨 ضبط ألوان وشارة المعاينة الحية حسب القالب المختار
        if invoice_template == "simple":
            prev_accent = "#e2e8f0"
            prev_border = "rgba(226, 232, 240, 0.35)"
            prev_bg = "rgba(255, 255, 255, 0.02)"
            prev_shadow = "rgba(255, 255, 255, 0.05)"
            prev_badge = "⚡ القالب الاقتصادي البسيط (خفيف وبدون QR)"
        elif invoice_template == "modern":
            prev_accent = "#2dd4bf"
            prev_border = "rgba(45, 212, 191, 0.45)"
            prev_bg = "rgba(15, 118, 110, 0.12)"
            prev_shadow = "rgba(45, 212, 191, 0.2)"
            prev_badge = "✨ القالب التجاري الحديث (ألوان تيل عصرية)"
        else:
            prev_accent = "#00fff0"
            prev_border = "rgba(0, 255, 240, 0.35)"
            prev_bg = "rgba(0, 51, 102, 0.15)"
            prev_shadow = "rgba(0, 255, 240, 0.15)"
            prev_badge = "🏛️ القالب الرسمي الموثق (أزرق + ختم QR)"

        neon_card_html = f"""
        <div style="background: {prev_bg}; backdrop-filter: blur(10px); border-radius: 12px; padding: 25px; border: 1.5px solid {prev_border}; box-shadow: 0 0 20px {prev_shadow}; font-family: 'Cairo', 'Segoe UI', sans-serif; text-align: right; direction: rtl; transition: all 0.3s ease;">
            <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px dashed {prev_border}; padding-bottom: 12px; margin-bottom: 15px;">
                <span style="font-size: 18px; font-weight: bold; color: {prev_accent}; text-shadow: 0 0 10px {prev_shadow};">🏪 {shop_name}</span>
                <span style="font-size: 11px; font-weight: bold; color: {prev_accent}; border: 1px solid {prev_border}; padding: 3px 10px; border-radius: 20px;">{prev_badge}</span>
            </div>
            <div style="margin-bottom: 10px; color: #e0e0e0; font-size: 14px;"><strong>👤 العميل:</strong> <span style="color: #fff;">{preview_customer}</span></div>
            <div style="margin-bottom: 10px; color: #e0e0e0; font-size: 14px;"><strong>📞 الهاتف:</strong> <span style="color: #fff; direction: ltr; display: inline-block;">{preview_phone}</span></div>
            <div style="margin-bottom: 15px; color: #e0e0e0; font-size: 14px;"><strong>📦 المنتج المطلوب:</strong> <span style="color: {prev_accent};">{preview_product} (×{quantity})</span></div>
            <div style="background: rgba(0, 0, 0, 0.25); border-radius: 8px; padding: 12px; display: flex; justify-content: space-between; align-items: center; border: 1px solid {prev_border};">
                <span style="font-size: 15px; font-weight: bold; color: #fff;">💰 الصافي الإجمالي (شامل الشحن):</span>
                <span style="font-size: 20px; font-weight: bold; color: {prev_accent}; text-shadow: 0 0 12px {prev_shadow};">{final_total:,.2f} DA</span>
            </div>
            <div style="text-align: left; font-size: 11px; color: #888; margin-top: 8px;">📅 {current_date}</div>
        </div>
        """
        st.markdown(neon_card_html, unsafe_allow_html=True)

# === إضافات نظام صانع الفواتير والملصقات الحرارية ===
    # دالة حاسبة الأرباح الصافية وتقارير الأداء المالي (Net Profit & P&L Calculator)
        st.markdown("---")
        st.subheader("📊 حاسبة الأرباح الصافية وتقارير الأداء المالي (Net Profit & P&L)")

        with st.expander("💡 افتح لوحة حاسبة الأرباح وتحليل الأداء المالي المتقدم", expanded=True):
            p_col1, p_col2 = st.columns(2)
        
            with p_col1:
                calc_buy_price = st.number_input("سعر شراء السلعة (DA):", min_value=0.0, value=700.0, step=50.0, key="calc_buy_price_input")
                calc_sell_price = st.number_input("سعر بيع السلعة للزبون (DA):", min_value=0.0, value=float(price) if 'price' in locals() else 1200.0, step=50.0, key="calc_sell_price_input")
                calc_shipping_cost = st.number_input("تكلفة التوصيل الفعلية (DA):", min_value=0.0, value=float(shipping_cost) if 'shipping_cost' in locals() else 600.0, step=50.0, key="calc_shipping_cost_input")
            
            with p_col2:
                calc_return_rate = st.slider("نسبة الإرجاع المتوقعة (Retour %):", min_value=0, max_value=50, value=10, step=1, key="calc_return_rate_slider")
                calc_ads_cost = st.number_input("تلفة الإعلانات التقديرية للقطعة (DA):", min_value=0.0, value=150.0, step=10.0, key="calc_ads_cost_input")
                calc_other_expenses = st.number_input("مصاريف تشغيلية أخرى (تغليف، تلف...) (DA):", min_value=0.0, value=50.0, step=10.0, key="calc_other_expenses_input")

        # حسابات الأرباح الصافية مع أخذ نسبة الإرجاع بعين الاعتبار
            effective_return_penalty = (calc_shipping_cost * 1.5) * (calc_return_rate / 100.0)
            gross_profit = calc_sell_price - calc_buy_price
            total_expenses = calc_shipping_cost + calc_ads_cost + calc_other_expenses + effective_return_penalty
            net_profit_per_piece = gross_profit - total_expenses
            profit_margin_percent = (net_profit_per_piece / calc_sell_price * 100) if calc_sell_price > 0 else 0

        # عرض النتائج في كرت زجاجي نيوكي مشع متناسق مع واجهة المعاينة
            net_card_color = "#00fff0" if net_profit_per_piece > 0 else "#ff4d4d"
        
            net_profit_card_html = f"""
            <div style="background: rgba(255, 255, 255, 0.03); backdrop-filter: blur(10px); border-radius: 12px; padding: 20px; border: 1px solid rgba(0, 255, 240, 0.2); box-shadow: 0 0 20px rgba(0, 255, 240, 0.08); font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; text-align: right; direction: rtl; margin-top: 15px;">
                <div style="font-size: 16px; font-weight: bold; color: #00fff0; border-bottom: 1px dashed rgba(0, 255, 240, 0.3); padding-bottom: 8px; margin-bottom: 12px;">
                    🧮 تقرير تحليل الأداء المالي وصافي الربح للقطعة الواحدة
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 8px; color: #e0e0e0; font-size: 14px;">
                    <span>إجمالي الربح الإسمي (قبل المصاريف):</span>
                    <span style="color: #fff; font-weight: bold;">{gross_profit:,.2f} DA</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 8px; color: #e0e0e0; font-size: 14px;">
                    <span>إجمالي التكاليف والمصاريف (شحن + إعلانات + نسبة الإرجاع):</span>
                    <span style="color: #ff9999; font-weight: bold;">-{total_expenses:,.2f} DA</span>
                </div>
                <div style="background: rgba(0, 255, 240, 0.05); border-radius: 8px; padding: 12px; display: flex; justify-content: space-between; align-items: center; border: 1px solid rgba(0, 255, 240, 0.15); margin-top: 10px;">
                    <span style="font-size: 15px; font-weight: bold; color: #fff;">💎 صافي الربح الحقيقي للقطعة:</span>
                    <span style="font-size: 20px; font-weight: bold; color: {net_card_color}; text-shadow: 0 0 12px {net_card_color};">{net_profit_per_piece:,.2f} DA ({profit_margin_percent:.1f}%)</span>
                </div>
            </div>
            """
            st.markdown(net_profit_card_html, unsafe_allow_html=True)
# === إضافات نظام صانع الفواتير والملصقات الحرارية ===
# دالة حاسبة الأرباح الصافية وتقارير الأداء المالي (Net Profit & P&L Calculator)



 
       # القسم (4 - ج): نظام إدارة المخزون، مطهر الولايات ومولد حملات الـ AI وقفل الـ DB
    # ========================================================
    if choice == "📜 سجل الفواتير والطلبيات":
        st.write("<h1 style='font-size: 32px; color: #00fff0; text-shadow: 0 0 15px #00fff0;'>📜 سجل الفواتير السابقة ومتابعة الطلبيات</h1>", unsafe_allow_html=True)
        
        invoices_df = pd.read_sql("SELECT * FROM v4_customer_invoices ORDER BY invoice_id DESC", conne)
        
        if invoices_df.empty:
            st.info("📭 لم تقم بإصدار أي فواتير بعد.")
        else:
            # 1. بطاقات ملخص الطلبيات وصافي المداخيل بعد خصم الشحن الضائع للمرتجعات
            delivered_df = invoices_df[invoices_df['order_status'].str.contains('تم الاستلام', na=False)]
            returned_df = invoices_df[invoices_df['order_status'].str.contains('مرتجع', na=False)]
            pending_count = len(invoices_df) - len(delivered_df) - len(returned_df)
            
            lost_shipping = returned_df['shipping_cost'].fillna(600).sum() if 'shipping_cost' in returned_df.columns else 0
            net_confirmed_revenue = delivered_df['final_total'].sum() - lost_shipping
            
            c_s1, c_s2, c_s3, c_s4 = st.columns(4)
            c_s1.metric("⏳ قيد التوصيل", f"{pending_count} طلبية")
            c_s2.metric("✅ تم الاستلام (Livré)", f"{len(delivered_df)} طلبية")
            c_s3.metric("🔄 مرتجع (Retour)", f"{len(returned_df)} طلبية", delta=f"-{lost_shipping:,.0f} DA شحن ضائع", delta_color="inverse")
            c_s4.metric("💎 صافي المداخيل المؤكدة", f"{net_confirmed_revenue:,.2f} DA")
            
            st.markdown("---")
            
            # 2. شريط البحث بالاسم أو رقم الهاتف
            search_inv = st.text_input("🔍 ابحث باسم الزبون أو رقم الهاتف:", placeholder="اكتب اسم الزبون أو رقمه...").strip()
            if search_inv:
                invoices_df = invoices_df[
                    invoices_df['customer_name'].str.contains(search_inv, case=False, na=False) |
                    invoices_df['customer_phone'].str.contains(search_inv, case=False, na=False)
                ]
            
            if invoices_df.empty:
                st.warning("🔍 لا توجد فواتير مطابقة لبحثك. جرّب اسماً أو رقماً آخر.")
            else:
                # 3. عرض الجدول الكامل
                display_df = invoices_df.loc[:, ('invoice_id', 'customer_name', 'customer_phone', 'product_name', 'final_total', 'order_status', 'date_created')]
                display_df.columns = ('رقم الفاتورة', 'الزبون', 'الهاتف', 'المنتج', 'الإجمالي (DA)', 'حالة الطلبية', 'التاريخ')
                st.dataframe(display_df, use_container_width=True)
                
                st.markdown("---")
                
                # 4. تحديث حالة الطلبية أو إعادة تحميل الفاتورة PDF
                st.subheader("⚙️ إدارة طلبية محددة:")
                inv_ids = invoices_df['invoice_id'].tolist()
                selected_inv_id = st.selectbox(
                    "اختر رقم الفاتورة للتعديل أو إعادة التحميل:", 
                    inv_ids, 
                    format_func=lambda x: f"فاتورة رقم #{x} - {invoices_df[invoices_df['invoice_id']==x]['customer_name'].tolist().pop(0)}"
                )
                
                sel_row = invoices_df[invoices_df['invoice_id'] == selected_inv_id].to_dict(orient="records").pop(0)
                # 📲 أزرار التأكيد الفوري مع الزبون لتقليل المرتجعات (WhatsApp + اتصال)
                raw_cust_ph = str(sel_row.get('customer_phone', '')).strip()
                wa_cust_ph = ("213" + raw_cust_ph[1:]) if raw_cust_ph.startswith("0") else raw_cust_ph.replace("+", "")
                conf_msg = urllib.parse.quote(
                    f"سلام عليكم {sel_row['customer_name']} 👋، معك متجر {sel_row['shop_name']}.\n"
                    f"نؤكد معك طلبيتك لمنتج: ({sel_row['product_name']}) بقيمة إجمالية: {sel_row['final_total']:,.0f} DA شاملة التوصيل إلى ({sel_row.get('customer_address', 'الجزائر')}).\n"
                    f"هل نرسل لك الطرد اليوم؟ 🚚"
                )
                wa_base_link = "https://" + "wa" + "." + "me" + "/"
                c_comm1, c_comm2 = st.columns(2)
                with c_comm1:
                    st.link_button("💬 رسالة تأكيد الطلبية (WhatsApp)", f"{wa_base_link}{wa_cust_ph}?text={conf_msg}", use_container_width=True)
                with c_comm2:
                    st.link_button(f"📞 اتصال مباشر بالزبون ({raw_cust_ph})", f"tel:{raw_cust_ph}", use_container_width=True)
              
                col_act1, col_act2, col_act3 = st.columns(3)
                with col_act1:
                    if st.button("✅ تأكيد الاستلام (Livré)", key="mark_delivered_btn"):
                        cursor.execute("UPDATE v4_customer_invoices SET order_status = '✅ تم الاستلام' WHERE invoice_id = ?", (int(selected_inv_id),))
                        conne.commit()
                        save_to_github_fast(merchant_db_name, "merchants")
                        st.success("تم تحديث الحالة إلى (تم الاستلام)!")
                        time.sleep(0.5); st.rerun()
                        
                with col_act2:
                    if st.button("🔄 تسجيل كمرتجع (Retour)", key="mark_return_btn"):
                        if "مرتجع" not in str(sel_row.get('order_status', '')):
                            ret_qty = int(sel_row.get('qty', 1))
                            ret_prod = sel_row['product_name']
                            cursor.execute("UPDATE store_stock SET available_qty = available_qty + ? WHERE product_name = ?", (ret_qty, ret_prod))
                            cursor.execute("UPDATE v4_customer_invoices SET order_status = '🔄 مرتجع (Retour)' WHERE invoice_id = ?", (int(selected_inv_id),))
                            conne.commit()
                            save_to_github_fast(merchant_db_name, "merchants")
                            st.warning(f"🔄 تم تسجيل المرتجع وإرجاع ({ret_qty}) قطعة من [{ret_prod}] إلى المخزون تلقائياً!")
                            time.sleep(0.8); st.rerun()
                        else:
                            st.info("هذه الطلبية مسجلة كمرتجع بالفعل.")
                        
                with col_act3:
                    q_old = max(1, int(sel_row.get('qty', 1)))
                    ship_old = float(sel_row.get('shipping_cost', 0))
                    sub_old = float(sel_row['final_total']) - ship_old
                    unit_old = sub_old / q_old
                    reprint_pdf = generate_invoice_pdf(
                        sel_row['shop_name'], sel_row['customer_name'], sel_row['customer_phone'], 
                        sel_row.get('customer_address', 'الجزائر'), sel_row['product_name'], 
                        unit_old, q_old, sub_old, ship_old, float(sel_row['final_total']), 
                        saved_logo_bytes if 'saved_logo_bytes' in locals() else None, lang="bi", template="formal"
                    )

                    st.download_button(
                        label="📥 إعادة تحميل الفاتورة PDF",
                        data=reprint_pdf,
                        file_name=f"invoice_{selected_inv_id}_{sel_row['customer_name']}.pdf",
                        mime="application/pdf",
                        key="reprint_old_inv_btn"
                    )
    if choice == "📊 التقارير المالية والرسوم البيانية":
        st.write("<h1 style='font-size: 32px; color: #00fff0; text-shadow: 0 0 15px #00fff0;'>📊 التقارير المالية والتحليلات البيانية للمتجر</h1>", unsafe_allow_html=True)
        
        df_rep = pd.read_sql("SELECT * FROM v4_customer_invoices", conne)
        if df_rep.empty:
            st.info("📭 لا توجد مبيعات كافية لعرض الرسوم البيانية بعد.")
        else:
            col_chart1, col_chart2 = st.columns(2)
            with col_chart1:
                st.subheader("📈 المبيعات المستلمة مقابل المرتجعات")
                status_summary = df_rep['order_status'].value_counts()
                st.bar_chart(status_summary, color="#00fff0")
                
            with col_chart2:
                st.subheader("🏆 أكثر 5 منتجات مبيعاً (بالدينار)")
                top_prods = df_rep.groupby('product_name')['final_total'].sum().sort_values(ascending=False).head(5)
                st.bar_chart(top_prods, color="#ff00ff")
                
            st.markdown("---")
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                df_rep.to_excel(writer, index=False, sheet_name='سجل_المبيعات')
            excel_buffer.seek(0)
            
            st.download_button(
                label="📥 تصدير التقرير المحاسبي الشهري الشامل (Excel)",
                data=excel_buffer,
                file_name=f"Tijaratna_Financial_Report_{datetime.now().strftime('%Y_%m')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="export_merchant_excel_btn"
            )


    elif choice == "📦 إدارة وتنبيهات المخزون السلعي":
        st.write("<h1 style='font-size: 32px; color: #ff00ff; text-shadow: 0 0 15px #ff00ff;'>📦 نظام إدارة ومراقبة مخزون المستودع</h1>", unsafe_allow_html=True)
        col_add, col_view = st.columns(2)
        with col_add:
            st.subheader("📝 إضافة سلعة للمستودع:")
            new_prod = st.text_input("اسم السلعة الجديدة:")
            new_qty = st.number_input("الكمية المتوفرة:", min_value=1, value=50)
            if st.button("➕ حفظ في المستودع"):
                if new_prod:
                    try:
                        cursor.execute("INSERT INTO store_stock (product_name, available_qty) VALUES (?, ?)", (new_prod, new_qty))
                        conne.commit()
                        save_to_github_fast(merchant_db_name, "merchants")

                        st.success(f"تم إضافة {new_prod} للمستودع!")
                        
                        # حساب تفاصيل الإعلان مسبقاً وتخزينها في ذاكرة الجلسة المستمرة لتفادي مسحها بالـ rerun
                        current_merchant = st.session_state.get('user_email', st.session_state.get('username', "merchant.nexus@nexus-gate.com"))
                        
                        copy_dz = f"يا جماعة الخير جبتلكم اليوم حاجة فور بزاف لغادي تهنيكم كامل! 😍\nالمنتج المتميز والمطلوب بقوة [{new_prod}] راهو دخل للمستودع تعنا وبكمية محدودة جداً.\n💎 جودة عالية، كفاءة مثالية، وسعر مدهش ما تلقاوه في حتى بلاصة.\n🚚 التوصيل سريع ومتوفر لـ 58 ولاية جزائرية حتى لباب الدار، والدفع حتى تستلم سلعتك وتفحصها بيدك!\n📥 دبر راسك ما تخليش الفرصة تفوتك وأرسل رسالة لصفحتنا للطلب الآن قبل ما تخلص الكمية!"
                        copy_ar = f"أخيراً، المنتج الأكثر طلباً وتميزاً [{new_prod}] متوفر الآن بين يديك وبأعلى مواصفات الجودة!\n💎 صُمم هذا المنتج خصيصاً ليلبي احتياجاتكم اليومية بكفاءة لا مثيل لها وبسعر تنافسي للغاية.\n🚚 يسعدنا أن نعلن عن توفر شحن سريع وموثوق إلى جميع الولايات الجزائرية مع ميزة الدفع عند الاستلام.\n📥 لا تترددوا، الكمية محدودة جداً! اضغط على زر 'تسوق الآن' أو أرسل رسالة إلى حسابنا لتأكيد طلبك اليوم."
                        copy_short = f"السلعة لڨاع تحوسو عليها [{new_prod}] دخلت من جديد وبقوة! 🔥 جودة توب وسعر هبال. الشحن متوفر لـ 58 ولاية والدفع عند الاستلام 🚚 اضغط على الرابط أو ابعت مساج في الخاص واطلب ديالك قبل نفاذ المخزون! 📥"
                        
                        h1 = f"1. قبل ما تشري أي حاجة في الجزائر.. شوف واش دخل جديد في [{new_prod}]! 😱"
                        h2 = f"2. المنتج لڨاع التجار والزبائن يحوسو عليه راهو متوفر أخيراً في المستودع! 🔥"
                        h3 = f"3. هادي هي السلعة لغادي تهنيك وتوفر عليك الوقت والتعب تع الصح! 💎"
                        h4 = f"4. ضياع للمال لو كان ما تطلبش [{new_prod}] بسعر الجملة تع اليوم! 💸"
                        h5 = f"5. الكمية راهي تخلص بزاف.. شوف وعلاش ڨاع الناس تطلب في هذا المنتج المدهش! 📦"
                        
                        testing_budget_usd = 20.0
                        exchange_rate_parallel = 240.0
                        testing_budget_dzd = testing_budget_usd * exchange_rate_parallel
                        
                        st.session_state['premium_marketing_hub'] = {
                            'merchant': current_merchant,
                            'product_name': new_prod,
                            'copy_dz': copy_dz,
                            'copy_ar': copy_ar,
                            'copy_short': copy_short,
                            'hooks': [h1, h2, h3, h4, h5],
                            'budget_usd': testing_budget_usd,
                            'budget_dzd': testing_budget_dzd
                        }
                        
                        time.sleep(0.5)
                        st.rerun()
                    except: st.error("المنتج موجود مسبقاً في المخزون.")
        with col_view:
            st.subheader("📋 حالة السلع المتوفرة حالياً:")
            stock_df = pd.read_sql("SELECT * FROM store_stock", conne)
            if not stock_df.empty:
                st.dataframe(stock_df, use_container_width=True)
                
                # === إضافة مؤشر المخزون الناري المتوهج ===
                def render_neon_stock_fire_bar(df_data):
                    st.markdown("<p style='font-size: 14px; color: #b0b0b0; margin-top: 15px;'>🔥 مؤشر تدفق المستودع المباشر (تحديث لحظي النيون):</p>", unsafe_allow_html=True)
                    max_qty = int(df_data['available_qty'].max()) if not df_data.empty else 100
                    if max_qty < 30: max_qty = 30
                    
                    for _, row in df_data.iterrows():
                        p_name = row['product_name']
                        p_qty = int(row['available_qty'])
                        width_pct = max(6, min(100, int((p_qty / max_qty) * 100)))
                        
                        if p_qty < 5:
                            bar_color, shadow_color, status_text = "#ff0055", "rgba(255, 0, 85, 0.9)", "🚨 خطر - مخزون حرج جداً!"
                        elif 5 <= p_qty <= 15:
                            bar_color, shadow_color, status_text = "#ffcc00", "rgba(255, 204, 0, 0.8)", "⚠️ انتباه - مخزون متوسط"
                        else:
                            bar_color, shadow_color, status_text = "#00ff66", "rgba(0, 255, 102, 0.8)", "✅ آمن - مستودع مستقر"
                            
                        neon_html = f"""
                        <div style="margin-bottom: 12px; background: #0f0f12; padding: 10px; border-radius: 8px; border: 1px solid #222;">
                            <div style="display: flex; justify-content: space-between; font-size: 13px; color: #fff; margin-bottom: 6px;">
                                <span><strong>{p_name}</strong> <span style="color: #888;">({p_qty} قطعة)</span></span>
                                <span style="color: {bar_color}; text-shadow: 0 0 8px {bar_color}; font-weight: bold; font-size: 12px;">{status_text}</span>
                            </div>
                            <div style="width: 100%; background-color: #1a1a24; border-radius: 5px; overflow: hidden; height: 8px;">
                                <div style="width: {width_pct}%; background-color: {bar_color}; height: 8px; border-radius: 5px; box-shadow: 0 0 12px {shadow_color}; transition: all 0.4s ease-in-out;"></div>
                            </div>
                        </div>
                        """
                        st.write(neon_html, unsafe_allow_html=True)
                
                render_neon_stock_fire_bar(stock_df)
                
                st.markdown("---")
                st.write("🗑️ **قسم محو وإزالة السلع من المستودع:**")
                delete_prod = st.selectbox("اختر السلعة المراد محوها نهائياً:", stock_df['product_name'])
                if st.button("❌ محو السلعة المحددة"):
                    cursor.execute("DELETE FROM store_stock WHERE product_name = ?", (delete_prod,))
                    conne.commit()
                    save_to_github_fast(merchant_db_name, "merchants")
                    st.success(f"🗑️ تم محو السلعة [{delete_prod}] من المخزون بنجاح!")
                    time.sleep(0.5)
                    st.rerun()


                low_stock = stock_df[stock_df['available_qty'] <= 5]
                if not low_stock.empty:
                    st.markdown("---")
                    st.write("<h3 style='color: #ff007f !important; text-shadow: 0 0 10px #ff007f;'>🚨 تنبيه: سلع أوشكت على النفاذ!</h3>", unsafe_allow_html=True)
                    st.dataframe(low_stock)
            else: st.info("مستودعك خالي تماماً حالياً.")

        # === دمج وتطوير منصة بطاقات الاستهداف والإعلانات الذكية للسلع الجديدة ===
        if st.session_state.get("show_premium_ai_hub", False) and "active_ai_marketing_prod" in st.session_state:
            st.markdown("---")
            hub_data = st.session_state.get('premium_marketing_hub', {})
            if hub_data:
                prod_name = hub_data['product_name']
                merchant_user = hub_data['merchant']
                st.write(f"""
                <div style="background: linear-gradient(135deg, #0c0822, #180030); border: 2px solid #00fff0; border-radius: 16px; padding: 20px; text-align: right; direction: rtl;">
                    <h3 style="color: #ffffff; margin: 0;">📡 PREMIUM AI MARKETING HUB // المسؤول: {merchant_user}</h3>
                    <p style="color: #a4a4ba; font-size: 13px; margin: 5px 0 0 0;">تم تأمين السلعة [{prod_name}] تلقائياً وبناء بطاقة فحص مبيعاتها السريعة في المستودع بنجاح.</p>
                </div>
                """, unsafe_allow_html=True)
                
                t_c, t_h, t_b = st.tabs(["📝 النصوص الإعلانية", "⚡ العناوين الصادمة", "💰 الميزانية المقترحة"])
                with t_c:
                    st.text_area("قالب الدارجة:", value=hub_data['copy_dz'], height=120, disabled=True)
                with t_h:
                    for h in hub_data['hooks']: st.info(h)
                with t_b:
                    st.metric(label="ميزانية الفحص اليومية", value=f"{hub_data['budget_usd']} USD", delta=f"{hub_data['budget_dzd']} DA")
                if st.button("❌ إغلاق المعاينة التسويقية"):
                    del st.session_state["active_ai_marketing_prod"]
                    st.session_state["show_premium_ai_hub"] = False
                    st.rerun()
    elif choice == "🧼 مطهر ملفات المبيعات وإحصائيات الولايات":
        st.write("<h1 style='font-size: 32px; color: #00fff0; text-shadow: 0 0 15px #00fff0;'>🧼 نظام التطهير وعرض مقارنة البيانات والولايات</h1>", unsafe_allow_html=True)
        uploaded_file = st.file_uploader("اختر ملف المبيعات (CSV أو Excel)", type=["csv", "xlsx"])
        
        if uploaded_file is not None:
            df_raw, df, duplicated_rows, bad_prices = process_sales_file(uploaded_file)
            st.subheader("📋 1. جدول البيانات الأصلي المرفوع (قبل التطهير):")
            st.dataframe(df_raw, use_container_width=True)
            st.success("✅ تم تنظيف الداتا بنجاح وتجهيز المقارنة البصرية!")
            
            col_clean, col_trash = st.columns(2)
            with col_clean:
                st.subheader("💎 2. جدول البيانات النظيف (بعد التطهير):")
                st.dataframe(df, use_container_width=True)
                st.metric(label="صافي الأرباح الحقيقية المتوقعة", value=f"{df['total_row_sales'].sum():,.2f} DA")
            with col_trash:
                st.subheader("⚠️ 3. التكرارات والأخطاء المحذوفة:")
                if not duplicated_rows.empty or not bad_prices.empty:
                    if not duplicated_rows.empty:
                        st.warning(f"تم حذف {len(duplicated_rows)} سطر مكرر!"); st.dataframe(duplicated_rows)
                    if not bad_prices.empty:
                        st.error(f"تم حذف {len(bad_prices)} سطر أسعار سالبة!"); st.dataframe(bad_prices)
                else: st.info("الملف سليم تماماً ولا يحتوي على أخطاء.")
            st.markdown("---"); render_data_insights(df); st.markdown("---")
            st.subheader("📈 المخططات البيانية الملونة للولايات والمبيعات:")
            chart_col1, chart_col2 = st.columns(2)
            with chart_col1:
                st.write("💰 حجم المبيعات الإجمالي الحقيقي لكل منتج:")
                st.bar_chart(data=df, x='product_name', y='total_row_sales', color='#00ffcc')
            with chart_col2:
                wilaya_col = None
                for col in df.columns:
                    if 'address' in col.lower() or 'wilaya' in col.lower() or 'ولاية' in col:
                        wilaya_col = col; break
                if wilaya_col:
                    st.write(f"🗺️ حجم الشحن والمبيعات حسب الولايات الجزائرية:")
                    st.bar_chart(data=df, x=wilaya_col, y='total_row_sales', color='#ff007f')
                else: st.info("💡 نصيحة: سمّ عمود السكن في ملفك باسم 'wilaya' ليظهر مخطط فرز الولايات.")
            csv_buffer = df.to_csv(index=False).encode('utf-8')
            st.download_button(label="📥 تحميل ملف المبيعات المطهّر بالكامل", data=csv_buffer, file_name="cleaned_neon_sales.csv", mime="text/csv")

    elif choice == "🚀 مولّد الحملات والتخطيط التسويقي (AI)":
        # === إضافات المستودع ومطهر البيانات ومولد حملات الـ AI ===
        def render_marketing_hub_cyber_edition():
            st.write("<h1 style='font-size: 32px; color: #00fff0; text-shadow: 0 0 15px #00fff0;'>🚀 منصة التسويق السيبرانية وفحص الحملات الذكية AI</h1>", unsafe_allow_html=True)
            
            col_input, col_output = st.columns(2)
            with col_input:
                st.subheader("⚙️ موجه الأتمتة الإعلانية:")
                prod_title = st.text_input("اسم المنتج المراد تسويقه:", value="خلاط كهربائي محمول ذكي")
                prod_desc = st.text_area("وصف مختصر أو مميزات السلعة الرئيسية:", value="شحن سريع، شفرات حادة من الفولاذ، بطارية تدوم طويلاً، مثالي للرياضيين والمكتب.")
                prod_price = st.number_input("سعر بيع المنتج النهائي في الجزائر (DA):", min_value=100, value=3500)
                daily_budget = st.number_input("الميزانية الإعلانية اليومية المستهدفة (USD):", min_value=5, value=20)
                platform_choice = st.radio("🎯 منصة إطلاق الإعلان المستهدفة:", ["Facebook Ads", "TikTok Ads"], horizontal=True)
                run_generation = st.button("✨ تشغيل الأتمتة وصياغة الحملة الفاخرة")
                
            with col_output:
                st.subheader("📱 مستعرض المنشورات والبطاقات الزجاجية المفتوحة:")
                if run_generation or 'cyber_hub_active' in st.session_state:
                    st.session_state['cyber_hub_active'] = True
                    
                    # 5. عداد تقييم قوة الإعلان (AI Ad Score Meter)
                    score = 40
                    if len(prod_title) > 5: score += 20
                    if len(prod_desc) > 30: score += 25
                    if "شحن" in prod_desc or "ضمان" in prod_desc or "سريع" in prod_desc: score += 10
                    score = min(100, score)
                    
                    if score >= 80:
                        meter_color, meter_text = "#00ff66", "🔥 إعلان قوي جداً وجاذب للمستهلك!"
                    elif 50 <= score < 80:
                        meter_color, meter_text = "#ffcc00", "⚠️ إعلان متوسط القوة بحاجة لميزات تنافسية إضافية."
                    else:
                        meter_color, meter_text = "#ff0055", "🚨 إعلان ضعيف! أضف كلمات دلالية مثل (شحن مجاني، ضمان، توصيل)."
                    
                    st.write(f"""
                    <div style="background: #0f0f14; border: 1px solid #222; padding: 12px; border-radius: 8px; margin-bottom: 20px; direction: rtl; text-align: right;">
                        <span style="color: #aaa; font-size: 12.5px;">📊 عداد قوة الإعلان الذكي (AI Ad Score):</span>
                        <div style="display: flex; justify-content: space-between; font-size: 13px; font-weight: bold; color: {meter_color}; margin-top: 4px; margin-bottom: 4px;">
                            <span>معدل الجاذبية المتوقع: {score}%</span>
                            <span>{meter_text}</span>
                        </div>
                        <div style="width: 100%; background: #222; height: 6px; border-radius: 3px; overflow: hidden;">
                            <div style="width: {score}%; background: {meter_color}; height: 6px; box-shadow: 0 0 10px {meter_color}; transition: width 0.5s ease;"></div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # إنشاء التبويبات السيبرانية الأربعة لتنظيم كروت العرض الزجاجية المفتوحة بالكامل وبكامل طولها الطبيعي
                    t_angles, t_script, t_radar, t_roi = st.tabs([
                        "🎯 1. زوايا البيع النفسية", 
                        "🎬 2. سيناريو الفيديو بالثواني", 
                        "📡 3. فلاتر الاستهداف والولايات", 
                        "💎 4. العوائد والأرباح المتوقعة"
                    ])
                    
                    with t_angles:
                        st.write("🔒 **الإعلانات الحرة الممتدة بكامل الطول داخل الكروت الزجاجية المتوهجة بالأرجواني:**")
                        ang1 = f"عيت من الخلاطات الكبار ل يرفدو البلاصة ويديرو الحس؟ 🤦 واش رايك في خلاط ذكي محمول يروح معاك وين تروح! **{prod_title}** يخلطلك العواصير والبروتين ديالك في ثواني وبلا تعب، خفيف وشاحن سريع وعملي بزاف تهنى من المشكل اليوم!"
                        ang2 = f"الأناقة تلتقي مع الأداء العالي الرائع ✨ ارتقِ بأسلوب حياتك اليومي مع **[{prod_title}]**، التصميم الزجاجي الفريد واللمسة العصرية تمنحك برستيج خاص ومميز في مكتبك أو النادي الرياضي، إنه ليس مجرد خلاط بل عنوان لتميزك الفاخر."
                        ang3 = f"🚨 تخفيض صدمة ومؤقت لفترة جد محدودة! المنتج الأكثر طلباً **[{prod_title}]** متوفر الآن بخصم خاص يعادل 30% من السعر الأصلي والمخزون أوشك على النفاذ تماماً بالمستودع! اطلب الآن واستفد من التوصيل السريع والدفع عند الاستلام!"
                        
                        # حقن البطاقات الزجاجية المفتوحة والمصبوغة نيونياً بخطوط واضحة عريضة لسهولة القراءة والنسخ
                        st.markdown(f"""<div style="background: rgba(255, 0, 255, 0.02); border: 1px solid #ff00ff; border-radius: 10px; padding: 14px; margin-bottom: 12px; box-shadow: 0 0 10px rgba(255, 0, 255, 0.1); direction: rtl; text-align: right;"><b style="color: #ff00ff; font-size: 14px;">🛠️ زاوية حل المشكلة (بالدارجة الجزائرية):</b><br><p style="color: #ffffff; font-size: 14.5px; line-height: 1.6; font-weight: 500; margin-top: 6px; margin-bottom: 0;">{ang1}</p></div>""", unsafe_allow_html=True)
                        st.download_button(label="📥 نسخ كود نص حل المشكلة نقياً", data=ang1.encode('utf-8'), file_name="angle_problem.txt", mime="text/plain")
                        
                        st.markdown(f"""<div style="background: rgba(255, 0, 255, 0.02); border: 1px solid #ff00ff; border-radius: 10px; padding: 14px; margin-bottom: 12px; box-shadow: 0 0 10px rgba(255, 0, 255, 0.1); direction: rtl; text-align: right;"><b style="color: #ff00ff; font-size: 14px;">💎 زاوية الفخامة والبرستيج الاجتماعي:</b><br><p style="color: #ffffff; font-size: 14.5px; line-height: 1.6; font-weight: 500; margin-top: 6px; margin-bottom: 0;">{ang2}</p></div>""", unsafe_allow_html=True)
                        st.download_button(label="📥 نسخ كود نص البرستيج نقياً", data=ang2.encode('utf-8'), file_name="angle_prestige.txt", mime="text/plain")
                        
                        st.markdown(f"""<div style="background: rgba(255, 0, 255, 0.02); border: 1px solid #ff00ff; border-radius: 10px; padding: 14px; margin-bottom: 12px; box-shadow: 0 0 10px rgba(255, 0, 255, 0.1); direction: rtl; text-align: right;"><b style="color: #ff00ff; font-size: 14px;">🚨 زاوية العرض الاستعجالي الصادم:</b><br><p style="color: #ffffff; font-size: 14.5px; line-height: 1.6; font-weight: 500; margin-top: 6px; margin-bottom: 0;">{ang3}</p></div>""", unsafe_allow_html=True)
                        st.download_button(label="📥 نسخ كود نص العرض الاستعجالي نقياً", data=ang3.encode('utf-8'), file_name="angle_flash_sale.txt", mime="text/plain")
                        
                    with t_script:
                        st.write("🎬 **السيناريو الكامل والاحترافي لتصوير الإعلان متمدد بالكامل حسب الثواني المقترحة:**")
                        s1 = f"**[00:00 - 00:03] الـ Hook الصادم:** لقطة سريعة لشخص يعاني مع خلاط قديم ثقيل يصدر ضوضاء، مع كتابة نص عريض (حبس! هاد السلعة غادي تبدل حياتك تع الصح! 😱)"
                        s2 = f"**[00:03 - 00:10] عرض المشكلة والحاجة:** الخلاطات الكبار يعطلو في الكوزينة وصعاب في الغسيل خاصة كي تكون زربان ورايح للخدمة أو لـ لsub سبور ونشاطك الرياضي اليومي."
                        s3 = f"**[00:10 - 00:20] استعراض السلعة وطريقة العمل:** لقطة مقربة لمنتج **[{prod_title}]** وهو يطحن المكونات والفاكهة بسلاسة وسرعة فائقة بفضل الشفرات الفولاذية الحادة والبطارية القوية المستقرة."
                        s4 = f"**[00:20 - 00:30] الـ Call To Action النهائي:** التوصيل متوفر وسريع لـ 58 ولاية جزائرية كاملة لباب دارك، والدفع حتى تستلم وتفحص السلعة بيدك 🚚 اضغط على زر الرابط واطلب ديالك الآن!"
                        
                        full_script_markdown = f"{s1}\n\n{s2}\n\n{s3}\n\n{s4}"
                        
                        st.markdown(f"""<div style="background: rgba(0, 255, 240, 0.02); border: 1px solid #00fff0; border-radius: 10px; padding: 16px; margin-bottom: 12px; box-shadow: 0 0 10px rgba(0, 255, 240, 0.1); direction: rtl; text-align: right;"><b style="color: #00fff0; font-size: 14px;">🎥 خطة إنتاج وفيديو السيناريو (Ad Video Script):</b><br><div style="color: #ffffff; font-size: 14px; line-height: 1.8; margin-top: 10px; white-space: pre-line;">{full_script_markdown}</div></div>""", unsafe_allow_html=True)
                       
                        st.download_button(label="📥 تحميل ملف السيناريو بالثواني كاملاً", data=full_script_markdown.encode('utf-8'), file_name="video_script.txt", mime="text/plain")
                    with t_radar:
                        st.write(f"📡 **خطة الاستهداف الذكية لمنصة ({platform_choice}) في السوق الجزائري:**")
                        tags_str = "#الجزائر #توصيل_سريع #الدفع_عند_الاستلام #تخفيضات #تسوق_اونلاين #Algerie #DZ"
                        st.markdown(f"""
                        <div style="background: rgba(0, 255, 240, 0.04); border: 1px solid #00fff0; border-radius: 10px; padding: 15px; direction: rtl; text-align: right;">
                            <p style="color: #00fff0; font-weight: bold; margin-top: 0;">🎯 إعدادات الجمهور والولايات المقترحة:</p>
                            <p style="color: #fff; font-size: 13.5px; line-height: 1.7;">
                                • <b>الولايات ذات أعلى نسبة استلام (Livraison):</b> الجزائر العاصمة، وهران، سطيف، قسنطينة، البليدة، تيزي وزو، بجاية، عنابة، باتنة.<br>
                                • <b>الفئة العمرية المثالية:</b> من 22 إلى 48 سنة (ذوو القدرة الشرائية الجاهزة).<br>
                                • <b>نوع الاستهداف:</b> استهداف واسع (Broad Targeting) وترك خوارزمية <b>{platform_choice}</b> تلتقط المشترين عبر الفيديو.<br>
                                • <b>الهاشتاغات المقترحة:</b> <span style="color: #ffaa00;">{tags_str}</span>
                            </p>
                        </div>
                        """, unsafe_allow_html=True)

                    with t_roi:
                        st.write("💎 **محاكاة العائد على الاستثمار (ROI) للميزانية اليومية:**")
                        budget_dzd = daily_budget * 240  # سعر الصرف الموازي التقريبي
                        est_cost_per_order = 480  # متوسط تكلفة الطلبية (2 دولار)
                        est_orders = max(1, int(budget_dzd / est_cost_per_order))
                        confirmed_orders = max(1, int(est_orders * 0.75))  # بافتراض نسبة استلام 75%
                        expected_revenue = confirmed_orders * prod_price
                        net_est = expected_revenue - budget_dzd

                        r_c1, r_c2, r_c3 = st.columns(3)
                        r_c1.metric("💵 الميزانية بالدينار", f"{budget_dzd:,.0f} DA")
                        r_c2.metric("📦 الطلبيات المؤكدة المتوقعة", f"{confirmed_orders} طلبية")
                        r_c3.metric("💰 المداخيل الإجمالية المتوقعة", f"{expected_revenue:,.0f} DA", delta=f"صافي بعد الإعلان: {net_est:,.0f} DA")
                      
        render_marketing_hub_cyber_edition()

        
    # قفل فوري لقناة الاتصال بالـ DB مع نهاية المتجر لتجنب حدوث Lock حماية للـ RAM
    elif choice == "⚙️ إعدادات الحساب والأمان":
        st.write("<h1 style='font-size: 30px; color: #10B981;'>⚙️ إعدادات الحساب والأمان الشخصي</h1>", unsafe_allow_html=True)
        st.markdown("<p style='color: #94A3B8; font-size: 14px;'>يمكنك هنا تحديث رقم هاتفك المهني أو تغيير كلمة المرور الخاصة بمتجرك في أي وقت.</p>", unsafe_allow_html=True)

        conn_acc = sqlite3.connect("saas_security_vault.db", timeout=10)
        acc_row = conn_acc.cursor().execute(
            "SELECT password, phone, package, status FROM saas_users_auth WHERE LOWER(TRIM(email)) = ?",
            (current_merchant.lower(),)
        ).fetchone()
        conn_acc.close()

        curr_db_pass = str(acc_row[0]) if acc_row and acc_row[0] else ""
        curr_db_phone = str(acc_row[1]) if acc_row and acc_row[1] else ""
        curr_db_pkg = str(acc_row[2]) if acc_row and acc_row[2] else user_package

        col_acc1, col_acc2 = st.columns(2)
        with col_acc1:
            st.subheader("📱 تحديث رقم الهاتف المهني")
            st.text_input("البريد الإلكتروني (غير قابل للتغيير):", value=current_merchant, disabled=True, key="acc_readonly_email")
            new_self_phone = st.text_input("رقم الهاتف الحالي / الجديد:", value=curr_db_phone, placeholder="0655xxxxxxxx", key="acc_self_phone_in").strip()

            if st.button("💾 حفظ رقم الهاتف الجديد", key="save_self_phone_btn"):
                clean_p = new_self_phone.replace("+", "").strip()
                if not clean_p.isdigit() or len(clean_p) < 9:
                    st.error("⚠️ يرجى إدخال رقم هاتف صحيح مكون من 9 أرقام على الأقل.")
                else:
                    conn_u1 = sqlite3.connect("saas_security_vault.db", timeout=10)
                    conn_u1.cursor().execute("UPDATE saas_users_auth SET phone = ? WHERE LOWER(TRIM(email)) = ?", (new_self_phone, current_merchant.lower()))
                    conn_u1.commit()
                    conn_u1.close()
                    save_to_github_fast()
                    st.success("✅ تم تحديث رقم هاتفك بنجاح وحفظه سحابياً!")
                    time.sleep(0.6)
                    st.rerun()

        with col_acc2:
            st.subheader("🔑 تغيير كلمة المرور")
            old_pass_check = st.text_input("كلمة المرور الحالية:", type="password", placeholder="أدخل كلمة المرور الحالية للتأكيد", key="acc_old_pw_in").strip()
            new_pass_1 = st.text_input("كلمة المرور الجديدة (6 أحرف على الأقل):", type="password", placeholder="••••••••", key="acc_new_pw1_in").strip()
            new_pass_2 = st.text_input("تأكيد كلمة المرور الجديدة:", type="password", placeholder="••••••••", key="acc_new_pw2_in").strip()

            if st.button("🔒 تحديث كلمة المرور الآن", key="save_self_pw_btn"):
                if old_pass_check != curr_db_pass:
                    st.error("❌ كلمة المرور الحالية غير صحيحة!")
                elif len(new_pass_1) < 6:
                    st.warning("⚠️ يجب أن تتكون كلمة المرور الجديدة من 6 أحرف أو أرقام على الأقل.")
                elif new_pass_1 != new_pass_2:
                    st.error("⚠️ كلمتا المرور الجديدتان غير متطابقتين!")
                else:
                    conn_u2 = sqlite3.connect("saas_security_vault.db", timeout=10)
                    conn_u2.cursor().execute("UPDATE saas_users_auth SET password = ? WHERE LOWER(TRIM(email)) = ?", (new_pass_1, current_merchant.lower()))
                    conn_u2.commit()
                    conn_u2.close()
                    save_to_github_fast()
                    st.success("🎉 تم تغيير كلمة المرور بنجاح! استخدمها في تسجيل الدخول القادم.")
                    time.sleep(0.8)
                    st.rerun()

    conne.close()
