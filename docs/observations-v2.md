# 研究入力契約 v2（厳密モード）
v1は後方互換のため残すが、実企業の新規計算ではv2を優先。schema_version=2、entity（企業ID）、observations配列を追加。各数値はid、metric（モデル引数名）、entity、scope、definition、unit、value、kind、period_start、period_end、claim_idsを持つ。kindはactual（実績）、company_forecast（会社予測）、analyst_assumption（分析仮定）。実績の期間末は基準日以前、会社予測は会社主張、分析仮定は仮説または推論に結び付ける。数値の転記・通貨換算の根拠は主張に記録。モデル入力は {"observation_id":"N1"} のみ。別企業・別指標・単位違いは拒否する。市場全体の数値も対象企業の研究レコードに紐付け、scopeに対象市場を明記。年次資金モデルは同一行の期間一致、365日前後（364〜371日）の年次期間、基準日の翌日開始、連続性を検査する。決算期と基準日が一致しない場合は本モデルを無理に使わず、別途期間調整を検討。実績か予測かを最終出力に保持。資料の真実性、数値と原文の意味的一致、定義・期間の比較可能性はAIが確認する。
評価は外部25、企業の質・財務65、価格10を分離出力。未評価を0と扱わない。総合点や保留状態を勝手に売買判断に変換しない。既存配点を変更していない。

任意のreviewは methodology/review-checklist.md の8項目を numbers, macro, industry, technology, management, vision, valuation, counterevidence として指定。各項目state/reason/claim_idsを持つ。未入力はnot_reviewed。全項目passでもself_reviewedであり独立評価ではない。

産業需給・継続収益の年次モデルもv2のみ。数量単位・数量あたり金額・期首ストックと連続年次を検査する。詳細は [industry-models.md](industry-models.md)。

linked_finance は先行産業モデルを参照し、期首観測・年次期間一致・終端倍率の時点を検査する。全社範囲宣言は意味レビュー必須。詳細は [linked-finance.md](linked-finance.md)。

market_adoption / competitive_capture は厳密v2、年次期間・市場ID・数量単位一致を検査。価格変化率はsigned_ratio。詳細は [adoption-capture.md](adoption-capture.md)。

原典転記からの単位正規化には任意の intake を利用可能。raw_value/raw_unit/normalized_decimalを保持し、欠測を数値化しない。詳細は [intake-snapshot.md](intake-snapshot.md)。

quarterly_transition は厳密v2、四半期の連続性と期間・期首残高・終端倍率、資金不足時の保留を検査。詳細は [quarterly-transition.md](quarterly-transition.md)。

segment_projection / consolidated_operations の事業区分、外部売上宣言、共通費、観測scope・期間一致と全社財務接続は [consolidated-operations.md](consolidated-operations.md)。
