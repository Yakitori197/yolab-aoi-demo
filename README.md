<img src="static/yolab-logo.png" width="64" height="64" alt="YoLab">

# YoLab AOI 瑕疵檢測

不用買設備，也能先看金屬墊圈與軸套怎麼被判為 OK 或 NG。M1 提供可在本機重跑的命令列檢測核心，網頁展示排在 M2。

**合成影像測試集**共 192 張。NG 偵出 130/144（90.28%），正常件誤判 0/48。漏判的 14 張為刮痕與凹點／異物各 7 張。刮痕中有 37/48 張同時符合分類與定位標準。完整混淆矩陣、分類結果、CPU 與耗時見[實測報告](docs/metrics.md)。

可依需求客製產品與瑕疵種類、判定規則與門檻、相機與光源規劃，以及工單／MES 串接。合成資料的結果無法代表真實產線良率。導入時須以客戶實拍影像確認取像條件、建立樣板，每個產品調一次參數。

## 重跑 M1（Python 3.12、Windows PowerShell）

在 repo 根目錄執行下列指令。首次安裝需要網路。

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m aoi.generate
.venv/Scripts/python.exe -m aoi.detect RING-042 data/test/RING-042/scratch-000.png
.venv/Scripts/python.exe -m pytest
.venv/Scripts/python.exe -m aoi.evaluate
```

產生器預設 seed 4218，輸出 128 張 train、96 張 validation、192 張 test，以及兩張理想工件樣板、NG 真值遮罩與 CSV 清單，全部留在被 Git 忽略的 `data/`。要試其他批次可用 `python -m aoi.generate --seed 19 --root data/extra`，檢測與評估亦接受 `--root`。評估預設重寫 `docs/metrics.md`，可加 `--output data/metrics.md` 保留原報告。

正常件含允收的小點或細線。刮痕及凹點的對比涵蓋接近檢測門檻的情況，弱瑕疵可能漏判。評估使用 NG 遮罩核對瑕疵框位置，單張檢測只讀樣板與待測影像。舊版資料請重新產生。

檢測器對 256 × 256 灰階影像做平移對位、亮度校正、像素差異、形態學開運算及連通區塊分析。每筆瑕疵的 box 為原圖左上 x、y、寬、高（像素）。`config/products.toml` 依料號設定差異門檻、最小面積、形態學核尺寸、刮痕長寬比及缺角的邊緣距離。支援與樣板姿態一致的小幅平移，實拍的角度、尺度與光源需重新校正。

## English

This hardware-free AOI demo inspects synthetic washers and bushings using NumPy and OpenCV. Run the commands above to generate the images, inspect one part and reproduce the held-out evaluation. Production deployment requires calibration with real images.

原始碼採 [MIT 授權](LICENSE)。里程碑與驗證紀錄見[交接文件](docs/AI_HANDOFF.md)。
