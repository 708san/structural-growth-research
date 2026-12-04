# 複数事業の年次連動（v0.22候補）
`python -m analysis.run examples/consolidated-synthetic-v2.json`。既存モデルを利用し、企業の外部売上と事業別現金営業寄与を共通費・共通投資と統合して全社財務へ接続する。厳密v2のみ。
## 研究側の責任
同一の分類軸、互いに重複しない事業区分、全社網羅性、外部売上だけの範囲、内部取引/振替価格の除外、共通費未配賦、共通投資の重複なしを根拠付きで宣言。市場別と報告セグメント別を混ぜない。製品と保守を分ける場合、recurring_baseは設備売上を含むので別設備モデルとの重複に注意。セグメント間で資産・人材・技術を共有する場合は実際の共通費・投資を一度だけ含める。事業ごとの成長仮説、赤字・資本需要、撤退や競合反証を検討。必要な外部売上・費用への調整ができない場合は本モデルを使わない。連結消去仕訳は自動化しない。
## 入力契約
全モデルのbasis="external_only_unallocated_corporate"（宣言）。事業モデルはscope="segment:<id>"、segment_id（小文字英数字、先頭英字、ハイフン/アンダースコア可、64文字以内）。supply_response / recurring_base / competitive_capture または segment_projection を先に置く。事業モデルの全直接入力観測scopeは同じsegment:<id>。competitive_captureの上流市場普及モデルは市場仮定であり共有可能だが、同じ最終売上を二重獲得する仮定は意味レビューで検出する。segment_projectionのinputs.yearsは revenue, cash_operating_cost（減価償却・利息・税・本社共通費を除く現金営業費用）, capex, working_capital_increase（負可）を金額観測参照で指定。
consolidated_operations: scope="whole_company"、expected_segment_ids（完全な区分一覧、2以上）、source_model_indices（先行する異なる事業モデルの番号）、coverage_claim_ids（重複・範囲・共通費を説明する主張ID）。inputs.yearsは corporate_cash_cost, corporate_capex, corporate_working_capital_increase（金額、後者のみ負可、scope="corporate_unallocated"）。全期間一致、金額通貨・単位一致、同じ事業IDや観測参照の重複なし、全予定区分が揃うことを検査。事業IDや主張の真実性・網羅性は検証しない。
## 計算と財務
売上は外部売上の合計。現金営業寄与は各事業寄与合計−共通現金費用。設備投資・運転資本増は事業合計に未配賦共通額を加える。現金概算=現金営業寄与−設備投資−運転資本増。負の寄与も合算。売上ゼロ時の比率はnull。各事業の金額と売上構成、共通費を返す。会計利益・FCFではない。
linked_financeはconsolidated_operationsを先行全社モデルとして参照可能。全社財務観測scope="whole_company"を要求。設備投資・営業寄与は先行結果を一度使用し、減価償却・税・利息・負債・増資・株式価値を既存計算で連動。重大リスク保留を解除しない。四半期モデルとの直接連結は未実装。
## 制約
連結会計・消去・税務・持分法・子会社間送金制限、事業間の需要/供給・資本配分の相互作用、企業買収・売却は扱わない。事業別の評価倍率を合算するSOTP（事業別価値の積み上げ）は今回の対象外。全社が単一法人に近い資金運用をできること、適切な全社税率・資本構成・終端倍率等をAIが意味レビュー。架空試験であり実企業校正・予測力は未検証。
