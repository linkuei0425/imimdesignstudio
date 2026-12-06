from playwright.sync_api import sync_playwright
import re
import json
import time
from datetime import datetime
import requests

# 你的專屬 Apps Script 網址
GAS_URL = "https://script.google.com/macros/s/AKfycbzRuT0k-SgxgwStiMiFKtOeD5r1-4m5L1CJ2W1fFbrjtH0NsIft-2Zd_U9tUL66VPV8PA/exec"

def fetch_page_data(page_num, page_obj):
    """擷取單一頁面的 BINGO 開獎資料"""
    url = f"https://www.pilio.idv.tw/bingo/list.asp?indexpage={page_num}"
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 正在擷取第 {page_num} 頁資料...")
    
    try:
        page_obj.goto(url, wait_until="domcontentloaded", timeout=30000)
        page_obj.wait_for_timeout(1000)
        text_content = page_obj.inner_text("body")
        
        # 尋找所有 9 位數期別
        period_matches = re.finditer(r"期別:\s*(\d{9})", text_content)
        
        results = []
        matches_list = list(period_matches)
        
        for i, match in enumerate(matches_list):
            period = match.group(1)
            start_idx = match.end()
            
            end_idx = matches_list[i+1].start() if i + 1 < len(matches_list) else start_idx + 200
            search_area = text_content[start_idx:end_idx]
            
            all_nums = re.findall(r'\b\d{1,2}\b', search_area)
            valid_nums = [str(n).zfill(2) for n in all_nums if len(n) <= 2][:20]
            
            if len(valid_nums) == 20:
                valid_nums.sort(key=int)
                numbers_str = ", ".join(valid_nums)
                results.append([period, numbers_str])
        
        print(f"✅ 第 {page_num} 頁成功擷取 {len(results)} 期資料。")
        return results
        
    except Exception as e:
        print(f"❌ 擷取第 {page_num} 頁時發生錯誤:", e)
        return []

def update_to_sheet(data):
    """將單筆資料寫入 Google 試算表（具備防重複檢查）"""
    payload = json.dumps(data)
    try:
        response = requests.post(GAS_URL, data=payload, headers={'Content-Type': 'application/json'}, timeout=15)
        res_text = response.text.strip()
        
        if res_text == "Success":
            return "Success"
        elif res_text == "Duplicate":
            return "Duplicate"
        else:
            print(f"   [Google 回傳訊息]: {res_text}")
            return "Error"
    except Exception as e:
        print(f"   [連線例外錯誤]: {e}")
        return "Error"

def main():
    all_data = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page_obj = browser.new_page()
        
        # 🚀 只抓取第 1 頁（最新的一頁）
        page_data = fetch_page_data(1, page_obj)
        all_data.extend(page_data)
            
        browser.close()
    
    if not all_data:
        print("❌ 未能擷取到任何資料。")
        return
        
    # 取出最近的 20 期
    all_data = all_data[:20]
    
    # 試算表通常希望由舊排到新寫入，所以我們反轉陣列
    all_data.reverse()
    
    print(f"\n總共準備檢查最近的 {len(all_data)} 期資料。")
    print("開始依序寫入 Google 試算表 (自動過濾重複期數)...\n")
    
    success_count = 0
    skip_count = 0
    
    for idx, data in enumerate(all_data, 1):
        period = data[0]
        status = update_to_sheet(data)
        
        if status == "Success":
            print(f"[{idx}/{len(all_data)}] 期數 {period} 寫入成功。")
            success_count += 1
        elif status == "Duplicate":
            print(f"[{idx}/{len(all_data)}] ⏭️ 期數 {period} 已經存在於試算表中，自動略過。")
            skip_count += 1
        else:
            print(f"[{idx}/{len(all_data)}] ⚠️ 期數 {period} 寫入失敗，正在重試...")
            time.sleep(2)
            status_retry = update_to_sheet(data)
            if status_retry == "Success":
                print(f"[{idx}/{len(all_data)}] 🔄 期數 {period} 重試寫入成功！")
                success_count += 1
            elif status_retry == "Duplicate":
                print(f"[{idx}/{len(all_data)}] ⏭️ 期數 {period} 已存在，自動略過。")
                skip_count += 1
            else:
                print(f"[{idx}/{len(all_data)}] ❌ 期數 {period} 重試依然失敗。")
                
        # ⏱️ 每筆之間保留 1 秒緩衝
        time.sleep(1)
            
    print(f"\n🎉 作業完成！成功寫入 {success_count} 期，略過重複 {skip_count} 期。")
    print("現在你可以回到前端預測大師網頁，點擊「雲端同步」載入最新資料了！")

if __name__ == "__main__":
    main()