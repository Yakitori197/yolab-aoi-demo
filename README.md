<img src="static/yolab-logo.png" width="64" height="64" alt="YoLab">

# YoLab AOI 瑕疵檢測

不用買設備，選一張金屬墊圈或軸套的影像，就能看見 AOI 如何判定 OK／NG、圈出瑕疵並顯示差異熱點。

| 單張檢測 · 看刮痕的位置與熱點 | 批次檢測 · 核對良率、NG 與漏判 |
| --- | --- |
| [![墊圈刮痕](docs/screenshots/ring-ng.png)](docs/screenshots/ring-ng.png) | [![批次檢測結果](docs/screenshots/batch.png)](docs/screenshots/batch.png) |

**合成影像測試集**共 192 張。NG 偵出 130/144（90.28%），正常件誤判 0/48。14 張漏判中，刮痕與凹點／異物各 7 張。完整分類、定位與耗時見[評估報告](docs/metrics.md)。

**可依需求客製**：產品與瑕疵種類、判定規則與門檻、相機與光源規劃、工單／MES 串接。

合成影像的結果無法代表真實產線良率。導入時須使用客戶實拍影像建立樣板，針對每個產品調整參數、校正工件姿態與光源。使用實體相機及 YOLOv8 的產線版本見 [CCD_System](../../../CCD_System)。

## 啟動展示

準備 Python 3.12，在 clone 根目錄執行以下指令。首次安裝套件需要網路。

```sh
python scripts/demo.py
```

腳本建立或沿用 `.venv`，安裝鎖定版本，重新生成展示資料到 `data/demo/`。開啟 [本機展示](http://127.0.0.1:8765)，按 Enter 或 Ctrl+C 關閉。

- **單張檢測**：選產品後點正常件、刮痕、凹點／異物或缺角。上傳接受 PNG／JPEG、最大 5 MiB，影像須為 256 × 256 且與對應樣板的工件姿態相符。可用 `data/demo/test/` 中的影像試上傳。框號對應下方的瑕疵種類、面積與位置。
- **批次檢測**：按「執行批次檢測」實測兩款產品共 24 張。判定良率為系統判定 OK 的張數除以總張數。系統判 OK、合成真值為 NG 的樣本會標記「漏判」。

## 重跑測試與評估

啟動腳本安裝依賴後，在 Windows 使用以下指令。Linux 請將執行檔換成 `.venv/bin/python`。

```powershell
.venv/Scripts/python.exe -m pytest
.venv/Scripts/python.exe -m aoi.generate
.venv/Scripts/python.exe -m aoi.evaluate --output data/metrics.md
.venv/Scripts/python.exe -m aoi.detect RING-042 data/test/RING-042/scratch-000.png
```

生成器預設 seed 4218，一次產生 train 128 張、validation 96 張、test 192 張、產品樣板與 NG 真值遮罩，合成資料由 Git 忽略。可指定 `--seed 19 --root data/extra`，評估與單張指令亦可指定 `--root`。評估省略 `--output` 時重寫 `docs/metrics.md`。

## 技術與授權

NumPy 與 OpenCV 執行平移對位、光源校正、樣板差異、形態學處理與連通區塊分類。產品參數在 `config/products.toml`。FastAPI、Uvicorn 提供本機服務，前端使用原生 HTML、CSS 與 JavaScript。原始碼採 [MIT 授權](LICENSE)。驗證紀錄見[交接文件](docs/AI_HANDOFF.md)。

## English

Run `python scripts/demo.py` with Python 3.12 to inspect synthetic washers and bushings in your browser. Choose a sample or upload a matching image to see the decision, defect boxes and difference overlay. The 24-image batch compares predictions with known labels, including missed low-contrast defects. Real deployments require calibration on actual production images.
