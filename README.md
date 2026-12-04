# Structural Growth Research

次世代産業の構造変化と企業の利益獲得能力を分析する研究エージェント。ChatGPTを主実行環境、GitHubを研究方法の正本とする。自動売買は対象外。

- [OPERATIONS.md](OPERATIONS.md): 試用運用・評価・改良
- [AGENTS.md](AGENTS.md): 起動・再開
- [PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md): ChatGPT設定
- [docs/design.md](docs/design.md): 要求・設計・受入
- [methodology/research.md](methodology/research.md): 調査方法
- [methodology/rubric.json](methodology/rubric.json): 評価配点
- [STATUS.md](STATUS.md): 現状・次の作業

Python 3.11以上で `python -m unittest discover -s tests -v`。現時点は開発候補版。架空の統合例は `python -m analysis.run examples/synthetic.json`。実企業部分試験は [validation/fluence-observation.md](validation/fluence-observation.md)。公開リポジトリに個人の保有銘柄、非公開投資仮説、秘密情報を保存しない。

企業発掘台帳: [入力契約](docs/discovery-ledger.md)、架空例 `python -m analysis.discovery examples/discovery-synthetic.json`。

産業需給・継続収益: [年次モデル入力契約](docs/industry-models.md)、架空例 `python -m analysis.run examples/industry-synthetic-v2.json`。

産業・財務・株主価値の連動: [入力契約](docs/linked-finance.md)、架空例 `python -m analysis.run examples/linked-finance-synthetic-v2.json`。

技術普及・競争優位: [入力契約](docs/adoption-capture.md)、架空例 `python -m analysis.run examples/adoption-synthetic-v2.json`。

過去時点比較: [入力契約](docs/calibration-ledger.md)、公開資料の回帰例 `python -m analysis.calibration validation/data/pilot-guidance-plan.json validation/data/pilot-guidance-outcomes.json`。

入力支援・固定版移送: [手順](docs/intake-snapshot.md)、例 `python -m analysis.intake examples/intake-draft-v2.json examples/intake-batch.json`。

仮説履歴・監視期限: [運用契約](docs/continuity-ledger.md)、初期化 `python -m analysis.continuity init`。私的台帳は公開repo外に保存。

長期構造推論: [調査手順](methodology/strategic-inference.md)、任意の[因果鎖検査](docs/causal-audit.md) `python -m analysis.causal examples/causal-synthetic.json`。

案件型事業の調査: [手順](methodology/project-business.md)、[Fluence公開資料の部分統合試験](validation/fluence-integration.md)。

設計採用型事業: [調査手順](methodology/design-win-business.md)、[Mobileye部分統合試験](validation/mobileye-integration.md)。

プラットフォーム型事業: [調査手順](methodology/platform-business.md)、[NVIDIA部分統合試験](validation/nvidia-integration.md)。

研究品質の監査: [比較試験手順](validation/paired-research-protocol.md)、`python -m analysis.quality pilot validation/data`。

複雑な資本構成: [研究手順](methodology/capital-structure.md)、[Fluence公開数値の価値範囲試験](validation/fluence-capital-observation.md)。

四半期の黒字移行・資金・希薄化: [入力契約](docs/quarterly-transition.md)、`python -m analysis.run examples/transition-synthetic-v2.json`。

複数事業と全社財務: [入力契約](docs/consolidated-operations.md)、`python -m analysis.run examples/consolidated-synthetic-v2.json`。

発掘の証拠追跡: [手順](methodology/discovery-trace.md)、`python -m analysis.discovery_trace examples/discovery-trace-synthetic.json`。

技術資産・研究開発: [方法](methodology/technology-capital.md)、[Mobileye部分試験](validation/mobileye-technology-observation.md)、`python -m analysis.research_cost validation/data/mobileye-rd-2022-24.json`。

開発・保守: [DEVELOP.md](DEVELOP.md)、[要求別受入状況](validation/acceptance-matrix.md)。公開CLIと固定版再展開を自動試験で検査する。

私的研究の保存・照合: [運用手順](docs/research-archive.md)、`python -m analysis.research_archive ARCHIVE.zip --expected-sha256 HASH`。
