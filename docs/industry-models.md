# 産業需給・継続収益の年次条件付き分析 v0.9候補
実行: `python -m analysis.run examples/industry-synthetic-v2.json`。既存の厳密入力 v2 を使用。両モデルとも別の事業仮説として実行し、同じ収益を加算しない。企業価値・評価配点・重大リスク判定を自動変更しない。
## 共通入力
models の kind は supply_response または recurring_base、quantity_unit は明示した共通数量単位（例 normalized_output / installed_device、コロン・スラッシュなし）。inputs の初期値と years（1〜50年の配列）は observation_id 参照のみ。初期値は基準日一点、年次は翌日から連続した将来年次（364〜371日）。初期値はactualまたはanalyst_assumption、年次はcompany_forecastまたはanalyst_assumption。単位は quantity:数量単位、金額は JPY:millions 等、数量あたり金額は JPY:millions/quantity:数量単位。比率はratio、倍率はmultiple。同一数量単位で設備、需要、価格を換算してから入力。例えば年間100万個を1数量単位とするなら、その100万個あたりの価格を入力。通貨・桁を混ぜない。working_capital_increaseのみ負値（資金回収）可。出典・仮定・期間・定義・範囲を記録し、同一事業かAIが照合する。
## supply_response：供給不足の解消
初期値: initial_company_capacity, initial_other_capacity（自社/他社の年間実効能力）。年次: demand、company_additions/company_retirements、other_additions/other_retirements（年間実効能力の増減、年初に稼働/廃止）、reference_price（需給比1での仮定単価）、price_response（非負の価格反応係数、0なら固定単価）、company_price_multiplier（正の自社価格倍率）、variable_cost（自社数量あたり現金変動費）、fixed_cash_cost（年額現金固定費）、capex、working_capital_increase。
- 市場能力＝自社能力＋他社能力。市場販売量＝min(需要,能力)。自社販売量＝市場販売量×自社能力比。能力ゼロの市場は適用外。退役は期首能力以下。
- 市場単価＝reference_price×(需要/能力)^price_response、自社単価＝市場単価×company_price_multiplier。price_response=0なら参照価格（需要ゼロでも売上はゼロ）。価格反応は推定されない。契約価格・製品差別化・供給配分・輸送制約・原材料インフレ・価格下限が重要なら別シナリオまたは別モデルを使う。
- 売上＝数量×自社単価。現金営業寄与＝売上－変動費－固定現金費。税・資金調達前現金概算＝現金営業寄与－設備投資－運転資本増。会計営業利益・EBITDA・FCF・株主価値とは呼ばない。供給能力と設備投資の整合性、建設リードタイム、価格反応の妥当性は別途検証。バックログは繰り越さない。
## recurring_base：導入済み設備の経済性
初期値: initial_installed（稼働設置台数）, initial_paid（有償契約付き台数）。年次: new_installs（新規設置台数、交換機も含む場合は退役と対応）、retirement_rate（均等退役率）、retention_rate（退役後の既存有償契約維持率）、activation_rate（既存未契約の獲得率）、attach_rate（新規設置の契約率）。equipment_price/equipment_cost（新規設置1単位あたり販売・直接現金費）、service_fee/service_cost（有償単位あたり年額）、consumables_revenue/consumables_cost（有償単位あたり年額、重複請求を除く）、fixed_cash_cost、capex、working_capital_increase。
- 期末設置＝期首設置×(1－退役率)＋新規。期末有償＝期首有償×(1－退役率)×維持率＋期首未契約×(1－退役率)×獲得率＋新規×契約率。解約した顧客の同年再契約は含めない。0≤有償≤設置。
- 平均有償＝(期首有償＋期末有償)/2（年内変化が線形の近似）。装置売上＝新規×装置単価。継続売上＝平均有償×(サービス年額＋消耗品年額)。両方の直接現金費・固定費・設備投資・運転資本を控除。継続売上比率は契約継続を保証しない。売上ゼロ時の比率はnull。
- 契約は1設置単位に最大1つ。契約の複数階層、消耗品単独購入、コホートごとの寿命、前受収益の会計処理、顧客獲得費の詳細は未実装。必要なら分離研究。
## AIによる意味検証
需要数量と供給能力の市場・地域・品質を揃え、競合増設と稼働時期、長期契約、価格の実績で複数ケースを作る。設置済み台数と有償契約数、解約・退役、保守・消耗品の定義の整合性を原典で確認。将来費用・追加投資を含めてキャッシュ概算を読む。仮定の感度と反証を記録。モデルは条件付きの算術であり実績の予測や投資推奨ではない。実企業校正は未実施。
