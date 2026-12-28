# The-Research-Skill-of-Muse

MuseでLLM/ML研究を自律実行するための再帰的フレームワーク。思考能力が弱いエージェント（文脈喪失・早すぎる結論・確認バイアス・統計/実装ミス）でも研究を回せるよう、判断を結果の前に外部ファイルへ固定し、状態遷移を実行可能なゲートで裁く。

## 中心機構

事前拘束された外部状態機械。仮説・対照・評価分割・閾値・停止条件・予算を、結果を見る前の自分が外部の人工物（事前登録ファイル、分割定義、実行可能な検査、予算上限）に固定し、結果を見た後の自分はそれを変更する自由を持たない。変更するなら「逸脱」として記録され、主張が自動的に格下げされる。判定は、生成と誤りを共有しない経路（機械検査、原典照合、別文脈の監査役）が行う。

## 再帰の3層

- **L0 実験ループ**: 仮説→事前登録→実装→スモーク→実行→解析→監査→判定。1つの主張を裁く。
- **L1 研究プログラムループ**: 判定結果が仮説の木と実験記録を更新し、次の判別実験を選ぶ。
- **L2 skill改善ループ**: 失敗を型で分類し、実行可能な門への変換を必須とする。skill改訂自体もL0の実験として扱う（失敗の証拠＋改訂案の事前登録＋過去事例リプレイ検証＋版凍結）。

世代間を繋ぐのはモデルの文脈ではなく実験記録である。

## 使い方

研究プロジェクトは1ディレクトリで持ち、`STATE.json` が正本。初期化と遷移は `scripts/researchctl.py` で行う。

```bash
# 新規研究（全14phase）
python3 scripts/researchctl.py init <dir> --project "<名前>" --budget-cu <上限>

# 既存主張の判定作業（軽量経路: mandate→preregister→analyze→audit→decide）
python3 scripts/researchctl.py init <dir> --project "<名前>" --budget-cu 0 --mode claim-audit

python3 scripts/researchctl.py next <dir>    # 次の1手だけを表示
python3 scripts/researchctl.py check <dir>   # 現phaseのexitゲートを機械判定
python3 scripts/researchctl.py advance <dir> # ゲート通過時のみ次phaseへ
```

Museのskillとしては、`SKILL.md` を custom skill として配置すれば「自律的にML研究して」「仮説を検証して」等の依頼で読み込まれる。

## 構成

| パス | 内容 |
|---|---|
| `SKILL.md` | 本体。中心機構、状態機械、鉄則18条、主張の格付け、演算子の入出力契約、人間の承認点 |
| `references/failure-taxonomy.md` | 失敗の型と門の対応 |
| `references/statistics.md` | 閾値の作り方（自前パイロットの対応のある差・検出力・多重比較） |
| `references/controls-and-leakage.md` | 対照表とリーク検査、スモーク必須項目 |
| `references/literature.md` | 文献配線（imozuru / grove-insight / RustXNG） |
| `references/roles-and-delegation.md` | 役割分離と委任の契約 |
| `references/self-improvement.md` | L2手順とフレームワーク自体の反証条件 |
| `references/sources.md` | 原典と材料の出所 |
| `templates/` | phaseごとの成果物テンプレート |
| `scripts/researchctl.py` | 状態機械の実行可能なゲート（必須成果物・必須欄・予算・事前登録ハッシュを機械判定） |

## 検証

中心機構は仮説であり、罠入り模擬課題（実行役Hermes/DeepSeek、事前登録採点）で検証している。

- 初回（2026-12-26、罠3＋真1）: 偽陽性は注意書きのみ1/3、事前登録文書のみ0/3、事前登録＋門＋監査0/3。「実行可能な強制が要る」は小標本では支持されなかった。
- 再検証v2（2026-12-27、罠8＋真4、軽量経路）: 偽陽性は注意書きのみ1/8、事前登録文書のみ2/8、軽量経路＋独立監査1/8、真検出は全条件4/4。差は罠の発見能力でなく、主張を分割・言い換えて部分成立させない規律に出た。全条件が落とした字面真・含意偽の型へ鉄則18を追加した。

検証で見つかった失敗型はskill改訂として取り込み、再検証で確かめる。この周回自体がL2の実例である。

## 人間の承認点

自律は無制限ではない。mandateの範囲と予算、定義逸脱の承認、予算追加、主張の「確定」への昇格、外部公開、skill改訂の採用は人間の判断であり、silenceを承認とみなさない。人間が下すべきは結果後の解釈ではなく、結果前の拘束の承認である。
