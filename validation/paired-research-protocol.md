# 研究品質の比較試験（v0.19候補）
## 現時点の監査
`python -m analysis.quality pilot validation/data` は既存3社の公開数値fixtureを厳密v2に変換し、既存runを実行して別々の進捗を報告する。55数値、欠測3、評価軸0/24、重大リスク18/18未解決、将来モデル0、自己レビュー未実施3社。数値回帰試験で個別の計算関数を実行したことと、将来モデルを実企業に適用したことは別。既存の評価基準・保護条件を変更しない。
## 比較の準備
validation/data/paired-research-plan.json は既存3社・2025-12-31基準日の固定比較課題案。各社7確認項目（根拠2、計算1、網羅2、反証2）。過去試験を見て作成した形成的試験であり未知企業での一般化検証ではない。次回以降の独立した実施前に固定する。共通問い、会社ごとの問い、同一モデル/情報/ツール、等しい時間上限（候補30分）を保持。計画のcriteriaは評価者用で調査側には渡さない。予算や資料条件の変更は旧計画を残し、新hashを固定してから実施。
1. `python -m analysis.quality compare PLAN.json` で計画を検査しSHA-256を保存。
2. 別の新規セッションで同一質問。基盤なしとありの条件を分ける。開始/終了時刻、使用モデル、実際のツール、取得資料、相違を記録。時間の測定不能、別セッション不能、基盤参照の混入は明示。実施していなければnot_run/blocked。
3. 出力を保存し、別の担当者がA/Bに割り当て、評価者から条件対応表を隠す。完全に隠せない場合はblinded=false。元の出力、SHA-256、対応表を私的に保存し、レビュー固定後に対応表を開示。
4. 評価者は各criterionについてpass（満たす）、fail（誤り/不足）、omitted（言及なし）、unverified（判定不能）を選び、理由を記録。pass/failは出典や回答の該当箇所必須。重要事実の全件照合・反証の重要性は別途意味レビューし、基準の細分化や後付け変更は記録する。
5. `python -m analysis.quality compare PLAN.json REVIEW.json` は全対象・チェックの保持、計画hash、異なるセッションと成果物、条件・時間を検査。分野別状態件数を匿名のまま集計する。予算超過や条件不一致のペアは比較可能件数から外すが、結果は削除しない。総合点や自動勝者は出さない。
## REVIEW形式
schema_version=1, plan_sha256, reviewer, review_mode=self/separate_reviewer, blinded（真偽値）, tasks（全task ID）。各taskはid, arms（A/B）。未実行arm: status=not_run/blocked, reasonのみ、checks/elapsed_seconds/session_id/artifact_sha256は未設定またはnull。完了arm: status=completed, session_id, artifact_sha256, elapsed_seconds, conditions_match（真偽値）, conditions_note, checks（全check ID、state、reason、pass/fail時evidence_locator）。レビューの宣言やhashは独立性・実際の条件・成果物の存在を証明しない。元記録で確認する。非公開成果は公開repoに送らない。
## 状態
比較実験未実施。架空の対照データで集計を試験し、既存実企業fixtureで準備状況の集計を検証する。選定済みの3社は既知事例なので、その後の未使用企業による試験と将来の事前固定検証が必要。Engineering Forge正式適合、別チャット再開、独立評価も未完了。
