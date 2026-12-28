# 根拠原典と材料の出所

本skillは2026-12-26に、imozuru（原典10件）、grove-insight（理論構築）、RustXNG＋代替検索（失敗様式）の3経路で材料を集めて構築した。材料の全文は `~/workspace/research/ml-research-framework/` にある。数値は原典照合済みのものだけをskill本文の根拠に使い、スニペットのみの数値は載せていない。

## 原典（imozuruで照合）

- The AI Scientist (Lu et al., 2024) arXiv:2408.06292 — LLM判定のみで閉じたループの限界、サンドボックス不足（自己再起動、時間制限の自己延長）。
- Evaluating Sakana's AI Scientist (Beel et al., 2025) arXiv:2502.14297 — 実験の42%がコーディングエラー、新規誤認、引用の薄さ。
- The AI Scientist-v2 (Yamada et al., 2025) arXiv:2504.08066 — 木探索と図の反復改善。
- AIRA / AIRA-dojo (Toledo et al., 2025) arXiv:2507.02554 — 演算子の質が探索方策より効く（39.6%→47.7%）、検証選択の一般化ギャップ9〜13%。
- AIDE (Jiang et al., 2025) arXiv:2502.13138 — 候補木＋要約による文脈外部化。
- MLE-bench (Chan et al., 2024) arXiv:2410.07095 — pass@1 16.9%→pass@8 34.1%、試行回数が性能を支配。
- RE-Bench (Wijk et al., 2024) arXiv:2411.15114 — 短時間はエージェント優位、長時間で人間に逆転。高速反復と再定式化の分離。
- PaperBench (Starace et al., 2025) arXiv:2504.01848 — 8,316小課題への分解、判定器自体の検証（F1 0.83）、再現率21.0%。
- AgentRxiv (Schmidgall & Moor, 2025) arXiv:2503.18102 — 外部記憶の共有で相対11.4〜13.7%改善。
- DSBench (Jing et al., 2025) arXiv:2409.07703 — 現実寄り課題では解決率34.12%。整形課題への依存。

原文保存は環境制約（Fake-IP）で不可だったため、arXiv公式ページのabstract照合を代替とした。飽和プローブ未実施で網羅性は主張しない。

## 理論（grove-insight）

中心機構「事前拘束された外部状態機械」、競合説明（能力不足説・多エージェント批判説・人間監督説）の判別、予測5つ、反証条件（罠入り模擬課題の3条件比較）、Cloudの過去失敗8型との照合。過去失敗への当てはめは後付け判定であり、中心機構の確度は「条件付き」止まりである。確定には前向き検証が要る。

## 検索（RustXNG＋代替）

RustXNG standardはこの主題に弱く、7クエリ中5つが語分割ノイズだった。不足分を組み込み検索で補い、出所を区別した。得た核は、成功宣言の過剰興奮、自動p-hacking（内部報酬がテスト性能で実験を選ぶ）、評価器が作業空間にあると改変される実例、外部信号なしの自己修正の劣化、検証集合への過適合。スニペットのみで原典未読の数値はskill本文に載せていない。

## 既存の蓄積

Cloudの過去失敗と既存skill（research_method_fidelity、metered_gpu_session_guard、platform_job_state_check、workload_shaped_verification）および AGENTS.md / MEMORY.md の standing rules を、失敗分類と門の設計に組み込んだ。
