# 技術普及・競争優位の年次シナリオ v0.11候補
実行: `python -m analysis.run examples/adoption-synthetic-v2.json`。厳密v2。市場形成→競争による注文獲得→単一事業の財務をつなぐ。統計的普及曲線の推定や特許価値の自動評価ではない。
## 市場普及
kind=market_adoption、market_id（市場範囲の正規化識別子）、quantity_unit（1スロットに1技術単位、例device）を明示。基準日一点のinitial_eligible, initial_adopted、年次new_eligible（新規対象スロット）, market_exit_rate（対象市場からの均等退出）, retirement_rate（残存採用設備の退役）, renewal_rate（退役のうち同じ技術の更新）, conversion_rate（残存未採用＋新規スロットの採用）を観測参照で入力。比率0〜1、数量はquantity:単位。年次は基準日翌日から連続。
- 期末対象＝期首対象×(1−市場退出率)＋新規対象。残存採用＝期首採用×(1−市場退出率)。退役＝残存採用×退役率。更新＝退役×更新率。新規転換＝(期末対象−残存採用)×転換率。期末採用＝残存採用−退役＋更新＋新規転換。年間需要＝更新＋新規転換。
- 市場退出で消滅したスロットは更新需要にしない。退役で他技術へ切り替えたスロットは同年に再転換しない。新規・更新の重複を防ぐ。期末採用は対象以下。需要は購入希望数量であり実際の出荷・受注ではない。供給制約による翌年の普及へのフィードバックは未実装。
## 競争による利益獲得
kind=competitive_capture、source_model_indexで先行market_adoptionを参照、market_id・quantity_unit・年次期間の一致が必要。基準日一点のinitial_order_share（潜在注文配分比）, initial_market_price（市場参照単価）, initial_premium（市場価格に対する非負の上乗せ率）。年次share_retention（注文配分の維持率）, share_conquest（期首他社配分からの獲得率）, premium_retention（上乗せ率の残存率）, premium_addition（上乗せ率への絶対加算）, market_price_change（前年比、signed_ratio、-1より大）, company_capacity（年実効能力）, variable_cost（単位現金変動費）, fixed_cash_cost, capex, working_capital_increase。単価はJPY:millions/quantity:device等。比率ratio、金額はJPY:millions等。
- 注文配分比＝前期比×維持率＋(1−前期比)×獲得率。失った配分を同年に再獲得しない。市場単価＝前期単価×(1＋価格変化率)。上乗せ率＝前期上乗せ率×残存率＋追加率。自社価格＝市場単価×(1＋上乗せ率)。
- 潜在注文＝市場需要×注文配分比、自社販売＝min(潜在注文,自社能力)。売上・現金営業寄与・税資金調達前現金概算は既存産業モデルと同じ定義。市場需要に対する自社販売比は実売市場シェアではない。受注残、競合供給制約、値引きによるシェア変動、負の価格プレミアムは未実装。
- 単一事業が全社を代表する場合に限りscope=whole_companyを付け、後続linked_financeに接続する。別事業を加算しない。評価配点・重大リスクを自動変更しない。
## AIの専門評価と反証
転換率は顧客の投資回収期間、性能、安全性、認証、補助金、設備更新周期、供給能力を調べて弱気/基本/強気の仮定を置く。対象市場の定義と適用可能な数量単位を揃える。注文配分・上乗せ率は特許請求項、失効時期、競合性能、代替設計、内製化、顧客契約、価格実績、標準化を根拠に変化させる。特許失効を自動的なシェア低下と見なさない。市場の普及・競争優位・財務の仮定を別々に反証し、変更理由を記録。モデルは条件付きであり現実の予測精度は未検証。市場ID・全社宣言は意味的整合性の保証ではない。
