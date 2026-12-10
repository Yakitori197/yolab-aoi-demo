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
