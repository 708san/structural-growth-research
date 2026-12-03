# 実行契約 v1
`python -m analysis.run examples/synthetic.json` でJSONを読み、標準出力に結果を返す。外部ネット接続なし。金額は同一通貨・単位（例 JPY:millions）、比率は0.2=20%、年数はyears、倍率はmultiple。換算前の数値は別保存し換算根拠を記録する。基準日より後の発表資料を拒否する。過去時点検証では改訂履歴・当時利用可能性をAIが追加確認する。
sourcesとclaimsは出典・主張。ratingsは全評価軸とvalue（null可）、reason、confidence、claim_ids。risksはliquidity/accounting/shareholder/technology/rights/regulationの全項目。未確認はunresolved。clearは確認した範囲の判定で安全保証ではない。
modelsはscenarioまたはreverse_dcf。各入力はvalue, unit, claim_ids。reverse_dcfは正規化済み企業向け自由キャッシュフロー率一定の単純モデル。現在の株主価値を説明する売上成長率を逆算し、将来の真の成長率を予測しない。探索範囲外は解なしではなくoutside_bounds。赤字期の明示的モデル・資本調達の資金フロー・複数通貨は今後拡張。出典の内容と数値との意味的対応、対象期間、事業セグメント、通貨換算はAIレビューが必須。構造検査だけで投資可能とは判定しない。
