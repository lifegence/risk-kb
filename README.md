# Risk Knowledge Base Generator

第三者委員会報告書からリスク辞書を自動生成するシステム

## 概要

本プロジェクトは、公開されている第三者委員会報告書（PDF）を分析し、組織のリスク管理に活用可能な構造化されたリスク辞書を生成します。

## 特徴

- **著作権配慮**: 原文を保存せず、一般化されたパターンのみを抽出
- **自動分類**: リスクカテゴリ、根本原因、影響種別を自動分類
- **重複排除**: 類似リスクを統合し、重複を排除
- **3線防衛モデル**: 内部統制の観点から統制不備を分類

## 処理実績

- 処理PDFファイル: 711件
- 抽出リスク項目: 149件（正規化・統合後）
- トリガーパターン: 983種類
- 対策パターン: 447種類

## 主要リスクカテゴリ

| カテゴリ | 件数 | 割合 |
|---------|------|------|
| 財務不正 | 93件 | 62.4% |
| ガバナンス不全 | 81件 | 54.4% |
| 法令違反 | 70件 | 47.0% |
| 利益相反 | 69件 | 46.3% |
| 情報漏洩 | 69件 | 46.3% |

## インストール

```bash
git clone https://github.com/lifegence/risk-kb.git
cd risk-kb
pip install -r requirements.txt
```

## 使用方法

### 1. PDF抽出
```bash
python3 src/pdf_extractor.py
```

### 2. リスク分析
```bash
python3 src/risk_analyzer.py
```

### 3. データ正規化
```bash
python3 src/risk_normalizer.py
```

### 4. 成果物生成
```bash
python3 src/generate_outputs.py
```

## 出力ファイル

- `output/risk_dictionary_v1.json` - メインのリスク辞書
- `output/risk_summary.csv` - リスク概要一覧
- `output/category_list.csv` - カテゴリマッピング
- `output/trigger_patterns.csv` - トリガーパターン一覧
- `output/statistics_report.txt` - 統計レポート

## ライセンス

MIT License

## 注意事項

本システムは第三者委員会報告書の著作権に配慮し、原文を保存せず一般化されたパターンのみを抽出します。