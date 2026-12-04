# Mobileye公開資料の部分統合試験
情報基準2025-12-31、確認2026-12-04、参照基盤 48bc99cf4a165c8129ab83b9c43144f50a9dc543。2025年通期実績は基準日後公表のため使わない。公開情報による方法の試験であり、投資判断・全軸評価・独立比較ではない。
## 数値
[2025-10-23決算資料](https://ir.mobileye.com/news-releases/news-release-details/mobileye-releases-third-quarter-2025-results-and-provides)の9か月実績とQ3の平均単価表を使用。validation/data/mobileye-9m25-draft.json / intake.jsonに出典・期間・定義を保存。16数値、未確認の採用転換率1件。9か月売上1448百万ドル（前年1164）、営業損失300、会社調整営業利益239（償却333、株式報酬206を加算）、営業CF489、設備購入52、差額437。期間中の在庫減等の影響に注意。Q3のEyeQ/SuperVision売上478百万ドル、出荷9.2百万、平均単価51.7ドル。表示値の商は約51.96だが、最近接丸めと仮定した範囲では公表単価と整合可能。丸め方式は未確認。前年Q3も同じ検査。厳密v2、保留、調整項目、FCFと丸めを回帰試験。
## 方法上の観測
- [2024年10-K](https://www.sec.gov/Archives/edgar/data/1910139/000141057825000127/mbly-20241228x10k.htm) Risk Factors: 設計採用後も通常は価格/数量の購入保証なし、新規OEMの統合約1〜3年、Zeekrの001の一部で内製システムへの移行を会社が記載。採用発表を確定売上と扱わない。
- [Volkswagen 2025-03-25](https://www.volkswagen-group.com/en/press-releases/volkswagen-group-cooperates-with-valeo-and-mobileye-to-enhance-driver-assistance-in-future-mqb-vehicles-19130): 将来のMQB車両向け協業を顧客側が発表。ValeoがECU・センサー等、MobileyeがSurround ADAS・EyeQ6 High・地図技術を担当。実出荷・利益は未確認。
- [EU規則2019/2144](https://eur-lex.europa.eu/eli/reg/2019/2144/2024-07-07/eng): 安全装備要件。個別ベンダーの採用を指定しない。
- [2025年Q3 10-Q](https://www.sec.gov/Archives/edgar/data/1910139/000110465925101834/mbly-20250927x10q.htm) Results of Operations: 9か月EyeQ数量増の一因は在庫正常化、SuperVision売上は減少。平均単価の低下は製品構成の影響も受ける。
## 未確認
競合の同条件性能比較、特許請求項・法的状態、顧客別の採用転換率、全評価軸・重大リスク・価格評価、独立比較。今回の研究は過去時点の事後再構成でありブラインド予測ではない。方法の改善: methodology/design-win-business.md、analysis/rounding.py。
