# NVIDIA公開資料の部分統合試験
情報基準2025-12-31、確認2026-12-04、参照基盤 a53361973162232ce30adde024b683f3ea2c2eab。事後再構成であり独立比較・予測力・全軸評価ではない。基準日後の資料を入力に含めない。
## 公開数値回帰
[Q3 FY2026 10-Q](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm) と [2025-11-19決算発表](https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2026)。validation/data/nvidia-q3fy26-draft.json / intake.json に22数値・1欠測、出典、時点、定義を記録。四半期売上57006百万ドル、営業利益36010（営業利益率約63.17%）、ネットワーク売上8187（前年3127）。市場別内訳、データセンター内訳、報告セグメントがそれぞれ別々に親金額に一致することを検査。直接顧客4社の開示値の合計61%、最終顧客の集中は未確認。9か月営業CF66530−資産購入4758=61772、関連元本返済97をさらに控除すると会社FCF61675。FCFの定義差を保持。全てUSD百万（比率除く）。
## 調査方法への示唆
- [FY2025 10-K](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/nvda-20250126.htm) Item 1: CUDA・開発ライブラリ・Mellanox買収によるネットワーク展開、ファブレス製造戦略。補完資産の競争優位は仮説であり移植コストの比較が必要。
- [Google Cloud 2025-11-06](https://cloud.google.com/blog/products/compute/ironwood-tpus-and-new-axion-based-vms-for-your-ai-workloads): Ironwood提供予定。 [AWS 2025-12-02](https://aws.amazon.com/about-aws/whats-new/2025/12/amazon-ec2-trn3-ultraservers/): Trainium3サービス一般提供。顧客内製の実例であるが移行量・同条件の性能/費用は未確認。
- [MLCommons 2025-11-12](https://mlcommons.org/2025/11/training-v5-1-results/): MLPerf Training v5.1の複数事業者・システム提出。測定条件を揃えた優位性の確認は未実施。
- 10-Q: 直接顧客集中、輸出規制によるH20関連費用、供給網・電力・顧客資本制約の開示。高利益率でも長期持続性は別途検証。
## 残課題
同条件の性能・価格比較、ソフトウェア移植工数、知財請求項、利益配分、政策原典と経営判断、全軸・6重大リスク・価格評価、5〜15年予測、独立比較は未完了。今回の改善は methodology/platform-business.md と analysis/partition.py。3社の部分試験が揃ったことは総合試験合格を意味しない。
