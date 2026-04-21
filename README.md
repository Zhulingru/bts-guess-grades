# 真假圖測驗分析

班上「真假圖（AI vs 真實照片）猜測測驗」的成績與騙術分析。

🌐 **線上報表**：<https://zhulingru.github.io/bts-guess-grades/>

## 內容

| 檔案 | 說明 |
|---|---|
| `index.html` / `分析報表.html` | 互動式視覺化報表（Chart.js） |
| `analyze.py` | 分析腳本（產生所有 CSV 與 HTML） |
| `原始資料.csv` | Google 表單原始作答 |
| `答案卡.csv` | Q1–Q26 正解（Q23、Q24 為送分題） |
| `每人成績.csv` | 每位填寫者的答對題數 |
| `每題答對率.csv` | 每題作答分佈與答對率 |
| `出題者騙術排名.csv` | 出題者把全班騙倒的比例 |
| `關鍵字分析.csv` | 「原因」欄常見辨識線索分類 |

## 重新分析

```bash
python3 analyze.py
```

需要 `pandas`：

```bash
pip install pandas
```
