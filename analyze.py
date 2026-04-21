"""
真假圖猜測測驗 - 分析腳本

功能：
1. 依「你負責編號幾？／你的題目哪個選項是 AI 圖」自動建立答案卡
   - 題號 23、24 送分（所有人皆視為答對）
2. 計算每人成績（26 題答對幾題、百分比）
3. 計算每題答對率
4. 出題者「騙術排名」：自己出的題目，全班被騙倒（答錯）的人數
5. 關鍵字分析：原因欄最常出現的辨識線索
6. 產生 HTML 視覺化報表
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = HERE / "原始資料.csv"
OUT_DIR = HERE

NUM_QUESTIONS = 26
FREEBIE_QUESTIONS = {23, 24}  # 送分題

# 題號 → 出題者姓名（依負責的題號對應）
NAME_BY_Q: dict[int, str] = {
    1: "張哲語",
    2: "吳祈宣",
    3: "黃詠甯",
    4: "程紫茵",
    5: "賴宸安",
    6: "李耘瑍",
    7: "陳郁筌",
    8: "林宥鈊",
    9: "俞鴻彥",
    10: "林至誼",
    11: "蔡行一",
    12: "程澈",
    13: "姜宜辰",
    14: "吳晨暄",
    15: "蔡忠諺",
    16: "賴雋曄",
    17: "朱恩圻",
    18: "張允薰",
    19: "李羿愷",
    20: "劉恩裴",
    21: "蕭霆蕾",
    22: "湯鎧榳",
    23: "陳星潔",
    24: "翁霈恩",
    25: "盧應心",
    26: "曹凱棻",
}

# ──────────────────────────────────────────────────────────────
# 讀入原始資料
# ──────────────────────────────────────────────────────────────
df = pd.read_csv(SRC)

# 正規化：把全形 Ａ/Ｂ 轉成半形 A/B，去空白
FULLWIDTH_MAP = {"Ａ": "A", "Ｂ": "B", "ａ": "A", "ｂ": "B"}


def norm(v):
    if pd.isna(v):
        return ""
    s = str(v).strip()
    for k, repl in FULLWIDTH_MAP.items():
        s = s.replace(k, repl)
    return s.upper()


# 題目欄位名稱
q_cols = [c for c in df.columns if re.match(r"^\d+\.\s*你覺得", c)]
assert len(q_cols) == NUM_QUESTIONS, f"應該有 {NUM_QUESTIONS} 題，實際 {len(q_cols)}"

# 自述題號與自述正解欄位
OWN_Q_COL = "你負責編號幾？"
OWN_ANS_COL = "你的題目哪個選項是 AI 圖"

# 填寫者識別：時間戳記 + 序號
df = df.reset_index(drop=True)
df["_填寫者"] = [f"回覆#{i+1:02d}" for i in range(len(df))]

# ──────────────────────────────────────────────────────────────
# 1. 建立答案卡
# ──────────────────────────────────────────────────────────────
answer_key: dict[int, str] = {}
for _, row in df.iterrows():
    own = norm(row[OWN_Q_COL])
    if not own or own in {"無", "NONE"}:
        continue
    try:
        qn = int(own)
    except ValueError:
        continue
    ans = norm(row[OWN_ANS_COL])
    if ans in {"A", "B"}:
        answer_key[qn] = ans

# 送分題：設為「送分」
for q in FREEBIE_QUESTIONS:
    answer_key[q] = "送分"

key_rows = []
for qn in range(1, NUM_QUESTIONS + 1):
    key_rows.append(
        {
            "題號": qn,
            "正解": answer_key.get(qn, "未知"),
            "出題者姓名": NAME_BY_Q.get(qn, ""),
        }
    )
key_df = pd.DataFrame(key_rows)
key_df.to_csv(OUT_DIR / "答案卡.csv", index=False, encoding="utf-8-sig")

# ──────────────────────────────────────────────────────────────
# 2. 每人成績
# ──────────────────────────────────────────────────────────────
score_rows = []
per_answer_detail = []  # 給 HTML 用

for _, row in df.iterrows():
    correct = 0
    details = {}
    for i, col in enumerate(q_cols, start=1):
        ans = norm(row[col])
        key = answer_key.get(i, "未知")
        if key == "送分":
            is_correct = True
        elif key in {"A", "B"} and ans == key:
            is_correct = True
        else:
            is_correct = False
        if is_correct:
            correct += 1
        details[i] = {"作答": ans, "正解": key, "對錯": "✔" if is_correct else "✘"}
    own = norm(row[OWN_Q_COL])
    try:
        own_q = int(own)
    except ValueError:
        own_q = None
    score_rows.append(
        {
            "填寫者": row["_填寫者"],
            "姓名": NAME_BY_Q.get(own_q, "") if own_q else "",
            "時間戳記": row["時間戳記"],
            "負責題號": own_q if own_q else "無",
            "答對題數": correct,
            "總題數": NUM_QUESTIONS,
            "答對率(%)": round(correct / NUM_QUESTIONS * 100, 1),
        }
    )
    per_answer_detail.append({"填寫者": row["_填寫者"], "details": details})

score_df = pd.DataFrame(score_rows).sort_values("答對題數", ascending=False)
score_df.to_csv(OUT_DIR / "每人成績.csv", index=False, encoding="utf-8-sig")

# ──────────────────────────────────────────────────────────────
# 3. 每題答對率
# ──────────────────────────────────────────────────────────────
q_stats = []
for i, col in enumerate(q_cols, start=1):
    key = answer_key.get(i, "未知")
    if key == "送分":
        total = len(df)
        correct = len(df)
        a_cnt = (df[col].map(norm) == "A").sum()
        b_cnt = (df[col].map(norm) == "B").sum()
        q_stats.append(
            {
                "題號": i,
                "正解": "送分",
                "作答A人數": int(a_cnt),
                "作答B人數": int(b_cnt),
                "答對人數": total,
                "作答人數": total,
                "答對率(%)": 100.0,
            }
        )
        continue
    a_cnt = (df[col].map(norm) == "A").sum()
    b_cnt = (df[col].map(norm) == "B").sum()
    total = a_cnt + b_cnt
    correct = (df[col].map(norm) == key).sum()
    rate = round(correct / total * 100, 1) if total else 0.0
    q_stats.append(
        {
            "題號": i,
            "正解": key,
            "作答A人數": int(a_cnt),
            "作答B人數": int(b_cnt),
            "答對人數": int(correct),
            "作答人數": int(total),
            "答對率(%)": rate,
        }
    )

q_df = pd.DataFrame(q_stats)
q_df.to_csv(OUT_DIR / "每題答對率.csv", index=False, encoding="utf-8-sig")

# ──────────────────────────────────────────────────────────────
# 4. 出題者「騙術排名」
#    對每一題，找出題者，計算其他人（排除自己）答錯的比例
# ──────────────────────────────────────────────────────────────
# 建立 題號 -> 填寫者 的對應
owner_map: dict[int, str] = {}
for _, row in df.iterrows():
    own = norm(row[OWN_Q_COL])
    if not own or own in {"無", "NONE"}:
        continue
    try:
        qn = int(own)
    except ValueError:
        continue
    if qn not in owner_map:
        owner_map[qn] = row["_填寫者"]

trick_rows = []
for i in range(1, NUM_QUESTIONS + 1):
    key = answer_key.get(i, "未知")
    owner = owner_map.get(i, "（無人認領）")
    col = q_cols[i - 1]

    others = df[df["_填寫者"] != owner] if owner != "（無人認領）" else df
    answers = others[col].map(norm)
    a_cnt = int((answers == "A").sum())
    b_cnt = int((answers == "B").sum())
    total = a_cnt + b_cnt
    if i in FREEBIE_QUESTIONS:
        fooled = 0
        rate = 0.0
        note = "送分題"
    elif key in {"A", "B"} and total:
        fooled = int((answers != key).sum() - (answers == "").sum())
        # 上面減去空白，再修正一次
        fooled = int(((answers != key) & (answers != "")).sum())
        rate = round(fooled / total * 100, 1)
        note = ""
    else:
        fooled = 0
        rate = 0.0
        note = "無正解"
    trick_rows.append(
        {
            "題號": i,
            "出題者": owner,
            "出題者姓名": NAME_BY_Q.get(i, ""),
            "正解": key,
            "他人作答A": a_cnt,
            "他人作答B": b_cnt,
            "他人作答人數": total,
            "被騙人數": fooled,
            "騙倒率(%)": rate,
            "備註": note,
        }
    )

trick_df = pd.DataFrame(trick_rows).sort_values("騙倒率(%)", ascending=False)
trick_df.to_csv(OUT_DIR / "出題者騙術排名.csv", index=False, encoding="utf-8-sig")

# ──────────────────────────────────────────────────────────────
# 5. 關鍵字分析（原因欄）
# ──────────────────────────────────────────────────────────────
reason_cols = [c for c in df.columns if "原因" in c]
all_reasons: list[str] = []
for col in reason_cols:
    for v in df[col].dropna():
        s = str(v).strip()
        if s:
            all_reasons.append(s)

KEYWORDS = [
    ("浮水印", ["浮水印", "watermark", "Gemini", "genimi", "圖示"]),
    ("提示詞", ["提示詞", "指示", "prompt"]),
    ("太清楚/畫質", ["太清楚", "清晰", "畫質", "太光滑", "光滑", "太乾淨", "完美"]),
    ("文字/字體怪異", ["字", "英文", "亂碼", "字體", "文字"]),
    ("顏色不對", ["顏色", "色調"]),
    ("比例/形狀怪異", ["比例", "形狀", "三角形", "對稱", "對秤", "怪", "奇怪"]),
    ("影子/光線", ["影子", "光", "陰影"]),
    ("直覺/看起來假", ["直覺", "假", "不真實", "不自然", "不像"]),
    ("特定物件細節", ["袖子", "籃球", "飯糰", "海苔", "飛機", "logo", "車牌", "薯條", "水壺", "花椰菜", "愛心", "滑鼠", "娃娃", "衣服"]),
]

kw_rows = []
for label, keys in KEYWORDS:
    cnt = 0
    for r in all_reasons:
        if any(k.lower() in r.lower() for k in keys):
            cnt += 1
    kw_rows.append({"關鍵字類別": label, "出現次數": cnt, "包含詞": "、".join(keys)})
kw_df = pd.DataFrame(kw_rows).sort_values("出現次數", ascending=False)
kw_df.to_csv(OUT_DIR / "關鍵字分析.csv", index=False, encoding="utf-8-sig")

# ──────────────────────────────────────────────────────────────
# 6. HTML 視覺化報表
# ──────────────────────────────────────────────────────────────

summary = {
    "總填寫人數": int(len(df)),
    "總題數": NUM_QUESTIONS,
    "送分題": sorted(FREEBIE_QUESTIONS),
    "有正解題數": sum(1 for v in answer_key.values() if v in {"A", "B"}),
    "平均答對題數": round(score_df["答對題數"].mean(), 2),
    "平均答對率": round(score_df["答對率(%)"].mean(), 1),
    "最高分": int(score_df["答對題數"].max()),
    "最低分": int(score_df["答對題數"].min()),
}

# 為 HTML 準備的資料
q_chart = q_df[["題號", "答對率(%)", "正解"]].to_dict(orient="records")
# 為每題加上出題者姓名（給圖表 tooltip 用）
for d in q_chart:
    d["出題者姓名"] = NAME_BY_Q.get(d["題號"], "")
score_chart = score_df[["填寫者", "姓名", "答對題數", "答對率(%)", "負責題號"]].to_dict(orient="records")
trick_chart = trick_df[["題號", "出題者", "出題者姓名", "騙倒率(%)", "正解"]].to_dict(orient="records")
kw_chart = kw_df.to_dict(orient="records")
key_list = key_df.to_dict(orient="records")

html = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8">
<title>真假圖猜測測驗 — 分析報表</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
<style>
  :root {
    --bg: #0f172a;
    --card: #1e293b;
    --card-2: #334155;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --good: #22c55e;
    --bad: #ef4444;
    --warn: #f59e0b;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 32px;
    font-family: -apple-system, "PingFang TC", "Microsoft JhengHei", sans-serif;
    background: var(--bg); color: var(--text);
  }
  h1 { margin: 0 0 8px; font-size: 28px; }
  .sub { color: var(--muted); margin-bottom: 24px; }
  .grid { display: grid; gap: 16px; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); margin-bottom: 32px; }
  .kpi { background: var(--card); padding: 16px 20px; border-radius: 12px; border: 1px solid var(--card-2); }
  .kpi .label { color: var(--muted); font-size: 13px; margin-bottom: 6px; }
  .kpi .value { font-size: 28px; font-weight: 700; color: var(--accent); }
  section { background: var(--card); border-radius: 14px; padding: 24px; margin-bottom: 24px; border: 1px solid var(--card-2); }
  section h2 { margin: 0 0 4px; font-size: 20px; }
  section .desc { color: var(--muted); font-size: 13px; margin-bottom: 16px; }
  .chart-wrap { position: relative; height: 380px; }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  th, td { padding: 8px 10px; border-bottom: 1px solid var(--card-2); text-align: left; }
  th { color: var(--muted); font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; }
  tr:hover td { background: rgba(56, 189, 248, 0.05); }
  .pill { padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
  .pill.a { background: rgba(56, 189, 248, 0.2); color: #38bdf8; }
  .pill.b { background: rgba(244, 114, 182, 0.2); color: #f472b6; }
  .pill.free { background: rgba(245, 158, 11, 0.2); color: #f59e0b; }
  .pill.unknown { background: rgba(148, 163, 184, 0.2); color: #94a3b8; }
  .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
  @media (max-width: 960px) { .two-col { grid-template-columns: 1fr; } }
  .scroll { max-height: 420px; overflow: auto; }
  .rank-1 { color: #fbbf24; font-weight: 700; }
  .rank-2 { color: #cbd5e1; font-weight: 700; }
  .rank-3 { color: #d97706; font-weight: 700; }
</style>
</head>
<body>

<h1>真假圖猜測測驗 — 分析報表</h1>
<div class="sub">共 __N__ 位填寫者、__Q__ 題（其中 __FREE__ 為送分題）</div>

<div class="grid">
  <div class="kpi"><div class="label">總填寫人數</div><div class="value">__N__</div></div>
  <div class="kpi"><div class="label">平均答對題數</div><div class="value">__AVG__ / __Q__</div></div>
  <div class="kpi"><div class="label">平均答對率</div><div class="value">__RATE__%</div></div>
  <div class="kpi"><div class="label">最高分</div><div class="value">__HI__</div></div>
  <div class="kpi"><div class="label">最低分</div><div class="value">__LO__</div></div>
</div>

<section>
  <h2>📊 每題答對率</h2>
  <div class="desc">每題全班（排除送分題計算方式：送分題視為 100%）的答對率。越低代表題目越「騙人」。</div>
  <div class="chart-wrap"><canvas id="qChart"></canvas></div>
</section>

<section class="two-col">
  <div>
    <h2>🏆 每人成績（由高到低）</h2>
    <div class="desc">總分 __Q__ 題（含 __FREE__ 送分）</div>
    <div class="scroll">
      <table id="scoreTable">
        <thead><tr><th>排名</th><th>姓名</th><th>填寫者</th><th>負責題</th><th>答對</th><th>答對率</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </div>
  <div>
    <h2>🎯 出題者「騙術排名」</h2>
    <div class="desc">自己出的題，全班（不含自己）答錯的比例。騙倒率越高，代表這題越成功愚弄大家。</div>
    <div class="scroll">
      <table id="trickTable">
        <thead><tr><th>排名</th><th>題號</th><th>出題者姓名</th><th>正解</th><th>騙倒率</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </div>
</section>

<section>
  <h2>💡 辨識線索關鍵字統計</h2>
  <div class="desc">填寫者在「原因」欄位提到哪類線索的次數（依子字串比對）。</div>
  <div class="chart-wrap"><canvas id="kwChart"></canvas></div>
</section>

<section>
  <h2>📋 答案卡（Q1–Q26）</h2>
  <table id="keyTable">
    <thead><tr><th>題號</th><th>出題者姓名</th><th>正解</th></tr></thead>
    <tbody></tbody>
  </table>
</section>

<script>
const qData = __Q_DATA__;
const scoreData = __S_DATA__;
const trickData = __T_DATA__;
const kwData = __KW_DATA__;
const keyList = __KEY__;

// ── 每題答對率圖 ──
const qCtx = document.getElementById('qChart');
new Chart(qCtx, {
  type: 'bar',
  data: {
    labels: qData.map(d => 'Q' + d['題號']),
    datasets: [{
      label: '答對率 (%)',
      data: qData.map(d => d['答對率(%)']),
      backgroundColor: qData.map(d => {
        if (d['正解'] === '送分') return 'rgba(245,158,11,.7)';
        const v = d['答對率(%)'];
        if (v >= 80) return 'rgba(34,197,94,.7)';
        if (v >= 50) return 'rgba(56,189,248,.7)';
        return 'rgba(239,68,68,.7)';
      }),
      borderRadius: 6,
    }]
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: { callbacks: {
        afterLabel: (ctx) => {
          const d = qData[ctx.dataIndex];
          const lines = ['正解：' + d['正解']];
          if (d['出題者姓名']) lines.push('出題者：' + d['出題者姓名']);
          return lines;
        }
      }}
    },
    scales: {
      y: { beginAtZero: true, max: 100, ticks: { color: '#94a3b8' }, grid: { color: 'rgba(148,163,184,.1)' } },
      x: { ticks: { color: '#94a3b8' }, grid: { display: false } }
    }
  }
});

// ── 每人成績表 ──
const scoreTbody = document.querySelector('#scoreTable tbody');
scoreData.forEach((d, i) => {
  const rankClass = i < 3 ? `rank-${i+1}` : '';
  const name = d['姓名'] || '<span style="color:var(--muted)">—</span>';
  scoreTbody.insertAdjacentHTML('beforeend', `
    <tr>
      <td class="${rankClass}">${i+1}</td>
      <td><b>${name}</b></td>
      <td style="color:var(--muted);font-size:12px">${d['填寫者']}</td>
      <td>${d['負責題號']}</td>
      <td>${d['答對題數']}</td>
      <td>${d['答對率(%)']}%</td>
    </tr>`);
});

// ── 騙術排名表 ──
const trickTbody = document.querySelector('#trickTable tbody');
trickData.forEach((d, i) => {
  const rankClass = i < 3 ? `rank-${i+1}` : '';
  const pillClass = d['正解'] === 'A' ? 'a' : (d['正解'] === 'B' ? 'b' : (d['正解'] === '送分' ? 'free' : 'unknown'));
  const name = d['出題者姓名'] || '<span style="color:var(--muted)">（無人認領）</span>';
  trickTbody.insertAdjacentHTML('beforeend', `
    <tr>
      <td class="${rankClass}">${i+1}</td>
      <td>Q${d['題號']}</td>
      <td><b>${name}</b></td>
      <td><span class="pill ${pillClass}">${d['正解']}</span></td>
      <td>${d['騙倒率(%)']}%</td>
    </tr>`);
});

// ── 關鍵字圖 ──
const kwCtx = document.getElementById('kwChart');
new Chart(kwCtx, {
  type: 'bar',
  data: {
    labels: kwData.map(d => d['關鍵字類別']),
    datasets: [{
      label: '出現次數',
      data: kwData.map(d => d['出現次數']),
      backgroundColor: 'rgba(56,189,248,.7)',
      borderRadius: 6,
    }]
  },
  options: {
    responsive: true, maintainAspectRatio: false, indexAxis: 'y',
    plugins: { legend: { display: false }, tooltip: { callbacks: {
      afterLabel: (ctx) => '包含詞：' + kwData[ctx.dataIndex]['包含詞']
    }}},
    scales: {
      x: { beginAtZero: true, ticks: { color: '#94a3b8' }, grid: { color: 'rgba(148,163,184,.1)' } },
      y: { ticks: { color: '#94a3b8' }, grid: { display: false } }
    }
  }
});

// ── 答案卡 ──
const keyTbody = document.querySelector('#keyTable tbody');
keyList.forEach(d => {
  const v = d['正解'];
  const cls = v === 'A' ? 'a' : (v === 'B' ? 'b' : (v === '送分' ? 'free' : 'unknown'));
  const name = d['出題者姓名'] || '<span style="color:var(--muted)">—</span>';
  keyTbody.insertAdjacentHTML('beforeend', `
    <tr><td>Q${d['題號']}</td><td>${name}</td><td><span class="pill ${cls}">${v}</span></td></tr>`);
});
</script>
</body>
</html>
"""

html = (
    html.replace("__N__", str(summary["總填寫人數"]))
    .replace("__Q__", str(NUM_QUESTIONS))
    .replace("__FREE__", "、".join(f"Q{q}" for q in sorted(FREEBIE_QUESTIONS)))
    .replace("__AVG__", str(summary["平均答對題數"]))
    .replace("__RATE__", str(summary["平均答對率"]))
    .replace("__HI__", str(summary["最高分"]))
    .replace("__LO__", str(summary["最低分"]))
    .replace("__Q_DATA__", json.dumps(q_chart, ensure_ascii=False))
    .replace("__S_DATA__", json.dumps(score_chart, ensure_ascii=False))
    .replace("__T_DATA__", json.dumps(trick_chart, ensure_ascii=False))
    .replace("__KW_DATA__", json.dumps(kw_chart, ensure_ascii=False))
    .replace("__KEY__", json.dumps(key_list, ensure_ascii=False))
)

(OUT_DIR / "分析報表.html").write_text(html, encoding="utf-8")
(OUT_DIR / "index.html").write_text(html, encoding="utf-8")  # 給 GitHub Pages 用

# ──────────────────────────────────────────────────────────────
# 輸出摘要到 stdout
# ──────────────────────────────────────────────────────────────
print("=== 摘要 ===")
for k, v in summary.items():
    print(f"  {k}: {v}")
print("\n=== 答案卡 ===")
print(key_df.to_string(index=False))
print("\n=== 每人成績（前 10 名）===")
print(score_df.head(10).to_string(index=False))
print("\n=== 每題答對率（最難 Top 5）===")
print(q_df.sort_values("答對率(%)").head(5).to_string(index=False))
print("\n=== 騙術排名（Top 5）===")
print(trick_df[["題號", "出題者姓名", "正解", "騙倒率(%)"]].head(5).to_string(index=False))
print("\n=== 關鍵字分析 ===")
print(kw_df.to_string(index=False))
print(f"\n已輸出到：{OUT_DIR}")
