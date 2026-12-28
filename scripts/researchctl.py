#!/usr/bin/env python3
"""The-Research-Skill-of-Muse の状態機械。

STATE.json が正本。phase遷移は exitゲート（必須成果物・必須欄・TODO残存なし・
予算内・事前登録ハッシュ一致）を機械判定し、通過したときだけ進める。
自己申告では進めないことがこのスクリプトの存在理由である。
"""
import argparse, hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path

PHASES = ["mandate","framing","literature","hypotheses","design","preregister",
          "implement","smoke","run","analyze","audit","decide","report","retrospective"]
# 既存主張の判定作業向け軽量経路（2026-12-26検証で追加）
PHASES_AUDIT = ["mandate","preregister","analyze","audit","decide"]

# phase -> (成果物ファイル, 必須キーワード)
GATES = {
    "mandate":      ("MANDATE.md",        ["範囲","予算","承認点","終了条件"]),
    "framing":      ("FRAMING.md",        ["素朴な問い","競合説明","反証条件"]),
    "literature":   ("LITERATURE.md",     ["原典","差分","行き止まり"]),
    "hypotheses":   ("HYPOTHESES.md",     ["H1","H2","予測","反証条件"]),
    "design":       ("DESIGN.md",         ["対照","判別","コスト","リーク"]),
    "preregister":  ("PREREGISTRATION.md",["閾値","解析計画","成功宣言","停止条件","対照表","反証条件"]),
    "implement":    ("IMPLEMENTATION.md", ["定義対応","逸脱"]),
    "smoke":        ("SMOKE.md",          ["未学習","シャッフル","形式照合"]),
    "run":          ("RUN_LOG.md",        ["試行実験記録","消費"]),
    "analyze":      ("ANALYSIS.md",       ["効果量","信頼区間","多重比較"]),
    "audit":        ("AUDIT.md",          ["監査役","反証試行","リーク"]),
    "decide":       ("DECISION.md",       ["判定","次の一手"]),
    "report":       ("REPORT.md",         ["主張","根拠","限界"]),
    "retrospective":("RETROSPECTIVE.md",  ["失敗分類","skill修正案"]),
}

NEXT_ACTION = {
    "mandate": "MANDATE.md に範囲・予算・承認点・終了条件を書き、人間の承認を得る",
    "framing": "FRAMING.md に素朴な問い・競合説明・反証条件を書く（grove-insight）",
    "literature": "imozuruで原典を掘り、LITERATURE.md に原典・既存手法との差分・行き止まりを書く",
    "hypotheses": "HYPOTHESES.md に競合仮説H1/H2以上・予測・反証条件を登録する",
    "design": "DESIGN.md に対照表・判別実験・コスト見積もり・リーク検査設計を書く",
    "preregister": "PREREGISTRATION.md に閾値と根拠・解析計画・成功宣言条件・停止条件を固定する",
    "implement": "定義対応表つきで実装し、IMPLEMENTATION.md に逸脱を申告する",
    "smoke": "未学習・シャッフル・形式照合のスモークを実行し SMOKE.md に実測を書く",
    "run": "実行し、構成ごとに即回収して RUN_LOG.md の試行実験記録へ全試行を追記する",
    "analyze": "事前登録した解析計画通りに解析し、ANALYSIS.md に効果量・信頼区間・多重比較を書く",
    "audit": "別文脈の監査役が原典・コード・生ログで反証を試み、AUDIT.md に結果を書く",
    "decide": "DECISION.md に主張の判定（格付け）と次の一手を書く",
    "report": "REPORT.md を実験記録の数値から生成する（手書き転記禁止）",
    "retrospective": "RETROSPECTIVE.md に失敗分類とskill修正案を書く（L2再帰）",
    "done": "完了。新しい主張は新しいプロジェクトか decide からの再開で扱う",
}

TEMPLATES = {
    "MANDATE.md": "# Mandate\n\n## 範囲\nTODO: 何を確かめるか。範囲外は何か。\n\n## 予算\nTODO: CU上限、時間上限、試行回数上限。\n\n## 承認点\nTODO: 人間の判断が要る点（定義逸脱、予算追加、確定への昇格、外部公開）。\n\n## 終了条件\nTODO: 何が分かれば終わるか。いつ諦めるか。\n",
    "FRAMING.md": "# Framing\n\n## 素朴な問い\nTODO: 基本概念と量への素朴な問いを3〜5個。\n\n## 競合説明\nTODO: 競合する説明を最強の形で2つ以上。\n\n## 反証条件\nTODO: 何が観測されれば自分の仮説が崩れるか。\n",
    "LITERATURE.md": "# Literature\n\n## 原典\nTODO: 原典一覧（出典URL、一次/二次、出典系統）。\n\n## 既存手法との差分\nTODO: 差分を出典つきで。書けない仮説は実験に進めない。\n\n## 行き止まり\nTODO: 探して無かった場所、空振りした検索経路。\n",
    "HYPOTHESES.md": "# Hypotheses\n\n## H1\nTODO: 仮説1と機構。\n\n## H2\nTODO: 競合仮説2と機構。\n\n## 予測\nTODO: 各仮説の予測（結果を見る前に登録）。\n\n## 反証条件\nTODO: 各仮説が崩れる観測。\n",
    "DESIGN.md": "# Design\n\n## 対照\nTODO: 対照表（未学習・自明な解・決定的手法・先行手法・交絡を断つアーム）。置かないものは理由。\n\n## 判別\nTODO: 競合仮説を最も安く分ける判別実験。\n\n## コスト\nTODO: 単価×時間の見積もり、スモークからの外挿。\n\n## リーク\nTODO: 分割定義、重なり検査、ホールドアウト隔離。\n",
    "PREREGISTRATION.md": "# 事前登録\n\n## 主張\nTODO: 主張1文と、読み手が信じてよい結論1文（含意。鉄則18）。\n\n## 対照表\nTODO: アーム一覧と各アームの役割。\n\n## 閾値\nTODO: 主要指標、閾値、その根拠（自前パイロットの対応のある差、検出力）。根拠が弱い場合は探索と明記。\n\n## 解析計画\nTODO: 効果量、信頼区間、多重比較、除外基準、チェックポイント選択。\n\n## 成功宣言\nTODO: 成功と呼べる条件。異常な改善時のリーク監査手順。\n\n## 反証条件\nTODO: 主張が崩れる観測。\n\n## 停止条件\nTODO: 予算上限、早期中止基準、諦める条件。\n",
    "IMPLEMENTATION.md": "# Implementation\n\n## 定義対応\nTODO: 原典の定義（節・式の引用）とコードの対応。対応の無い項は名指し。\n\n## 逸脱\nTODO: 近似・逸脱の一覧と理由。無ければ「なし」と明記。逸脱は実行前に人間の承認を得る。\n",
    "SMOKE.md": "# Smoke\n\n## 未学習\nTODO: 未学習ベースラインの実測。\n\n## シャッフル\nTODO: シャッフル/ランダム対照の実測。崩れるべきものが崩れるか。\n\n## 形式照合\nTODO: 実訓練行のデコードと評価行の並置、マスクassert、tiny overfitの結果。\n",
    "RUN_LOG.md": "# Run Log\n\n## 試行実験記録\nTODO: 全試行（成功も失敗も）をIDつきで追記。事後選択の防止。\n\n## 消費\nTODO: CU・時間の消費と回収確認。\n",
    "ANALYSIS.md": "# Analysis\n\n## 効果量\nTODO: 効果量と生の数値（実験記録の試行IDつき）。\n\n## 信頼区間\nTODO: 信頼区間、対応のある差の解析。\n\n## 多重比較\nTODO: アーム数・指標数・選択回数と補正。\n",
    "AUDIT.md": "# Audit\n\n## 監査役\nTODO: 誰が（別文脈か）、何を読んで監査したか。生成者の要約は読まない。\n\n## 反証試行\nTODO: 反証の試みと結果。競合説明の処理。\n\n## リーク\nTODO: 分割重なり、評価器改変、形式一致の検査結果。\n",
    "DECISION.md": "# Decision\n\n## 判定\nTODO: 主張の格付け（探索的/条件付き/確定/棄却/未解決）と根拠。\n\n## 次の一手\nTODO: 次の判別実験、または終了の理由。\n",
    "REPORT.md": "# Report\n\n## 主張\nTODO: 格付けつきの主張。数値は実験記録から生成。\n\n## 根拠\nTODO: 試行ID・出典IDつきの根拠。\n\n## 限界\nTODO: 課題の整形度、汚染可能性、ホールドアウト分離、適用範囲。\n",
    "RETROSPECTIVE.md": "# Retrospective\n\n## 失敗分類\nTODO: 失敗を型で分類。検出経路（門/人間/事後）と被害。\n\n## skill修正案\nTODO: 門への変換案と予測（どの失敗型をどの測定で減らすか）。無ければ「なし」と理由。\n",
    "EXPERIMENT_RECORD.md": "# 実験記録\n\n進捗・結果・失敗を時系列で追記する。報告はこの写しである。\n",
    "DEVIATIONS.md": "# 逸脱記録\n\n事前登録後の変更はここに追記し、主張は自動的に一段格下げされる。\n",
}

CLAIM_LEVELS = ["確定", "条件付き", "探索的"]

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def load(d):
    p = Path(d) / "STATE.json"
    if not p.exists():
        sys.exit(f"STATE.json が無い: {p}（先に init する）")
    return json.loads(p.read_text(encoding="utf-8"))

def save(d, st):
    (Path(d) / "STATE.json").write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def gate_errors(d, st):
    phase = st["phase"]
    if phase == "done":
        return []
    fname, keywords = GATES[phase]
    p = Path(d) / fname
    errs = []
    if not p.exists():
        errs.append(f"成果物が無い: {fname}")
        text = ""
    else:
        text = p.read_text(encoding="utf-8")
    for kw in keywords:
        if kw not in text:
            errs.append(f"{fname} に必須欄「{kw}」が無い")
    if "TODO" in text:
        errs.append(f"{fname} に TODO が残っている")
    if st.get("budget_spent_cu", 0) > st.get("budget_cu", float("inf")):
        errs.append(f"予算超過: 消費 {st['budget_spent_cu']} CU > 上限 {st['budget_cu']} CU")
    reg = st.get("prereg_hash")
    if reg:
        rp = Path(d) / "PREREGISTRATION.md"
        if not rp.exists() or sha(rp) != reg:
            errs.append("事前登録が登録後に変更されている。deviation コマンドで逸脱として記録し格下げすること")
    return errs

def cmd_init(a):
    d = Path(a.dir); d.mkdir(parents=True, exist_ok=True)
    if (d / "STATE.json").exists():
        sys.exit("既に初期化済み（STATE.json がある）")
    for name, body in TEMPLATES.items():
        p = d / name
        if not p.exists():
            p.write_text(body, encoding="utf-8")
    st = {"project": a.project, "created": now(), "phase": "mandate", "mode": a.mode,
          "budget_cu": a.budget_cu, "budget_spent_cu": 0.0,
          "claim_level": "探索的", "prereg_hash": None,
          "deviations": [], "history": [{"at": now(), "event": "init", "phase": "mandate"}]}
    save(d, st)
    print(f"初期化した: {d}（phase=mandate, 予算上限={a.budget_cu} CU）")
    print("次の1手:", NEXT_ACTION["mandate"])

def cmd_next(a):
    st = load(a.dir)
    print(f"project: {st['project']} / phase: {st['phase']} / 主張の格: {st['claim_level']}")
    print(f"予算: 消費 {st['budget_spent_cu']} / 上限 {st['budget_cu']} CU")
    print("次の1手:", NEXT_ACTION[st["phase"]])

def cmd_check(a):
    st = load(a.dir)
    errs = gate_errors(a.dir, st)
    if errs:
        print(f"ゲート不通過（phase={st['phase']}）:")
        for e in errs: print(" -", e)
        sys.exit(1)
    print(f"ゲート通過（phase={st['phase']}）。advance で進める。")

def cmd_advance(a):
    st = load(a.dir)
    errs = gate_errors(a.dir, st)
    if errs:
        print("ゲート不通過のため進めない:")
        for e in errs: print(" -", e)
        sys.exit(1)
    cur = st["phase"]
    if cur == "preregister":
        st["prereg_hash"] = sha(Path(a.dir) / "PREREGISTRATION.md")
    if a.to:
        allowed = {"decide": ["framing", "report"], "retrospective": ["done"]}
        if a.to not in allowed.get(cur, []):
            sys.exit(f"{cur} から {a.to} へは進めない（許可: {allowed.get(cur, [])}）")
        nxt = a.to
        if cur == "decide" and nxt == "framing":
            st["prereg_hash"] = None
            st["claim_level"] = "探索的"
    else:
        phases = PHASES_AUDIT if st.get("mode") == "claim-audit" else PHASES
        i = phases.index(cur)
        nxt = phases[i + 1] if i + 1 < len(phases) else "done"
    st["phase"] = nxt
    st["history"].append({"at": now(), "event": "advance", "from": cur, "to": nxt})
    save(a.dir, st)
    print(f"{cur} -> {nxt}")
    print("次の1手:", NEXT_ACTION[nxt])

def cmd_spend(a):
    st = load(a.dir)
    st["budget_spent_cu"] = round(st["budget_spent_cu"] + a.cu, 4)
    st["history"].append({"at": now(), "event": "spend", "cu": a.cu, "note": a.note})
    save(a.dir, st)
    with open(Path(a.dir) / "EXPERIMENT_RECORD.md", "a", encoding="utf-8") as f:
        f.write(f"- {now()} 消費 {a.cu} CU（累計 {st['budget_spent_cu']}/{st['budget_cu']}）: {a.note}\n")
    print(f"消費を記録: 累計 {st['budget_spent_cu']} / 上限 {st['budget_cu']} CU")
    if st["budget_spent_cu"] > st["budget_cu"]:
        print("警告: 予算超過。自動停止し、追加予算は新しい登録と人間の承認を要する。")
        sys.exit(1)

def cmd_deviation(a):
    st = load(a.dir)
    old = st["claim_level"]
    i = CLAIM_LEVELS.index(old)
    st["claim_level"] = CLAIM_LEVELS[min(i + 1, len(CLAIM_LEVELS) - 1)]
    st["deviations"].append({"at": now(), "note": a.note, "claim_from": old, "claim_to": st["claim_level"]})
    rp = Path(a.dir) / "PREREGISTRATION.md"
    if st.get("prereg_hash") and rp.exists():
        st["prereg_hash"] = sha(rp)
    st["history"].append({"at": now(), "event": "deviation", "note": a.note})
    save(a.dir, st)
    with open(Path(a.dir) / "DEVIATIONS.md", "a", encoding="utf-8") as f:
        f.write(f"- {now()} {a.note}（主張の格: {old} -> {st['claim_level']}）\n")
    print(f"逸脱を記録。主張の格: {old} -> {st['claim_level']}")

def cmd_status(a):
    st = load(a.dir)
    print(json.dumps(st, ensure_ascii=False, indent=2))

def main():
    ap = argparse.ArgumentParser(description="再帰的ML研究の状態機械")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("dir"); p.add_argument("--project", required=True); p.add_argument("--budget-cu", type=float, required=True); p.add_argument("--mode", choices=["full","claim-audit"], default="full"); p.set_defaults(fn=cmd_init)
    for name, fn in [("next", cmd_next), ("check", cmd_check), ("status", cmd_status)]:
        p = sub.add_parser(name); p.add_argument("dir"); p.set_defaults(fn=fn)
    p = sub.add_parser("advance"); p.add_argument("dir"); p.add_argument("--to", default=None); p.set_defaults(fn=cmd_advance)
    p = sub.add_parser("spend"); p.add_argument("dir"); p.add_argument("--cu", type=float, required=True); p.add_argument("--note", required=True); p.set_defaults(fn=cmd_spend)
    p = sub.add_parser("deviation"); p.add_argument("dir"); p.add_argument("--note", required=True); p.set_defaults(fn=cmd_deviation)
    a = ap.parse_args()
    a.fn(a)

if __name__ == "__main__":
    main()
