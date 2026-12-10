# YoLab AOI 交接
2026-12-10 · Codex 實作，Claude Code 獨立驗收。
## 開工確認
已讀共用工作指引、工單專案 README、交接慣例與 AOI 驗收提示詞。目標路徑原先不存在，已用 main 建立本機 repo。Git 作者設定符合 GitHub noreply。Python 3.12 venv 實測可匯入 NumPy 2.2.6 與 OpenCV 4.12.0 headless。

## M1 核心交接 · 2026-12-10

實作提交 `128a7d5`，交接版本以本機標籤 `m1-review-1` 定位。兩種工件共用生成、對位與分類流程，兩款產品各自從 TOML 讀取門檻。每張判定回傳原圖框、面積、長寬比和耗時，核心另回傳差異強度圖。產生器輸出的類別只在評估端用作真值。MIT 與 README 商標隨核心先交付。

### 原始工作目錄實測
- 依 README 使用 venv；`python -m pytest -q` 輸出 `13 passed in 13.86s`。含兩次獨立產生的 419 份檔案逐一比對 SHA-256；另以不同於預設資料集的種子檢查正常件誤判比例、瑕疵類別及框與真值遮罩重疊。
- `python -m aoi.generate` 輸出 `seed=4218 images=416`。`python -m aoi.evaluate` 在測試集得到 TN 48、FP 0、FN 0、TP 144。依刮痕、凹點／異物、缺角順序，分類正確張數為 47、48、48（各 48 張）。中位數 2.653 ms，P95 2.941 ms。完整輸出見 metrics.md。

### 從乾淨 clone 重跑
用 `git clone --no-local` 取得實作提交，在 D 槽新副本依 README 由零建 venv、安裝 requirements.txt，逐行執行生成、單張、pytest、評估。Windows／Python 3.12.0，全部退出 0。
- 生成器同樣輸出 416 張。單張 scratch-000 回傳 NG、scratch，框 [65, 96, 21, 5]、面積 59 px、長寬比 5.45。
- `python -m pytest` 輸出 `13 passed in 13.21s`。
- 重新產生的報告與版本庫比對只有時間一行不同，中位數 2.668 ms，P95 2.956 ms。

### 已知限制與下一步
合成零件局限在固定尺度、視角、背景與小幅平移。單張弱刮痕雖報 NG，未正確標為刮痕。真實工件與光源未驗證。請 Claude Code 驗收本機標籤，依驗收報告待修項目另打修訂標籤。網頁、批次、一鍵啟動、產線版連結、截圖與雙平台 CI 留在 M2；遠端 CI 未驗證。

## M1 初驗待修回覆 · 2026-12-10

本輪對應初驗報告的四項待修。交付標籤為 m1-review-2，等待獨立複驗。

1. 移除 repo 的 user.name、user.email 覆寫，作者及提交者改用全域身分。原始兩筆提交重新建立；舊實作 128a7d5 對應 2f18445，初驗報告的 a006845 對應 10fc847。m1-review-1 已指向更正身分後的 10fc847，Git tree 與初驗完全相同。上節短 SHA 為改寫前的歷史紀錄。發布檢查以 git log --all 檢查每筆提交的作者與提交者均與全域 noreply 完全相同。
2. 正常件加入細線或小點，NG 刮痕與凹點的對比範圍由 30–86 擴至 18–86。缺角仍呈現材料缺失。產品設定與檢測器沿用初驗版。預設 seed 4218，TN 48、FP 0、FN 14、TP 130；額外 seed 19，TN 48、FP 0、FN 5、TP 139。README 已同步預設資料的結果。
3. 產生器另外輸出 312 張與原圖同座標的 NG 遮罩。評估以同類別單一框涵蓋至少一半真值像素、框面積最多為真值的 12 倍判為命中。刮痕、凹點／異物、缺角分別 37、39、48 張命中，各 48 張。測試覆蓋錯位、錯類別、涵蓋不足、剛好 50% 與過大框。混入難例時舊有十張軸套刮痕定位測試命中 7 張，原門檻為 8 張；定位回歸案例保留原對比範圍及原門檻，另以相同凹點核對高低對比判定。完整評估包含所有難例。
4. metrics 寫檔指定 LF。乾淨 clone 逐位元組檢查無 CR，除耗時外，重生報告與提交內容一致。

### 重跑結果

依 README 在 Windows 乾淨 clone 建立 venv、安裝鎖定依賴、執行生成、單張檢測、pytest 與評估。生成命令輸出 seed=4218 images=416，單張範例判為 NG、scratch，框 [65, 96, 21, 5]。原目錄 20 passed in 15.11s，乾淨 clone 20 passed in 16.22s，含兩次生成的 731 個檔案雜湊一致。原目錄推論中位數 2.719 ms、P95 3.674 ms；乾淨 clone 中位數 2.586 ms、P95 3.040 ms。換 seed 可用 README 的 --root、--seed 與 --output 選項重跑。

真實產線和遠端 CI 未驗證。M2 待 M1 通過後開始。

## M2 Demo 交付 · 2026-12-10

M1 複驗通過，待修項目為無。M2 交付標籤為 m2-demo，等待 Claude Code 獨立驗收。

- 單張檢測可切換墊圈與軸套、選範例、上傳 PNG 或 JPEG。畫面並列原圖定位框與差異熱點，框號對應種類、像素面積、座標及尺寸。上傳採串流檔案內容，限制 5 MiB 並核對實際圖片格式與 256 × 256 尺寸。
- 批次從預設測試集依兩個產品、四個真值種類、每類三個固定索引取 24 張，逐張呼叫 M1 檢測器。系統判定與真值分列，漏判附弱瑕疵說明。
- 一鍵腳本建立或沿用 venv、依鎖定版本安裝、生成 data/demo，執行 python -m uvicorn 並綁本機迴送位址。第一次乾淨副本測試發現原啟動方式停在開始監聽前，已將終端輸入與伺服器分到不同程序，以下紀錄來自修正後的新副本。
- README 第一屏引用完整測試集報告及兩張實拍畫面。docs/screenshots 共三張桌面截圖，包含墊圈 NG、軸套上傳 OK 和批次結果。產線版採同一 GitHub 擁有者下的相對連結，已核對目標 repo 網頁可讀。MIT 授權及原始商標沿用 M1。

### 本機測試與統計

Windows、Python 3.12.0。以下命令使用展示 venv 的 Python。
- 原工作目錄執行 `python -m pytest`，25 passed in 16.80s。含可解碼的 JPEG 正常件、PNG 瑕疵件、偽裝成 PNG 的不支援格式、超過 5 MiB、批次良率及漏判標記。
- 執行 `python -m aoi.generate --root data/demo` 輸出 seed=4218 images=416。`python -m aoi.evaluate --root data/demo --output data/demo/metrics.md` 得 TN 48、FP 0、FN 14、TP 130。刮痕、凹點／異物、缺角的定位與分類同時命中 37、39、48 張（各 48 張）。單張中位數 2.585 ms、P95 3.028 ms。
- 乾淨副本重跑 pytest 為 25 passed in 53.19s。評估輸出至 data/m2-metrics.md，與 docs/metrics.md 逐行核對，僅時間不同，中位數 2.715 ms、P95 3.045 ms。

### 乾淨 clone 與瀏覽器操作

以 git clone --no-local 建立全新副本，確認工作樹乾淨且尚無 venv，實跑 `python scripts/demo.py`。腳本安裝鎖版依賴、生成 416 張影像，啟動後 API 與首頁可讀。

1. 隔離 Chrome 實際操作單張頁，墊圈刮痕判 NG、軸套正常範例與上傳的軸套正常件均判 OK。用檔案選擇器上傳不支援格式及超限檔案，分別看到包含「PNG 或 JPEG」及「超過 5 MiB」的中文訊息。
2. 點「執行批次檢測」得到 24 張縮圖、8 張 OK、16 筆 NG、判定良率 33.3%。其中 2 張真值為 NG 卻判為 OK，均顯示漏判。固定展示子集的比例與完整測試集的 NG 偵出率分開呈現。
3. 實測 1280、1024、375 px，單張與批次結果頁均無橫向溢位。商標連回首頁、YoLab 計算字色為黑色、favicon 使用原 PNG。未觀察到非預期瀏覽器錯誤。
4. 按 Enter 後程序退出 0 且埠已釋放。沿用 venv 再啟動，送出 Ctrl+C 後 Uvicorn 記錄 Application shutdown complete，終端回傳中斷狀態 1，埠已釋放。

### 限制與延後項目

Windows／Ubuntu 的 GitHub Actions 已配置 pytest、生成資料及輸出評估至 runner 暫存目錄。**僅 CI，未驗證**。真實產線影像仍須另行調校。選配工單串接延後，詳見 PLAN.md。

## M2 驗收待修回覆

2026-12-10，以 m2-demo 為基準，五項修訂交付於 m2-review-2，待 Claude Code 複驗。

1. **錯圖拒收**。重現原版全灰圖判 OK、錯產品判 NG。兩產品互換樣板時相位相關回應約 0.164，全灰約 0.00014；預設測試集同產品最低約 0.599。核心先檢查對位回應至少 0.35，校正前再要求工件與背景亮度差為對位樣板的 0.5–2 倍。任一不符即中止判定。API 回歸案例涵蓋灰、黑、白、固定亂數雜訊及墊圈誤傳軸套，五種皆回 422 與指定中文訊息。乾淨副本以 Chrome 上傳全灰 PNG，頁面顯示「影像和所選產品樣板不符，請確認產品與取像位置。」且清除原判定。
2. **批次摘要**。API 從逐張判定及真值計算相符數與樣本組成。API 測試與瀏覽器均確認第一項為判定與真值相符 22／24，接著為正常件 6、瑕疵件 18，再列已知漏判 2 與判定良率 33.3%。良率旁有刻意多放瑕疵件及產線解讀說明。已同步重拍 batch.png。
3. **啟動暖機**。FastAPI 啟動時載入兩款產品樣板，各執行一次 inspect 後才開始服務。乾淨副本啟動後首次載入首頁，墊圈刮痕判 NG，顯示 4.08 ms；ring-ng.png 為該次實拍。耗時仍隨機器負載浮動。
4. **手機提示**。恢復上傳提示的換行。375 px 寬 Chrome 實際檢查可見文字中尺寸與檔案上限間有換行，單張頁與含結果的批次頁均無水平溢位。
5. **埠與就緒訊息**。啟動器先檢查迴送位址 8765 是否可綁定，成功後才準備環境，並等本次 Uvicorn 確認開始監聽後才印出開啟網址。乾淨 clone 先以測試 socket 佔用同一埠，實跑 `python scripts/demo.py` 得中文佔用提示、非零退出，無網址且尚無 venv。釋放測試 socket 後再執行同一指令，成功建立環境、生成影像並啟動。日誌順序為應用啟動完成、Uvicorn 開始監聽、印出開啟網址。完成瀏覽器操作後按 Enter，程序退出 0，埠已釋放。

**重跑結果**。專案 venv 執行 `python -m pytest` 得 30 passed in 18.60s。`python -m aoi.evaluate --root data/demo --output data/r2-metrics.md` 完成全部 192 張，TN 48、FP 0、FN 14、TP 130；三類定位與分類命中 37、39、48（各 48 張）。中位數 2.322 ms，P95 2.713 ms。逐行比對 docs/metrics.md，僅耗時不同，README 引用數字仍一致。遠端 Windows／Ubuntu 為僅 CI，未驗證。

## M2 複驗小修

2026-12-10，m2-review-2 已通過複驗。依複驗報告待修第 1 項，熱點圖在初始畫面與每次檢測開始時隱藏，僅在本次請求的疊圖成功解碼後顯示。錯誤時保留中文訊息。

隔離 Chrome 實測上傳 256 × 256 全灰 PNG。等待回應期間熱點圖已隱藏，收到 422 後顯示樣板不符訊息；熱點圖的計算樣式為 display: none，沒有顯示框、破圖圖示或替代文字。點選內建「刮痕」後，錯誤訊息消失，熱點圖重新顯示且解碼尺寸為 256 × 256，瀏覽器未回報 JavaScript 錯誤。專案 venv 執行 `python -m pytest` 得 `30 passed in 19.36s`。公開前版本標籤為 m2-final，遠端 CI 僅 CI，未驗證。

## 推送後 CI 修正

首次公開版本的 CI run 48504424994 在 Ubuntu 通過，Windows 在列印評估報告時因 cp1252 無法編碼中文字而退出 1。本機以 cp1252 管線在舊版重現 UnicodeEncodeError。評估報告檔原本即使用 UTF-8。

- aoi.evaluate、aoi.detect 與 scripts/demo.py 在指令進入點將 stdout 及 stderr 設為 UTF-8。啟動器收集 Uvicorn 子程序日誌時，寫入端與讀取端同用 UTF-8。aoi.generate 的正常輸出只有 ASCII 的 seed 與張數。
- 新增子行程回歸測試，使用暫存資料與 PYTHONIOENCODING=cp1252 執行完整評估指令，核對結束碼、UTF-8 中文標題及 stdout 與檔案的逐行內容。actions/checkout 和 actions/setup-python 均升至 v6，官方 action.yml 宣告使用 node24。
- 本機 Windows 執行 python -m pytest，結果為 31 passed in 24.69s。另設 PYTHONIOENCODING=cp1252，以管線執行 python -m aoi.evaluate --output data/ci-check.md，退出 0；輸出「合成影像測試集評估」，192 張中 NG 偵出 130/144、OK 誤判 0/48，中位數 2.903 ms、P95 4.020 ms。已核對中文輸出與報告一致，並測過同一編碼下的單張 NG JSON 和啟動器中文埠佔用提示。
- 修訂標籤為 m2-ci-fix。新版本 Windows／Ubuntu 的遠端 CI 結果待 Claude Code 獨立確認。

## 專案狀態 · 2026-12-10

M1 核心與 M2 Demo 均已通過 Claude Code 驗收，待修項目已全數結案。前文「僅 CI，未驗證」記錄的是各次交接當時的狀態，最終 CI 結論以本段為準。

Claude Code 已確認提交 `910d325` 的兩次 GitHub Actions 執行皆成功：main 的 run 48505156199，以及 m2-ci-fix 的 run 48505155388。兩次執行的 Windows 與 Ubuntu job 均完成依賴安裝、pytest、資料生成及評估；四個 check run 的 annotations 均為 0。

已發布標籤：`m1-review-1`、`m1-review-2`、`m2-demo`、`m2-review-2`、`m2-final`、`m2-ci-fix`。

延後項目為「送到工單系統」串接，以及使用客戶真實產線影像調校樣板與判定門檻。
