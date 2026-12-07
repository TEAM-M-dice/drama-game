# 戲劇系生存指南｜V1.0

以期中報告與原始 Python 棋盤遊戲為基礎製作的 Flask + Three.js 網頁遊戲。

## V1.0 已包含
- 2～4 人輪流遊玩、四種角色、30 格棋盤、擲骰移動與岔路判定
- 原始事件卡、任務卡、機會卡、資源格、場景格效果
- 任務獎勵每位玩家每種任務名稱只領取一次
- 抵達終點取得畢業公演 10 分；所有玩家完成後結算能力分數
- Flask 作為唯一遊戲狀態來源，JSON API 與版本檢查
- 基礎 Three.js 微縮黑盒劇場場景、角色棋偶、棋盤位置同步
- 玩家狀態、得分拆解、遊戲紀錄、最終排名與重新開始
- 桌面與窄螢幕響應式介面

## 本機執行
Windows 使用者也可以直接雙擊專案資料夾中的 `start_game.bat`，由啟動工具安裝套件並啟動伺服器。啟動後請用 Chrome 開啟 `http://127.0.0.1:5000`，不要直接雙擊 `templates/index.html`。

需要 Python 3.10 以上。

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```
瀏覽器開啟 http://127.0.0.1:5000

## 測試
```bash
python -m unittest discover -s tests -v
```

## Render 部署
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app`
- Runtime: Python
- 本版本遊戲狀態保存在 Flask 程序記憶體中；重啟服務或多 worker 部署時不保證遊戲局資料持續或共享。正式多人線上部署前應加入 Redis／資料庫與玩家房間機制。

## 規則對照與已知差異
- 原始程式以「演技、創作、技術」三項能力計算能力分數，公式為三項合計整除 3；靈感不納入能力結算。
- 原始程式的「靈感」同時被用作資源／數值，V1.0 沿用原始欄位，不另創資源池。
- 原始程式沒有獨立 `stage_show` 指令；終點格完成畢業公演並加 10 分。V1.0 依此實作。
- 報告中「任務同一任務只能領取一次 2 分」是新增驗收限制；原始程式沒有去重，V1.0 已增加每位玩家的任務名稱去重。
- 原始程式的任務成功／失敗為隨機判定；V1.0 預設保留隨機，右側「測試模式：任務挑戰強制成功」僅供驗收流程測試。
- 原始程式的玩家順序會隨機洗牌；V1.0 保留此設定。

## 尚未完成（依專案階段規劃）
V1.0 聚焦完整可玩的網頁流程與基礎 3D 場景。尚未實作完整的角色細緻模型、待機／操作動畫、代幣飛行、劇本翻頁蓋章、舞台開幕與排名動畫、五種攝影機模式、自動運鏡、OrbitControls 滑鼠拖曳、音效、完整無障礙操作及正式多人連線持久化。這些留待後續階段，不代表已完成。
