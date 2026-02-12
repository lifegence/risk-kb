#!/usr/bin/env python3
import json
import pandas as pd
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class OutputGenerator:
    def __init__(self, normalized_dir: str = "data/normalized", output_dir: str = "output"):
        self.normalized_dir = Path(normalized_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_all_outputs(self):
        """Generate all output files"""

        # Load normalized dictionary
        dict_file = self.normalized_dir / "risk_dictionary_normalized.json"
        with open(dict_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        risks = data["risks"]

        # 1. Generate final JSON dictionary
        self._generate_json_dictionary(risks)

        # 2. Generate CSV files
        self._generate_csv_files(risks)

        # 3. Generate statistics report
        self._generate_statistics_report(risks)

        logger.info(f"All outputs generated in {self.output_dir}")

    def _generate_json_dictionary(self, risks: list):
        """Generate final JSON risk dictionary"""
        output_file = self.output_dir / "risk_dictionary_v1.json"

        # Final dictionary structure
        dictionary = {
            "version": "1.0",
            "total_entries": len(risks),
            "metadata": {
                "created_date": "2026-02-12",
                "source": "Third Party Committee Reports Analysis",
                "data_protection": "No original text retained, generalized patterns only"
            },
            "risk_entries": risks
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(dictionary, f, ensure_ascii=False, indent=2)

        logger.info(f"JSON dictionary saved to {output_file}")

    def _generate_csv_files(self, risks: list):
        """Generate CSV files for categories and risks"""

        # 1. Risk summary CSV
        risk_summary = []
        for risk in risks:
            risk_summary.append({
                "Risk ID": risk["risk_id"],
                "Risk Name": risk["risk_name"],
                "Categories": ", ".join(risk["risk_category"]),
                "Triggers Count": len(risk["trigger_patterns"]),
                "Root Causes": ", ".join(risk["root_cause_types"]),
                "Severity": risk["severity_default"],
                "Impact Types": ", ".join(risk["impact_type"])
            })

        df_risks = pd.DataFrame(risk_summary)
        risks_csv = self.output_dir / "risk_summary.csv"
        df_risks.to_csv(risks_csv, index=False, encoding='utf-8-sig')
        logger.info(f"Risk summary CSV saved to {risks_csv}")

        # 2. Category mapping CSV
        category_data = []
        categories_seen = set()

        for risk in risks:
            for cat in risk["risk_category"]:
                if cat not in categories_seen:
                    categories_seen.add(cat)
                    category_data.append({
                        "Category": cat,
                        "Type": "Risk Category",
                        "Description": self._get_category_description(cat)
                    })

        for risk in risks:
            for cause in risk["root_cause_types"]:
                if cause not in categories_seen:
                    categories_seen.add(cause)
                    category_data.append({
                        "Category": cause,
                        "Type": "Root Cause",
                        "Description": self._get_cause_description(cause)
                    })

        df_categories = pd.DataFrame(category_data)
        categories_csv = self.output_dir / "category_list.csv"
        df_categories.to_csv(categories_csv, index=False, encoding='utf-8-sig')
        logger.info(f"Category list CSV saved to {categories_csv}")

        # 3. Trigger patterns CSV
        trigger_data = []
        for risk in risks:
            for trigger in risk["trigger_patterns"]:
                trigger_data.append({
                    "Risk ID": risk["risk_id"],
                    "Risk Name": risk["risk_name"],
                    "Trigger Pattern": trigger
                })

        if trigger_data:
            df_triggers = pd.DataFrame(trigger_data)
            triggers_csv = self.output_dir / "trigger_patterns.csv"
            df_triggers.to_csv(triggers_csv, index=False, encoding='utf-8-sig')
            logger.info(f"Trigger patterns CSV saved to {triggers_csv}")

    def _generate_statistics_report(self, risks: list):
        """Generate statistics report"""

        stats = {
            "総リスク項目数": len(risks),
            "カテゴリ別分布": {},
            "根本原因分布": {},
            "影響種別分布": {},
            "重大度分布": {},
            "トリガーパターン総数": sum(len(r["trigger_patterns"]) for r in risks),
            "対策パターン総数": sum(len(r["countermeasure_patterns"]) for r in risks)
        }

        # Category distribution
        for risk in risks:
            for cat in risk["risk_category"]:
                stats["カテゴリ別分布"][cat] = stats["カテゴリ別分布"].get(cat, 0) + 1

        # Root cause distribution
        for risk in risks:
            for cause in risk["root_cause_types"]:
                stats["根本原因分布"][cause] = stats["根本原因分布"].get(cause, 0) + 1

        # Impact type distribution
        for risk in risks:
            for impact in risk["impact_type"]:
                stats["影響種別分布"][impact] = stats["影響種別分布"].get(impact, 0) + 1

        # Severity distribution
        for risk in risks:
            severity = str(risk["severity_default"])
            stats["重大度分布"][f"レベル{severity}"] = stats["重大度分布"].get(f"レベル{severity}", 0) + 1

        # Save statistics
        stats_file = self.output_dir / "statistics_report.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)

        logger.info(f"Statistics report saved to {stats_file}")

        # Generate text report
        report_lines = [
            "=" * 60,
            "リスク辞書生成プロジェクト - 統計レポート",
            "=" * 60,
            "",
            f"総リスク項目数: {stats['総リスク項目数']}",
            f"トリガーパターン総数: {stats['トリガーパターン総数']}",
            f"対策パターン総数: {stats['対策パターン総数']}",
            "",
            "【カテゴリ別分布】"
        ]

        for cat, count in sorted(stats["カテゴリ別分布"].items(), key=lambda x: x[1], reverse=True):
            report_lines.append(f"  {cat}: {count}件")

        report_lines.extend([
            "",
            "【根本原因分布】"
        ])

        for cause, count in sorted(stats["根本原因分布"].items(), key=lambda x: x[1], reverse=True):
            report_lines.append(f"  {cause}: {count}件")

        report_lines.extend([
            "",
            "【影響種別分布】"
        ])

        for impact, count in sorted(stats["影響種別分布"].items(), key=lambda x: x[1], reverse=True):
            report_lines.append(f"  {impact}: {count}件")

        report_lines.extend([
            "",
            "=" * 60
        ])

        report_file = self.output_dir / "statistics_report.txt"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))

        logger.info(f"Text statistics report saved to {report_file}")

    def _get_category_description(self, category: str) -> str:
        """Get category description"""
        descriptions = {
            "財務不正": "売上・会計に関する不正行為",
            "品質不正": "製品・サービス品質に関する不正",
            "法令違反": "法令・規制違反行為",
            "労務問題": "労働環境・ハラスメント関連",
            "情報漏洩": "情報セキュリティ関連リスク",
            "利益相反": "利益相反・関連当事者取引",
            "ガバナンス不全": "内部統制・ガバナンス機能不全",
            "その他": "その他のリスク"
        }
        return descriptions.get(category, "")

    def _get_cause_description(self, cause: str) -> str:
        """Get root cause description"""
        descriptions = {
            "KPI設計歪み": "評価指標・目標設定の問題",
            "経営圧力": "業績達成への過度な圧力",
            "組織文化問題": "組織風土・企業文化の問題",
            "心理的安全性欠如": "心理的安全性の欠如",
            "内部統制不備": "内部統制システムの不備",
            "職務分掌不備": "職務権限・責任の不明確",
            "監査独立性欠如": "監査機能の独立性不足",
            "情報伝達断絶": "情報共有・報告体制の問題",
            "属人化": "業務の属人化・ブラックボックス化",
            "教育不足": "コンプライアンス教育の不足"
        }
        return descriptions.get(cause, "")


if __name__ == "__main__":
    generator = OutputGenerator()
    generator.generate_all_outputs()