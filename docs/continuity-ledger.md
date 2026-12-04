# 研究仮説・更新台帳 v0.14候補
私的な研究の保存は公開GitHub外で行う。JSON台帳は標準ライブラリのローカル処理。プログラムはネット接続・定期監視・自動保存・自動売買・採点変更を行わない。会話間の保存先は利用可能な私的領域を確認して選び、再取得できた場合のみ継続成功とする。
## 利用手順
1. `python -m analysis.continuity init > ledger.json`（新規のみ、既存を上書きしない）。
2. `python -m analysis.continuity append ledger.json REVISION.json --expected-head EMPTY > ledger-next.json`。2回目以降は前回queueのhead_sha256を指定。旧ファイルを残し、出力の検証後に採用。失敗時に元ファイルを上書きしない。別の作業者が更新したら再取得。CLIは保存操作や同時更新のロックをしない。
3. `python -m analysis.continuity queue ledger-next.json --as-of YYYY-MM-DD`。確認期限当日以前のopen監視項目をdue、将来をfutureとして出す。head_sha256を別の信頼できる私的保存先に記録し、再取得時に--expected-headで照合する。台帳だけを持つ場合は履歴の内部整合性までしか保証しない。
4. 更新時は新情報の基準日・記録日、変更理由、支持と反証、未確認、次の研究を記録。旧仮説・旧根拠は履歴に残る。再確認期限はAIが原典や次回開示予定を調査して設定する。期限到達は悪化や失敗の判定ではない。
## revision契約
例: examples/continuity-initial.json / continuity-update.json（架空）。全revisionはhypothesis_id（安定ID）、entity（対象）、as_of（情報基準日）、recorded_on（記録日）、method_commit（完全SHA）、thesis、state（proposed/supported/weakened/rejected/undetermined）、reason、sources/claims（既存evidence形式）、support/counter（主張ID）、unknowns、monitors、next_research、affected_areasを持つ。状態は仮説の検証段階であり株式の売買判断ではない。supportedは資料付き主張、weakened/rejectedは資料付き反証を必須とするが独立性や意味的妥当性は別レビュー。監視項目はid、condition、state（open/closed）、next_check（openは日付、closedはnull）、reason、claim_ids、areas。閉じる場合は資料に基づく根拠が必要。未確認の期限を無断で延長しない。期限変更・再開・閉鎖は新しい理由を付す。監視項目の削除と条件の改変は禁止（条件を変更する場合は旧項目を根拠付きで閉じ、新IDを追加）。affected_areas/areasは既存reviewの8分類。コードは期限と構造を検査するだけで、再評価の重要性はAIが判断する。
## 更新研究の作法
- 前回の仮説・反証・計算入力を参照し、新規情報を前提変更、反証、未解決、変化なしに分類。結論が変わらない場合も確認した範囲と理由を残す。旧資料を削除せず、改訂資料の公表日を区別。
- 影響が及ぶ因果鎖（技術→産業→利益→財務→株価）をたどり、必要なモデルだけ再計算。既存研究の評価点・重大リスクは別途正式な評価契約で更新する。根拠がないリスク解除は不可。
- 技術と知財では測定条件、代替設計、権利範囲/地域/法的状態、量産と顧客採用を照合。経営では計画の変化・資本配分・失敗時の行動を実績と比較。競合や顧客からの反対証拠も探す。
## 限界
SHA-256の連鎖は別保存のheadとの比較で変更・切詰めを検出するが、署名・独立時刻証跡・保存先の耐久性を保証しない。JSON全履歴を毎回検査する小規模運用向け。架空データの別Pythonプロセス再取得試験はChatGPT別チャットでの保存/再開試験とは別。公開可能な例のみをrepoに含める。

台帳と引継ぎ・数理結果の版付き保存は [research-archive.md](research-archive.md)。台帳内部のhead検査とZIP全体の内容照合は別。
