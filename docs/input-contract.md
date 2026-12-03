# 実行契約 v1
`python -m analysis.run examples/synthetic.json` でJSONを読み、標準出力に結果を返す。外部ネット接続なし。金額は同一通貨・単位（例 JPY:millions）、比率は0.2=20%、年数はyears、倍率はmultiple。換算前の数値は別保存し換算根拠を記録する。基準日より後の発表資料を拒否する。過去時点検証では改訂履歴・当時利用可能性をAIが追加確認する。
sourcesとclaimsは出典・主張。ratingsは全評価軸とvalue（null可）、reason、confidence、claim_ids。risksはliquidity/accounting/shareholder/technology/rights/regulationの全項目。未確認はunresolved。clearは確認した範囲の判定で安全保証ではない。
modelsはscenarioまたはreverse_dcf。各入力はvalue, unit, claim_ids。reverse_dcfは正規化済み企業向け自由キャッシュフロー率一定の単純モデル。現在の株主価値を説明する売上成長率を逆算し、将来の真の成長率を予測しない。探索範囲外は解なしではなくoutside_bounds。赤字期の明示的モデル・資本調達の資金フロー・複数通貨は今後拡張。出典の内容と数値との意味的対応、対象期間、事業セグメント、通貨換算はAIレビューが必須。構造検査だけで投資可能とは判定しない。

## v0.5追加
funding_valuation: inputsに initial_cash, initial_shares, current_cap, terminal_profit, terminal_pe と years（年次入力の配列）を指定。各入力のvalue/unit/claim_ids必須。金額は共通の通貨・単位、株式数は shares:同じ桁単位（例 shares:millions）、発行価格は JPY/share など。年次項目は examples/synthetic.json と docs/funding-model.md 参照。資金不足または最低現金未達のシナリオは株価倍率を出さず保留。これは条件付きストレス判定であり現実の破綻確定ではない。将来利益は仮定で、資金モデルから自動推定されない。basis_kindsとinput_sha256を出力（出典の真偽や実行環境を証明しない）。重大リスクのclear/confirmedは少なくとも資料に基づく主張が必要。仮説だけでは解除不可。既存v1入力と互換。