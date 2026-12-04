# 過去時点・予測比較台帳 v0.12候補
`python -m analysis.calibration PLAN.json` で計画を検査しSHA-256（内容の指紋）を出力。`python -m analysis.calibration PLAN.json OUTCOMES.json` で照合・比較する。planとoutcomesは別ファイルにする。事前試験は結果を見る前に対象母集団・選択条件・指標・比較ルール・計画・対象版を固定し、独立した時刻証跡（公開可能な場合のみGitコミット等）にdigestを記録。計画を修正する場合は旧版を残す。ハッシュだけでは事前固定や独立性を証明しない。
## 入力
plan: schema_version=1, plan_id, cutoff（情報基準日）, compiled_on（実際の編集日）, mode（retrospective / prospective_candidate）, method_commit（完全SHA）, population, selection_rule, comparison_rule, targets。
targets各行: id, entity, metric, unit, scope, basis, period_start, period_end, forecast（kind=company_guidance/analyst_forecast, low, high, source）, baseline（同一entity/metric/unit/scope/basis、過去period_start/end、value、source）またはnull＋baseline_missing_reason。sourceはurl, locator, published, accessed。点予測はlow=high。会社予測と研究者予測を区別。基準日以前に公表された予測だけ対象、期間終了済みだが結果未公表のものはended_not_reported。prospective_candidateは基準日以前の計画作成・資料取得と未来の対象期間末が必要。別主体・外部時刻証跡は別検証。
outcomes: schema_version=1, plan_id, plan_sha256, reviewed_on, outcomes。全対象IDについて同一identity、status=observed/value/source またはstatus=missing/reason（値・出典なし）。基準日後・対象期間末以降に公表された実績のみ。未取得・上場廃止・欠測を削除せず残す。実績の再表示/改訂と当初公表値は区別し、意味検証する。
## 指標
既存plan_actual.compareで範囲内外・中間値との差・正の中間値に対する比を計算。絶対誤差、実績絶対値に対する相対誤差（実績ゼロならnull）、過去同等期間の実績を据え置く基準予測との絶対誤差比較。期間長差7日以内の形式検査は季節性・会計変更を保証しない。異なる企業・指標・予測期間の誤差を単純合算しない。比較は対象ごとの診断。投資リターン・評価配点・重大リスク判定は変更しない。
## 実資料回帰試験
validation/data/pilot-guidance-plan.json と pilot-guidance-outcomes.json は既存3社の会社公表売上計画を結果判明後に記録した例。会社予測と前年据え置きを比較。NVIDIAは四半期、FluenceとMobileyeは年度、Mobileyeは基準日時点で期間終了済み。独立評価・エージェント予測力・代表性を証明しない。公開情報のみ。
