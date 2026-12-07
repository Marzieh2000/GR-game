from flask import Flask, send_file, request, jsonify, Response
import os
import json
from datetime import datetime
from openpyxl import Workbook, load_workbook

app = Flask(__name__)
SCORES_FILE = "scores.json"
EXCEL_FILE = "scores.xlsx"

# ========== ایجاد فایل‌ها در صورت نبود ==========
if not os.path.exists(SCORES_FILE):
    with open(SCORES_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)

if not os.path.exists(EXCEL_FILE):
    wb = Workbook()
    ws = wb.active
    ws.append(['ردیف', 'نام بازیکن', 'امتیاز', 'مرحله', 'تاریخ', 'ساعت', 'IP'])
    wb.save(EXCEL_FILE)

# ========== توابع کمکی ==========
def add_to_excel(name, score, stage, ip):
    """اضافه کردن امتیاز به فایل اکسل"""
    wb = load_workbook(EXCEL_FILE)
    ws = wb.active
    row_num = ws.max_row
    now = datetime.now()
    ws.append([
        row_num, 
        name, 
        score, 
        stage, 
        now.strftime("%Y-%m-%d"), 
        now.strftime("%H:%M:%S"), 
        ip
    ])
    wb.save(EXCEL_FILE)
    print(f"📊 امتیاز در اکسل ثبت شد: {name} - {score}")

# ========== مسیرهای اصلی ==========
@app.route('/')
def home():
    return send_file('index.html')

@app.route('/<path:filename>.html')
def html_pages(filename):
    return send_file(f'{filename}.html')

@app.route('/<path:filename>.js')
def js_files(filename):
    return send_file(f'{filename}.js')

@app.route('/<path:filename>')
def all_files(filename):
    if os.path.exists(filename):
        return send_file(filename)
    return "فایل پیدا نشد", 404

# ========== دریافت و ذخیره امتیاز ==========
@app.route('/submit-score', methods=['POST'])
def submit_score():
    try:
        data = request.get_json()
        player_name = data.get('name', 'ناشناس')
        score = data.get('score', 0)
        stage = data.get('stage', 'unknown')
        
        # ذخیره در JSON
        with open(SCORES_FILE, "r", encoding="utf-8") as f:
            scores = json.load(f)
        
        scores.append({
            "name": player_name,
            "score": score,
            "stage": stage,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "ip": request.remote_addr
        })
        
        with open(SCORES_FILE, "w", encoding="utf-8") as f:
            json.dump(scores, f, indent=2, ensure_ascii=False)
        
        # ذخیره در اکسل
        add_to_excel(player_name, score, stage, request.remote_addr)
        
        print(f"✅ {player_name} | امتیاز: {score} | {stage}")
        return jsonify({"status": "success"})
        
    except Exception as e:
        print(f"❌ خطا: {e}")
        return jsonify({"status": "error"}), 500
def calculate_user_totals(scores):
    """محاسبه مجموع امتیازات هر کاربر"""
    user_totals = {}
    for s in scores:
        name = s.get('name', 'ناشناس')
        score = s.get('score', 0)
        if name not in user_totals:
            user_totals[name] = 0
        user_totals[name] += score
    return user_totals
# ========== صفحه نمایش امتیازها با امکان حذف ==========
@app.route('/scores')
def view_scores():
    with open(SCORES_FILE, "r", encoding="utf-8") as f:
        scores = json.load(f)
    
    # محاسبه جمع امتیازات هر فصل
    stage1_total = sum(s.get('score', 0) for s in scores if s.get('stage', '').startswith('stage1'))
    stage2_total = sum(s.get('score', 0) for s in scores if s.get('stage', '').startswith('stage2'))
    stage3_total = sum(s.get('score', 0) for s in scores if s.get('stage', '').startswith('stage3'))
    
    # محاسبه جمع امتیازات هر کاربر
    user_totals = calculate_user_totals(scores)
    # مرتب‌سازی کاربران بر اساس امتیاز نزولی
    sorted_users = sorted(user_totals.items(), key=lambda x: x[1], reverse=True)
    
    html = '''
    <!DOCTYPE html>
    <html dir="rtl">
    <head>
        <meta charset="UTF-8">
        <title>امتیازها - داشبورد مدیریت</title>
        <style>
            *{ box-sizing: border-box; margin: 0; padding: 0; }
            body{
                font-family: 'Tahoma', sans-serif;
                background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
                color: #fff;
                padding: 20px;
                min-height: 100vh;
            }
            .container{ max-width: 1400px; margin: 0 auto; }
            h1{ text-align: center; margin-bottom: 25px; color: #b8ff6a; }
            
            /* کارت‌های آماری */
            .stats{
                display: flex;
                gap: 20px;
                justify-content: center;
                margin-bottom: 30px;
                flex-wrap: wrap;
            }
            .stat-card{
                background: rgba(255,255,255,0.1);
                border-radius: 16px;
                padding: 20px 30px;
                text-align: center;
                backdrop-filter: blur(10px);
                min-width: 150px;
                border: 1px solid rgba(255,255,255,0.2);
            }
            .stat-card.stage1{ border-top: 4px solid #4caf50; }
            .stat-card.stage2{ border-top: 4px solid #2196f3; }
            .stat-card.stage3{ border-top: 4px solid #ff9800; }
            .stat-card.total{ border-top: 4px solid #b8ff6a; background: rgba(184,255,106,0.1); }
            .stat-number{ font-size: 32px; font-weight: bold; margin: 10px 0; }
            .stat-label{ font-size: 14px; opacity: 0.8; }
            .stat-card.stage1 .stat-number{ color: #4caf50; }
            .stat-card.stage2 .stat-number{ color: #2196f3; }
            .stat-card.stage3 .stat-number{ color: #ff9800; }
            .stat-card.total .stat-number{ color: #b8ff6a; }
            
            /* جدول کاربران (رتبه‌بندی) */
            .ranking-section {
                background: rgba(0,0,0,0.4);
                border-radius: 16px;
                padding: 20px;
                margin-bottom: 30px;
            }
            .ranking-title {
                font-size: 20px;
                font-weight: bold;
                margin-bottom: 15px;
                color: #b8ff6a;
                text-align: center;
            }
            .ranking-table {
                width: 100%;
                border-collapse: collapse;
            }
            .ranking-table th, .ranking-table td {
                padding: 12px;
                text-align: center;
                border-bottom: 1px solid rgba(255,255,255,0.1);
            }
            .ranking-table th {
                background: rgba(0,0,0,0.5);
                color: #b8ff6a;
            }
            .rank-1 { background: rgba(255,215,0,0.15); }
            .rank-2 { background: rgba(192,192,192,0.1); }
            .rank-3 { background: rgba(205,127,50,0.1); }
            
            /* جدول جزئیات */
            .table-wrapper{ overflow-x: auto; border-radius: 16px; background: rgba(0,0,0,0.3); }
            table{
                width: 100%;
                border-collapse: collapse;
            }
            th, td{
                padding: 12px 10px;
                text-align: center;
                border-bottom: 1px solid rgba(255,255,255,0.1);
            }
            th{
                background: rgba(0,0,0,0.5);
                color: #b8ff6a;
                font-weight: bold;
            }
            tr:hover{ background: rgba(255,255,255,0.05); }
            
            .btn-group{
                display: flex;
                gap: 15px;
                justify-content: center;
                margin-bottom: 25px;
                flex-wrap: wrap;
            }
            .btn{
                padding: 10px 25px;
                border: none;
                border-radius: 999px;
                cursor: pointer;
                font-size: 14px;
                font-weight: bold;
                transition: all 0.2s;
            }
            .btn-excel{ background: #1e7e34; color: white; }
            .btn-excel:hover{ background: #155d2a; transform: scale(1.02); }
            .btn-refresh{ background: #0f3460; color: white; }
            .btn-refresh:hover{ background: #1a4a8a; transform: scale(1.02); }
            .btn-delete-all{ background: #dc2626; color: white; }
            .btn-delete-all:hover{ background: #b91c1c; transform: scale(1.02); }
            
            .delete-row{
                background: #dc2626;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 5px 12px;
                cursor: pointer;
                font-size: 12px;
            }
            .delete-row:hover{ background: #b91c1c; }
            
            .footer{ text-align: center; margin-top: 30px; font-size: 12px; opacity: 0.6; }
            @media (max-width: 700px) { th, td { font-size: 11px; padding: 6px; } }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>📊 داشبورد مدیریت امتیازها</h1>
            
            <div class="stats">
                <div class="stat-card stage1">
                    <div class="stat-label">🌱 فصل اول</div>
                    <div class="stat-number">''' + str(stage1_total) + '''</div>
                </div>
                <div class="stat-card stage2">
                    <div class="stat-label">🌿 فصل دوم</div>
                    <div class="stat-number">''' + str(stage2_total) + '''</div>
                </div>
                <div class="stat-card stage3">
                    <div class="stat-label">🍃 فصل سوم</div>
                    <div class="stat-number">''' + str(stage3_total) + '''</div>
                </div>
                <div class="stat-card total">
                    <div class="stat-label">🏆 جمع کل امتیازات</div>
                    <div class="stat-number">''' + str(stage1_total + stage2_total + stage3_total) + '''</div>
                </div>
            </div>
            
            <!-- جدول رتبه‌بندی کاربران -->
            <div class="ranking-section">
                <div class="ranking-title">🏅 رتبه‌بندی بازیکنان بر اساس مجموع امتیازات 🏅</div>
                <table class="ranking-table">
                    <thead>
                        <tr><th>رتبه</th><th>نام بازیکن</th><th>مجموع امتیازات</th><th>⭐</th></tr>
                    </thead>
                    <tbody>
    '''
    
    for i, (name, total) in enumerate(sorted_users, 1):
        rank_class = ""
        if i == 1:
            rank_class = "rank-1"
        elif i == 2:
            rank_class = "rank-2"
        elif i == 3:
            rank_class = "rank-3"
        
        # تبدیل امتیاز به ستاره (هر 20 امتیاز یک ستاره)
        stars_count = min(10, total // 20)
        stars_display = "⭐" * stars_count + "☆" * (10 - stars_count)
        
        html += f'''
        <tr class="{rank_class}">
            <td><b>{i}</b> {("🥇" if i==1 else "🥈" if i==2 else "🥉" if i==3 else "")}</td>
            <td><b>{name}</b></td>
            <td style="color:#b8ff6a; font-size:18px;">{total}</td>
            <td>{stars_display}</td>
        </tr>
        '''
    
    html += '''
                    </tbody>
                </table>
            </div>
            
            <div class="btn-group">
                <button class="btn btn-excel" onclick="exportToExcel()">📎 خروجی اکسل (CSV)</button>
                <button class="btn btn-excel" onclick="downloadExcelFile()">📊 دانلود فایل اکسل اصلی</button>
                <button class="btn btn-refresh" onclick="location.reload()">🔄 بروزرسانی</button>
                <button class="btn btn-delete-all" onclick="deleteAllScores()">🗑️ حذف همه امتیازها</button>
            </div>
            
            <div class="table-wrapper">
                <table id="scoresTable">
                    <thead>
                        <tr><th>#</th><th>نام</th><th>امتیاز</th><th>مرحله</th><th>زمان</th><th>IP</th><th>عملیات</th></tr>
                    </thead>
                    <tbody>
    '''
    
    for i, s in enumerate(reversed(scores), 1):
        html += f'''
            <tr data-id="{scores.index(s)}">
                <td>{i}</td>
                <td>{s['name']}</td>
                <td><b>{s['score']}</b></td>
                <td>{s['stage']}</td>
                <td>{s['timestamp']}</td>
                <td><small>{s.get('ip', '-')}</small></td>
                <td><button class="delete-row" onclick="deleteRow({scores.index(s)})">🗑️ حذف</button></td>
            </tr>
        '''
    
    html += '''
                    </tbody>
                </table>
            </div>
            <div class="footer">تعداد کل امتیازها: ''' + str(len(scores)) + '''</div>
        </div>
        
        <script>
            async function deleteRow(index) {
                if(confirm('آیا از حذف این امتیاز مطمئن هستید؟')) {
                    const response = await fetch('/delete-score', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ index: index })
                    });
                    const result = await response.json();
                    if(result.status === 'success') location.reload();
                    else alert('خطا در حذف امتیاز');
                }
            }
            
            async function deleteAllScores() {
                if(confirm('⚠️ هشدار! آیا از حذف همه امتیازها مطمئن هستید؟')) {
                    const response = await fetch('/delete-all-scores', { method: 'POST' });
                    const result = await response.json();
                    if(result.status === 'success') location.reload();
                    else alert('خطا در حذف امتیازها');
                }
            }
            
            function exportToExcel() {
                let rows = document.querySelectorAll("#scoresTable tr");
                let csvData = [["ردیف", "نام بازیکن", "امتیاز", "مرحله", "زمان", "IP"]];
                for (let i = 1; i < rows.length; i++) {
                    let row = rows[i];
                    let cols = row.querySelectorAll("td");
                    if(cols.length > 0) {
                        let rowData = [];
                        for (let j = 0; j < cols.length - 1; j++) {
                            rowData.push(cols[j].innerText.replace(/,/g, "،"));
                        }
                        csvData.push(rowData);
                    }
                }
                let blob = new Blob(["\\uFEFF" + csvData.map(row => row.join(",")).join("\\n")], 
                                    { type: "text/csv;charset=utf-8;" });
                let link = document.createElement("a");
                let url = URL.createObjectURL(blob);
                link.href = url;
                link.setAttribute("download", "scores.csv");
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                URL.revokeObjectURL(url);
            }
            
            function downloadExcelFile() {
                window.location.href = "/download-excel";
            }
        </script>
    </body>
    </html>
    '''
    return html
# ========== حذف یک امتیاز ==========
@app.route('/delete-score', methods=['POST'])
def delete_score():
    try:
        data = request.get_json()
        index = data.get('index')
        
        with open(SCORES_FILE, "r", encoding="utf-8") as f:
            scores = json.load(f)
        
        if 0 <= index < len(scores):
            deleted = scores.pop(index)
            
            with open(SCORES_FILE, "w", encoding="utf-8") as f:
                json.dump(scores, f, indent=2, ensure_ascii=False)
            
            # بازسازی فایل اکسل
            wb = Workbook()
            ws = wb.active
            ws.append(['ردیف', 'نام بازیکن', 'امتیاز', 'مرحله', 'تاریخ', 'ساعت', 'IP'])
            for i, s in enumerate(scores, 1):
                ws.append([i, s['name'], s['score'], s['stage'], 
                          s['timestamp'].split()[0] if ' ' in s['timestamp'] else s['timestamp'],
                          s['timestamp'].split()[1] if ' ' in s['timestamp'] else '',
                          s.get('ip', '')])
            wb.save(EXCEL_FILE)
            
            print(f"🗑️ امتیاز {deleted['name']} حذف شد")
            return jsonify({"status": "success"})
        
        return jsonify({"status": "error", "message": "index not found"}), 400
        
    except Exception as e:
        print(f"❌ خطا: {e}")
        return jsonify({"status": "error"}), 500

# ========== حذف همه امتیازها ==========
@app.route('/delete-all-scores', methods=['POST'])
def delete_all_scores():
    try:
        # پاک کردن فایل JSON
        with open(SCORES_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)
        
        # بازسازی فایل اکسل
        wb = Workbook()
        ws = wb.active
        ws.append(['ردیف', 'نام بازیکن', 'امتیاز', 'مرحله', 'تاریخ', 'ساعت', 'IP'])
        wb.save(EXCEL_FILE)
        
        print("🗑️ همه امتیازها حذف شدند")
        return jsonify({"status": "success"})
        
    except Exception as e:
        print(f"❌ خطا: {e}")
        return jsonify({"status": "error"}), 500

# ========== دانلود فایل اکسل ==========
@app.route('/download-excel')
def download_excel():
    return send_file(EXCEL_FILE, as_attachment=True, download_name='scores.xlsx')
@app.route('/submit-score-v2', methods=['POST'])
def submit_score_v2():
    try:
        data = request.get_json()
        
        # پشتیبانی از فرمت‌های مختلف
        name = data.get('name') or data.get('playerName') or 'ناشناس'
        score = data.get('score') or data.get('points') or data.get('value') or 0
        stage = data.get('stage') or data.get('level') or 'unknown'
        
        # اگر score داخل object بود
        if isinstance(score, dict):
            score = score.get('score', 0)
        
        # ذخیره در JSON
        with open(SCORES_FILE, "r", encoding="utf-8") as f:
            scores = json.load(f)
        
        scores.append({
            "name": name,
            "score": int(score),
            "stage": stage,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "ip": request.remote_addr
        })
        
        with open(SCORES_FILE, "w", encoding="utf-8") as f:
            json.dump(scores, f, indent=2, ensure_ascii=False)
        
        # ذخیره در اکسل
        from openpyxl import load_workbook
        if os.path.exists(EXCEL_FILE):
            wb = load_workbook(EXCEL_FILE)
            ws = wb.active
            row_num = ws.max_row
            ws.append([row_num, name, int(score), stage, datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%H:%M:%S"), request.remote_addr])
            wb.save(EXCEL_FILE)
        
        print(f"✅ V2 - {name} | امتیاز: {score} | {stage}")
        return jsonify({"status": "success"})
        
    except Exception as e:
        print(f"❌ خطا در V2: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500
if __name__ == '__main__':
    print("=" * 50)
    print("🎮 سرور امتیاز بازی راه‌اندازی شد!")
    print(f"📊 داشبورد: http://localhost:5000/scores")
    print(f"📤 آدرس ارسال امتیاز: http://localhost:5000/submit-score")
    print("🗑️ قابلیت حذف امتیازها به صورت تکی و گروهی فعال است")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=False)