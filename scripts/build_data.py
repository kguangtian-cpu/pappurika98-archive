"""スプレッドシートを読み、サイト用の videos.json と meta.json を作る。

形式がおかしいときは何も書かずに失敗する（公開中のサイトは前回のまま残る）。
使い方: python scripts/build_data.py 出力先 [一覧.csv 更新履歴.csv]
"""
import csv, io, json, os, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

MIN_ROWS = 1500
HEADER = ["配信開始・公開日時（JST）", "時期（確定・推定）", "年", "種類", "分類", "ゲーム・テーマ",
          "タイトル", "長さ", "再生回数", "公開範囲", "URL"]


def fetch(gid):
    url = f"https://docs.google.com/spreadsheets/d/{os.environ['SHEET_ID']}/export?format=csv&gid={gid}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                if "text/csv" not in r.headers.get("Content-Type", ""):
                    raise ValueError("CSVではない応答です。シートの共有設定を確認してください")
                return r.read().decode("utf-8-sig")
        except Exception as e:
            if attempt == 3:
                raise SystemExit(f"シートを読めませんでした: {e}")
            time.sleep(5 * 2 ** attempt)


def seconds(s):
    if not re.fullmatch(r"\d+(:\d{1,2}){1,2}", s):
        raise ValueError(f"長さ: {s!r}")
    n = 0
    for p in s.split(":"):
        n = n * 60 + int(p)
    return n


def convert(text):
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or [c.strip() for c in rows[0][:len(HEADER)]] != HEADER:
        raise SystemExit(f"列の並びが想定と違います: {rows[:1]}")
    out, seen, errors = [], set(), []
    for i, r in enumerate(rows[1:], 2):
        if not any(c.strip() for c in r):
            continue
        try:
            day, _, _, kind, cat, game, title, length, views, scope, url = (c.strip() for c in r[:len(HEADER)])
            day = datetime.strptime(day, "%Y/%m/%d %H:%M").strftime("%Y/%m/%d %H:%M")
            m = re.fullmatch(r"https://www\.youtube\.com/(?:watch\?v=|shorts/)([\w-]{11})", url)
            if not m:
                raise ValueError(f"URL: {url!r}")
            if m[1] in seen:
                raise ValueError(f"動画が重複: {m[1]}")
            if kind not in ("配信", "動画", "ショート"):
                raise ValueError(f"種類: {kind!r}")
            if scope not in ("公開", "メンバー限定"):
                raise ValueError(f"公開範囲: {scope!r}")
            if not title:
                raise ValueError("タイトルが空欄")
            seen.add(m[1])
            out.append([day, kind, cat, game, title, seconds(length),
                        int(views.replace(",", "")) if views else None, int(scope == "メンバー限定"), m[1]])
        except ValueError as e:
            errors.append(f"{i}行目 {e}")
    if errors:
        raise SystemExit("シートに想定外の値があります:\n" + "\n".join(errors[:20]))
    if len(out) < MIN_ROWS:
        raise SystemExit(f"行数が少なすぎます: {len(out)}件（下限 {MIN_ROWS}件）")
    return sorted(out, key=lambda v: v[0], reverse=True)


def updated(text):
    rows = list(csv.reader(io.StringIO(text)))
    value = rows[1][0].strip() if len(rows) > 1 and rows[1] else ""
    if not re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2} \d{1,2}:\d{2}", value):
        raise SystemExit(f"更新履歴の日時を読めません: {value!r}")
    return value


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    if len(sys.argv) > 2:
        listing, history = (Path(p).read_text("utf-8-sig") for p in sys.argv[2:4])
    else:
        listing, history = fetch(os.environ["LIST_GID"]), fetch(os.environ["HISTORY_GID"])
    videos, meta = convert(listing), {"updated": updated(history)}
    meta = {"count": len(videos), **meta}
    (dest / "videos.json").write_text(json.dumps(videos, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (dest / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"{meta['count']}件、シートの更新日時 {meta['updated']}")
