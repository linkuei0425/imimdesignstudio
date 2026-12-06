import requests
import json

# 這是你專屬的完整 Apps Script 網址
GAS_URL = "https://script.google.com/macros/s/AKfycbzRuT0k-SgxgwStiMiFKtOeD5r1-4m5L1CJ2W1fFbrjtH0NsIft-2Zd_U9tUL66VPV8PA/exec"

# 模擬一筆 BINGO 測試資料 [期數, 20個號碼字串]
test_data = ["999999999", "01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20"]

print("發送測試資料中...")
payload = json.dumps(test_data)
response = requests.post(GAS_URL, data=payload, headers={'Content-Type': 'application/json'})

# 檢查回傳結果
if response.text == "Success":
    print("✅ 測試成功！請去 Google 試算表的「歷史紀錄」頁籤最下方，檢查是否多了一筆期數為 999999999 的資料。")
else:
    print("❌ 寫入失敗，錯誤訊息：", response.text)