# 入力支援・固定版移送 v0.13候補
## 数値入力
`python -m analysis.intake examples/intake-draft-v2.json examples/intake-batch.json`
既存v2 draft（出典・主張・観測値）とbatch（schema_version=1, defaults, rows）を入力。defaultsでentity/scope/definition/kind/period_start/end/claim_ids/raw_unit/unitを共有し、行ごとに上書き。各行id/metric/raw_value必須。raw_valueは原典の数値を桁区切り・単位記号なしの十進文字列に転記し、符号も明示。原典の表題・箇所・転記時の表記はsource/claimにも記録。raw_unitはUSD:thousands等、unitはUSD:millions等。比率はpercent→ratio（0〜1）またはsigned_percent→signed_ratio、株数はshares:units等。通貨変更、数量単位の換算、倍率や価格あたり単位の暗黙換算は不可。数値精度の喪失を拒否。欠測はraw_value=null＋missing_reason。欠測は観測値にせずauditに残す。既存IDの上書き禁止。原典の数字と換算後の値をintake_provenanceに保持。
出力はrecordとauditの封筒。recordだけを別ファイルに抽出し、モデル参照を設計して `python -m analysis.run RECORD.json` を実行。intakeはドラフトを変換するだけで評価・モデル完了を保証しない。出典日・主張種別・期間を既存検査に渡す。資料の意味、会計基準、期間比較、転記の正確性はAIが原典で確認。入力・出力・監査を私的保存先に保持する。個人研究をGitHubに送らない。
## 固定版の移送
Gitが使える信頼できる環境で `python -m analysis.snapshot manifest /path/to/repo FULL_SHA > manifest.json`。指定コミットの追跡対象ファイルをGit blob SHA-1（内容識別子）付きで列挙。全ファイルを固定SHAから取得し、空のディレクトリに置く。manifestはその外に保存。Git archiveやコネクタの固定ref取得を利用可。受取側では信頼できる検査コードを別の場所から実行し `python -m analysis.snapshot verify /path/to/clean manifest.json FULL_SHA`。未取得・改変・余計なファイルを区別し、相対パス逸脱やシンボリックリンクを拒否。Git管理領域やキャッシュは含めない。実行前の空ディレクトリを想定。全ファイルが揃わなければ部分取得と明示。manifestの真正性は信頼できる取得元・コミットと照合する。ファイルの内容検査であり実行許可・安全性・ファイル権限の保証ではない。検査コード自体の信頼を別途確保。実行は検証後に別途行う。
## 検証範囲
標準ライブラリのみ。単位換算・欠測・出典参照の回帰試験、仮Gitリポジトリからmanifest生成と改変/欠落/余剰検出を試験する。実運用のコネクタからローカルへの全ファイル自動転送は未実装。直接ネット接続できない環境に新たな権限を与えない。実際の固定版取得・実行成功を観測できた場合のみ報告。
