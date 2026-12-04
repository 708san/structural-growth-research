# 企業発掘台帳 v1（試用）
広域探索では開始時に対象地域×産業×探索経路の必要な組合せを固定する。全直積を強制しない。除外領域・理由を研究引継ぎに記す。深掘りでは対象に応じて縮小する。後から計画変更した場合は旧計画と理由を残し、分母を無言で減らさない。

`python -m analysis.discovery RECORD.json` で探索記録の構造検査・集計。標準ライブラリのみ。入力例は examples/discovery-synthetic.json。個人の研究台帳は公開リポジトリに置かない。

- schema_version=1, research_id, as_of（YYYY-MM-DD）, question, method_commit（完全SHA）, stop_rule。
- scope: id, region, sector, route。route は policy/procurement/capex/standards/customer/patent/literature/listing/other。region/sectorは事前に正規化した分類名。
- attempts: id, scope_id, date, state（searched/blocked/not_started）, query, language, reason, urls（確認した資料URL）。検索結果の見出しだけでなく資料を実際に確認してsearchedとする。検索不能・未実施は検索済み扱いしない。複数回検索してもセル数を増やさない。
- entities: id, name, identity（同一法人を識別する正規化キー）, region, sector, decision（candidate/excluded/deferred）, listing（listed/private/acquired/delisted/unknown）, reason, counterevidence, next_check, attempt_ids, previously_known（研究上既知true/新規false/不明null）。listedはexchange/ticker/listing_source必須。未確認の上場状態はunknown。複数市場上場も法人として重複計上しない。
- 主な出力: 計画セル数、検索済み数、未検索・阻害セル、経路別分母、候補の地域・産業・上場状態、採否、既知/新規不明、入力ハッシュ。

検索済み率は計画内の実施記録であり市場網羅率ではない。検索URLの真偽・資料の内容・分類名の意味・法人の実体・利用者にとっての新規性はコードで保証しない。候補集中は探索偏りと真の市場集中を区別してAIが解釈する。未調査は不適格ではない。採点・重大リスク判定とは独立し、売買判断を生成しない。

任意の追加追跡・計画hashは [discovery-trace](../methodology/discovery-trace.md)。v1の既存入力は互換維持。
